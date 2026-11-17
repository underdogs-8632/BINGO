// Smart feed-scale module - ESP32 firmware
//
// Core 1 (Arduino loop): reads the scale, runs the stable-weight detector,
//                        writes every record to flash BEFORE anything else.
// Core 0 (uploader task): keeps Wi-Fi alive, uploads the stored records in
//                        order, sends heartbeats. A slow or dead internet link
//                        can therefore never delay or lose a measurement.
#include <Arduino.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <LittleFS.h>
#include <Preferences.h>
#include <Wire.h>
#include <RTClib.h>
#include <esp_task_wdt.h>
#include <esp_sntp.h>
#include <time.h>
#include "config.h"
#include "StableDetector.h"
#include "ScaleParser.h"
#if SCALE_SOURCE == SRC_HX711
#include <HX711.h>
HX711 hx;
long hxOffset = 0;
float hxScale = 1.0f; // raw counts per kg
#endif

static const char* QFILE = "/queue.log";

StableDetector det;
ScaleParser parser;
RTC_DS3231 rtc;
Preferences prefs;
SemaphoreHandle_t storeLock;

bool rtcOk = false, fsOk = false, sniff = false, queueFull = false;
volatile bool ntpFlag = false;
volatile float liveKg = 0;
volatile uint32_t lastFrameMs = 0;
volatile uint32_t queuedCount = 0;
uint32_t recCounter = 0, sessCounter = 0, ackOffset = 0;

struct Lock {
  Lock() { xSemaphoreTake(storeLock, portMAX_DELAY); }
  ~Lock() { xSemaphoreGive(storeLock); }
};

// ------------------------------------------------------------------ time
bool timeValid() { return time(nullptr) > 1700000000; }
void onNtp(struct timeval*) { ntpFlag = true; }

void setupTime() {
  Wire.begin(PIN_SDA, PIN_SCL);
  rtcOk = rtc.begin();
  if (rtcOk && !rtc.lostPower()) {
    struct timeval tv = {(time_t)rtc.now().unixtime(), 0};
    settimeofday(&tv, nullptr); // RTC is kept in UTC
  }
  sntp_set_time_sync_notification_cb(onNtp);
  configTime(0, 0, "pool.ntp.org", "time.google.com");
}

// ------------------------------------------------------------------ feedback
void beep(uint8_t n, uint16_t ms = 90) {
  while (n--) { digitalWrite(PIN_BUZZER, HIGH); delay(ms); digitalWrite(PIN_BUZZER, LOW); if (n) delay(90); }
}

void updateLeds() {
  uint32_t now = millis();
  bool slow = (now / 500) % 2, fast = (now / 150) % 2;
  DetState s = det.state();
  digitalWrite(PIN_LED_GREEN, s == ST_RECORDED ? HIGH : (s == ST_IDLE ? LOW : fast));
  bool wifi = WiFi.status() == WL_CONNECTED;
  digitalWrite(PIN_LED_YELLOW, wifi ? (queuedCount ? slow : HIGH) : LOW);
  bool scaleSilent = now - lastFrameMs > SCALE_SILENT_MS;
  digitalWrite(PIN_LED_RED, (scaleSilent || !fsOk || queueFull) ? HIGH : ((!rtcOk || !timeValid()) ? slow : LOW));
}

// ------------------------------------------------------------------ offline queue
// Append-only file of JSON lines. `ackOffset` (kept in NVS) is how far the
// uploader has got. The file is deleted once everything in it is uploaded.
bool queueAppend(const char* line) {
  Lock l;
  File f = LittleFS.open(QFILE, FILE_APPEND);
  if (!f) return false;
  if (f.size() > QUEUE_MAX_BYTES) { f.close(); queueFull = true; return false; }
  size_t w = f.print(line);
  f.close();
  if (w != strlen(line)) return false;
  queuedCount = queuedCount + 1;
  return true;
}

bool queuePeek(String& line, uint32_t& nextOffset) {
  Lock l;
  File f = LittleFS.open(QFILE, FILE_READ);
  if (!f) return false;
  if (ackOffset >= f.size() || !f.seek(ackOffset)) { f.close(); return false; }
  line = f.readStringUntil('\n');
  nextOffset = f.position();
  f.close();
  line.trim();
  return true;
}

void queueAck(uint32_t nextOffset) {
  Lock l;
  ackOffset = nextOffset;
  if (queuedCount) queuedCount = queuedCount - 1;
  File f = LittleFS.open(QFILE, FILE_READ);
  size_t size = f ? f.size() : 0;
  if (f) f.close();
  if (ackOffset >= size) { // all uploaded: reset pointer first, then drop the file
    ackOffset = 0;
    prefs.putUInt("ack", 0);
    LittleFS.remove(QFILE);
    queuedCount = 0; queueFull = false;
  } else prefs.putUInt("ack", ackOffset);
}

void queueInit() {
  ackOffset = prefs.getUInt("ack", 0);
  File f = LittleFS.open(QFILE, FILE_READ);
  if (!f) { ackOffset = 0; return; }
  if (ackOffset > f.size()) ackOffset = 0;
  f.seek(ackOffset);
  uint32_t n = 0;
  while (f.available()) if (f.read() == '\n') n++;
  f.close();
  queuedCount = n;
}

// ------------------------------------------------------------------ records
const char* evName(EventType t) {
  switch (t) {
    case EV_NEW: return "NEW";
    case EV_ADD: return "ADD";
    case EV_PARTIAL_REMOVE: return "PARTIAL";
    case EV_REMOVED: return "REMOVED";
    default: return "NONE";
  }
}

void makeRecord(const DetEvent& e) {
  uint16_t flags = e.flags | (timeValid() ? 0 : FLAG_TIME_UNSYNCED);
  {
    Lock l;
    if (e.type == EV_NEW) prefs.putUInt("sess", ++sessCounter);
    prefs.putUInt("rec", ++recCounter);
    if (e.type == EV_REMOVED) prefs.putBool("open", false);
    else {
      prefs.putBool("open", true);
      prefs.putFloat("lat", e.weightKg);
      prefs.putFloat("peak", e.peakKg);
    }
  }
  char line[240];
  snprintf(line, sizeof(line),
           "{\"id\":%u,\"sid\":%u,\"ev\":\"%s\",\"kg\":%.2f,\"prev\":%.2f,\"peak\":%.2f,"
           "\"ts\":%lu,\"dur\":%lu,\"fl\":%u}\n",
           (unsigned)recCounter, (unsigned)sessCounter, evName(e.type), e.weightKg, e.prevKg, e.peakKg,
           (unsigned long)time(nullptr), (unsigned long)(e.durationMs / 1000), (unsigned)flags);
  bool stored = fsOk && queueAppend(line);
  Serial.printf("[REC] %s%s", stored ? "" : "NOT STORED! ", line);
  if (!stored) beep(1, 1500);          // long beep = call the owner
  else if (e.type == EV_NEW) beep(1, 250);
  else if (e.type != EV_REMOVED) beep(2);
}

// ------------------------------------------------------------------ upload (core 0)
// Apps Script answers a POST with a 302 to the real response; the POST has
// already been executed at that point, so the redirect is fetched with a GET.
bool postJson(const String& body) {
  String resp, loc;
  int code;
  {
    WiFiClientSecure client; client.setInsecure();
    HTTPClient http; http.setTimeout(15000);
    if (!http.begin(client, BACKEND_URL)) return false;
    const char* keys[] = {"Location"};
    http.collectHeaders(keys, 1);
    http.addHeader("Content-Type", "application/json");
    code = http.POST(body);
    loc = http.header("Location");
    if (code == 200) resp = http.getString();
    http.end();
  }
  if ((code == 302 || code == 303) && loc.length()) {
    WiFiClientSecure client; client.setInsecure();
    HTTPClient http; http.setTimeout(15000);
    if (!http.begin(client, loc)) return false;
    code = http.GET();
    if (code == 200) resp = http.getString();
    http.end();
  }
  bool ok = code == 200 && resp.indexOf("\"ok\":true") >= 0;
  if (!ok) Serial.printf("[NET] upload failed, http %d %s\n", code, resp.substring(0, 80).c_str());
  return ok;
}

String envelope(const char* type, const String& payloadKey, const String& payload) {
  String b = "{\"token\":\"" DEVICE_TOKEN "\",\"device\":\"" DEVICE_ID "\",\"fw\":\"" FW_VERSION "\",\"type\":\"";
  b += type; b += "\",\"" + payloadKey + "\":" + payload + "}";
  return b;
}

float readVin() {
  uint32_t mv = 0;
  for (int i = 0; i < 8; i++) mv += analogReadMilliVolts(PIN_VIN_SENSE);
  return mv / 8 / 1000.0f * VIN_DIVIDER;
}

void uploaderTask(void*) {
  uint32_t lastWifiTry = 0, lastHb = 0, backoff = 0, nextTry = 0;
  bool firstHb = true;
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  for (;;) {
    vTaskDelay(pdMS_TO_TICKS(1000));
    uint32_t now = millis();
    if (WiFi.status() != WL_CONNECTED) {
      if (now - lastWifiTry > 30000) { lastWifiTry = now; WiFi.disconnect(); WiFi.begin(WIFI_SSID, WIFI_PASS); }
      continue;
    }
    if (now < nextTry && nextTry - now < 600000) continue; // back-off after a failure
    String line; uint32_t next;
    bool failed = false;
    while (queuePeek(line, next)) {
      if (line.length() < 10 || postJson(envelope("record", "rec", line))) queueAck(next);
      else { failed = true; break; }
    }
    if (!failed && (firstHb || now - lastHb > HEARTBEAT_MIN * 60000UL)) {
      char hb[200];
      snprintf(hb, sizeof(hb),
               "{\"rssi\":%d,\"queue\":%u,\"up\":%lu,\"kg\":%.1f,\"state\":%d,\"scale\":%d,\"rtc\":%d,\"vin\":%.1f,\"ts\":%lu}",
               WiFi.RSSI(), (unsigned)queuedCount, (unsigned long)(now / 1000), (float)liveKg, (int)det.state(),
               (now - lastFrameMs < SCALE_SILENT_MS) ? 1 : 0, rtcOk ? 1 : 0, readVin(), (unsigned long)time(nullptr));
      if (postJson(envelope("hb", "hb", hb))) { lastHb = now; firstHb = false; } else failed = true;
    }
    if (failed) { backoff = backoff ? min<uint32_t>(backoff * 2, 300000) : 15000; nextTry = millis() + backoff; }
    else backoff = 0;
  }
}

// ------------------------------------------------------------------ scale input
void processWeight(float kg) {
  kg -= CONTAINER_TARE_KG;
  liveKg = kg;
  lastFrameMs = millis();
  DetEvent e = det.update(kg, millis());
  if (e.type != EV_NONE) makeRecord(e);
}

void readScale() {
#if SCALE_SOURCE == SRC_RS232
  while (Serial2.available()) {
    uint8_t c = Serial2.read();
    if (sniff) Serial.printf("%02X%c", c, (c == '\n' || c == 0x03) ? '\n' : ' ');
    if (parser.feed(c)) processWeight(parser.kg);
  }
#else
  if (hx.is_ready()) processWeight((hx.read() - hxOffset) / hxScale);
#endif
}

// ------------------------------------------------------------------ serial console
void printStatus() {
  time_t t = time(nullptr);
  Serial.printf("device %s fw %s | weight %.2f kg state %d latched %.2f | frames %u bad %u\n",
                DEVICE_ID, FW_VERSION, (float)liveKg, (int)det.state(), det.latchedKg(),
                (unsigned)parser.frames, (unsigned)parser.badFrames);
  Serial.printf("records %u sessions %u queued %u | wifi %s rssi %d | rtc %s time %s utc %lu | vin %.1f V\n",
                (unsigned)recCounter, (unsigned)sessCounter, (unsigned)queuedCount,
                WiFi.status() == WL_CONNECTED ? "up" : "down", WiFi.RSSI(), rtcOk ? "ok" : "MISSING",
                timeValid() ? "valid" : "INVALID", (unsigned long)t, readVin());
}

void handleConsole() {
  static String cmd;
  while (Serial.available()) {
    char c = Serial.read();
    if (c != '\n' && c != '\r') { cmd += c; continue; }
    cmd.trim();
    if (cmd == "status") printStatus();
    else if (cmd == "sniff on") { sniff = true; Serial.println("raw scale bytes (hex):"); }
    else if (cmd == "sniff off") sniff = false;
    else if (cmd == "test") { DetEvent e; e.type = EV_NEW; e.weightKg = e.peakKg = 12.3f; makeRecord(e);
                              e.type = EV_REMOVED; e.prevKg = 12.3f; e.weightKg = 0; makeRecord(e); }
    else if (cmd == "clearq") { Lock l; LittleFS.remove(QFILE); ackOffset = 0; prefs.putUInt("ack", 0); queuedCount = 0; queueFull = false; }
    else if (cmd == "reboot") ESP.restart();
#if SCALE_SOURCE == SRC_HX711
    else if (cmd == "tare") { hxOffset = hx.read_average(20); prefs.putLong("hxo", hxOffset); Serial.println("zero stored"); }
    else if (cmd.startsWith("cal ")) {
      float known = cmd.substring(4).toFloat();
      if (known > 0) { hxScale = (hx.read_average(20) - hxOffset) / known; prefs.putFloat("hxs", hxScale);
                       Serial.printf("scale factor %.3f counts/kg stored\n", hxScale); }
    }
#endif
    else if (cmd.length()) Serial.println("commands: status | sniff on | sniff off | test | clearq | reboot | tare | cal <kg>");
    cmd = "";
  }
}

// ------------------------------------------------------------------ setup / loop
void setup() {
  Serial.begin(115200);
  for (int p : {PIN_LED_GREEN, PIN_LED_YELLOW, PIN_LED_RED, PIN_BUZZER}) { pinMode(p, OUTPUT); digitalWrite(p, LOW); }
  storeLock = xSemaphoreCreateMutex();
  prefs.begin("scale", false);
  recCounter = prefs.getUInt("rec", 0);
  sessCounter = prefs.getUInt("sess", 0);
  fsOk = LittleFS.begin(true);
  if (fsOk) queueInit();
  setupTime();

  det.cfg.minLoadKg = MIN_LOAD_KG;       det.cfg.zeroBandKg = ZERO_BAND_KG;
  det.cfg.stableTolKg = STABLE_TOL_KG;   det.cfg.stableMs = STABLE_MS;
  det.cfg.minStableSamples = MIN_STABLE_SAMPLES; det.cfg.zeroMs = ZERO_MS;
  det.cfg.rearmKg = REARM_KG;            det.cfg.rearmPct = REARM_PCT;
  det.cfg.unstableTimeoutMs = UNSTABLE_TIMEOUT_MS;
  det.cfg.capacityKg = CAPACITY_KG;      det.cfg.divisionKg = DIVISION_KG;
  // A load was on the scale when power failed: continue that session instead
  // of recording it a second time.
  if (prefs.getBool("open", false)) det.resume(prefs.getFloat("lat", 0), prefs.getFloat("peak", 0), millis());

#if SCALE_SOURCE == SRC_RS232
  Serial2.setRxBufferSize(2048);
  Serial2.begin(SCALE_BAUD, SCALE_FORMAT, PIN_SCALE_RX, PIN_SCALE_TX, SCALE_INVERT);
#else
  hx.begin(PIN_HX_DOUT, PIN_HX_SCK);
  hxOffset = prefs.getLong("hxo", 0);
  hxScale = prefs.getFloat("hxs", 1.0f);
#endif

#if ESP_ARDUINO_VERSION_MAJOR >= 3
  esp_task_wdt_config_t wc = {.timeout_ms = 30000, .idle_core_mask = 0, .trigger_panic = true};
  esp_task_wdt_reconfigure(&wc);
#else
  esp_task_wdt_init(30, true);
#endif
  esp_task_wdt_add(NULL);

  xTaskCreatePinnedToCore(uploaderTask, "uploader", 16384, nullptr, 1, nullptr, 0);
  beep(2);
  printStatus();
}

void loop() {
  esp_task_wdt_reset();
  readScale();
  handleConsole();
  updateLeds();
  if (ntpFlag) { ntpFlag = false; if (rtcOk) rtc.adjust(DateTime((uint32_t)time(nullptr))); }
  delay(5);
}
