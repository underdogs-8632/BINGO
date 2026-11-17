// config.h - everything you normally need to edit is in this file.
#pragma once

// ---------- identity & network ----------
#define DEVICE_ID      "SCALE-01"
#define WIFI_SSID      "YOUR_WIFI_NAME"
#define WIFI_PASS      "YOUR_WIFI_PASSWORD"
// Web-app URL from backend/README.md step 4 (ends in /exec)
#define BACKEND_URL    "https://script.google.com/macros/s/PASTE_DEPLOYMENT_ID/exec"
// Must equal DEVICE_TOKEN in the Apps Script properties
#define DEVICE_TOKEN   "change-this-long-random-string"

// ---------- where the weight comes from ----------
#define SRC_RS232 1   // Option A: indicator's serial output through MAX3232
#define SRC_HX711 2   // Option B: HX711 on the load-cell signal
#define SCALE_SOURCE SRC_RS232

// Option A serial settings - confirm against the indicator's manual / sniff mode
#define SCALE_BAUD     9600
#define SCALE_FORMAT   SERIAL_8N1
#define SCALE_INVERT   false   // true only if you bypass the MAX3232 with a raw inverted line

// ---------- pins (ESP32 DevKit, see docs/graphics/G04) ----------
#define PIN_SCALE_RX   16   // <- MAX3232 R1OUT
#define PIN_SCALE_TX   17   // -> MAX3232 T1IN (only for indicators that must be polled)
#define PIN_SDA        21   // DS3231
#define PIN_SCL        22
#define PIN_HX_DOUT    32   // Option B
#define PIN_HX_SCK     33
#define PIN_LED_GREEN  25   // weighing status
#define PIN_LED_YELLOW 26   // network / queue
#define PIN_LED_RED    27   // fault
#define PIN_BUZZER     14   // active buzzer through NPN transistor
#define PIN_VIN_SENSE  34   // supply voltage through 100k / 22k divider
#define VIN_DIVIDER    5.545f   // (100k + 22k) / 22k

// ---------- weighing behaviour (explained in docs/blueprint.md section 6) ----------
#define CAPACITY_KG        700.0f
#define DIVISION_KG        0.1f    // display resolution of your scale
#define MIN_LOAD_KG        2.0f
#define ZERO_BAND_KG       0.5f
#define STABLE_TOL_KG      0.2f    // use about 2 display divisions
#define STABLE_MS          3000
#define MIN_STABLE_SAMPLES 6
#define ZERO_MS            2000
#define REARM_KG           1.0f
#define REARM_PCT          0.02f
#define UNSTABLE_TIMEOUT_MS 90000
#define CONTAINER_TARE_KG  0.0f    // fixed crate/trolley weight to subtract, if any

// ---------- housekeeping ----------
#define HEARTBEAT_MIN      15
#define SCALE_SILENT_MS    10000   // no data for this long = "scale not talking" fault
#define QUEUE_MAX_BYTES    600000  // ~3000 records of offline storage
#define FW_VERSION         "1.0.0"
