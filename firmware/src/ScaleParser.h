// ScaleParser.h - turns the indicator's serial byte stream into weights (kg).
// No Arduino dependencies. Handles the three framings that cover most
// platform-scale indicators sold in India:
//
//   1. ASCII lines ending in CR/LF, e.g.  "ST,GS,+  52.6kg\r\n", "  52.6 kg\r\n"
//   2. Yaohua-style "=" frames with the digits reversed, e.g. "=6.25000" = 52.6
//   3. STX/ETX frames: 0x02, sign, 6 digits, decimal-places digit, 2 check, 0x03
//
// THE ACTUAL FORMAT OF YOUR INDICATOR IS NOT YET KNOWN. Use the firmware's
// "sniff on" console command to capture real bytes, then confirm or adjust.
#pragma once
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
#include <ctype.h>

class ScaleParser {
 public:
  float kg = 0;             // last parsed weight
  bool hasStableFlag = false; // frame carried an explicit ST/US marker
  bool stableFlag = false;
  uint32_t frames = 0, badFrames = 0;

  // Returns true when a complete frame was parsed into `kg`.
  bool feed(uint8_t c) {
    if (c == 0x02) { n = 0; mode = M_STX; return false; }
    if (c == 0x03 && mode == M_STX) { bool ok = parseStx(); n = 0; mode = M_LINE; return done(ok); }
    if (c == '=') {            // delimiter of reversed frames
      bool ok = (mode == M_REV && n > 0) ? parseReversed() : false;
      bool had = mode == M_REV && n > 0;
      n = 0; mode = M_REV;
      return had ? done(ok) : false;
    }
    if (c == '\r' || c == '\n') {
      if (n == 0) return false;
      bool ok = (mode == M_REV) ? parseReversed() : parseLine();
      n = 0; mode = M_LINE;
      return done(ok);
    }
    if (n < sizeof(buf) - 1) buf[n++] = (char)c; else { n = 0; badFrames++; }
    return false;
  }

 private:
  enum Mode : uint8_t { M_LINE, M_REV, M_STX };
  Mode mode = M_LINE;
  char buf[48];
  uint8_t n = 0;

  bool done(bool ok) { if (ok) frames++; else badFrames++; return ok; }

  // First signed decimal number in s; spaces allowed between sign and digits.
  static bool firstNumber(const char* s, float* out, const char** end) {
    for (const char* p = s; *p; p++) {
      if (!isdigit((unsigned char)*p)) continue;
      const char* q = p; int neg = 0;
      while (q > s && q[-1] == ' ') q--;
      if (q > s && q[-1] == '-') neg = 1;
      char tmp[20]; uint8_t k = 0; bool dot = false;
      while (*p && k < sizeof(tmp) - 1) {
        if (isdigit((unsigned char)*p)) tmp[k++] = *p;
        else if (*p == '.' && !dot && isdigit((unsigned char)p[1])) { dot = true; tmp[k++] = '.'; }
        else break;
        p++;
      }
      tmp[k] = 0;
      *out = (float)atof(tmp) * (neg ? -1.0f : 1.0f);
      *end = p;
      return true;
    }
    return false;
  }

  bool parseLine() {
    buf[n] = 0;
    float v; const char* e;
    if (!firstNumber(buf, &v, &e)) return false;
    while (*e == ' ') e++;
    char u0 = (char)tolower((unsigned char)e[0]), u1 = (char)tolower((unsigned char)e[1]);
    if (u0 == 'g') v /= 1000.0f;                  // grams
    else if (u0 == 't') v *= 1000.0f;             // tonnes
    else if (u0 == 'l' && u1 == 'b') v *= 0.45359237f;
    kg = v;
    hasStableFlag = false;
    if (strstr(buf, "ST")) { hasStableFlag = true; stableFlag = true; }
    if (strstr(buf, "US")) { hasStableFlag = true; stableFlag = false; }
    return true;
  }

  bool parseReversed() {
    char r[48];
    for (uint8_t i = 0; i < n; i++) r[i] = buf[n - 1 - i];
    r[n] = 0;
    float v; const char* e;
    if (!firstNumber(r, &v, &e)) return false;
    kg = v; hasStableFlag = false;
    return true;
  }

  bool parseStx() {
    if (n < 8 || (buf[0] != '+' && buf[0] != '-')) return false;
    long val = 0;
    for (uint8_t i = 1; i <= 6; i++) {
      if (!isdigit((unsigned char)buf[i])) return false;
      val = val * 10 + (buf[i] - '0');
    }
    if (!isdigit((unsigned char)buf[7])) return false;
    float v = (float)val;
    for (int d = buf[7] - '0'; d > 0; d--) v /= 10.0f;
    kg = buf[0] == '-' ? -v : v; hasStableFlag = false;
    return true;
  }
};
