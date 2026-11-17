// StableDetector.h - weighing-event state machine (no Arduino dependencies).
//
// Feed it one filtered-or-raw weight sample at a time with a millisecond
// timestamp. It returns an Event whenever something worth recording happens.
//
// Lifecycle:
//   IDLE -> LOADING -> STABILIZING -> RECORDED -> (LOADING ...) -> IDLE
//
// A "session" is everything between the scale leaving empty and returning to
// empty. A session produces exactly one EV_NEW, then optionally EV_ADD /
// EV_PARTIAL_REMOVE when the load is changed and settles again, and finally
// EV_REMOVED. The feed quantity of a session is its PEAK stable weight, so a
// load that sits on the scale for hours, is bumped, or is lifted and put back
// never counts twice.
#pragma once
#include <stdint.h>
#include <math.h>

struct DetectorConfig {
  float minLoadKg = 2.0f;        // a session starts above this
  float zeroBandKg = 0.5f;       // at or below this (incl. negative) = empty
  float stableTolKg = 0.2f;      // max-min spread allowed while "stable"
  uint32_t stableMs = 3000;      // spread must hold this long
  uint16_t minStableSamples = 8; // and contain at least this many samples
  uint32_t zeroMs = 2000;        // empty must hold this long to end a session
  float rearmKg = 1.0f;          // change needed to leave RECORDED ...
  float rearmPct = 0.02f;        // ... or this fraction of the load, if larger
  uint8_t rearmSamples = 3;      // consecutive samples beyond the re-arm band
  uint32_t unstableTimeoutMs = 90000; // never settles -> record flagged average
  float capacityKg = 700.0f;
  float divisionKg = 0.1f;       // recorded values are rounded to this
};

enum DetState : uint8_t { ST_IDLE, ST_LOADING, ST_STABILIZING, ST_RECORDED };

enum EventType : uint8_t {
  EV_NONE = 0,
  EV_NEW,            // first stable weight of a session
  EV_ADD,            // load increased and re-stabilised (same session)
  EV_PARTIAL_REMOVE, // load decreased to a new non-zero stable value
  EV_REMOVED         // scale returned to empty: session closed
};

enum : uint16_t {
  FLAG_UNSTABLE = 1,   // never settled; value is an average
  FLAG_RELOAD = 2,     // feed was taken off and put back within one session
  FLAG_RESUMED = 4,    // session survived a power cut
  FLAG_OVERLOAD = 8,   // above scale capacity
  FLAG_TIME_UNSYNCED = 16 // set by firmware: clock was not trustworthy
};

struct DetEvent {
  EventType type = EV_NONE;
  float weightKg = 0;   // new stable weight (0 for EV_REMOVED)
  float prevKg = 0;     // previous stable weight in this session
  float peakKg = 0;     // highest stable weight in this session so far
  uint32_t durationMs = 0; // time since session start
  uint16_t flags = 0;
};

class StableDetector {
 public:
  explicit StableDetector(const DetectorConfig& c = DetectorConfig()) : cfg(c) {}
  DetectorConfig cfg;

  DetState state() const { return st; }
  float latchedKg() const { return latched; }
  float peakKg() const { return peak; }
  bool sessionOpen() const { return st != ST_IDLE; }
  bool sessionHasRecord() const { return records > 0; }

  // Restore a session that was open when power failed. The next samples decide
  // what happened meanwhile: same weight -> nothing, different -> ADD/REMOVE.
  void resume(float latchedKgIn, float peakKgIn, uint32_t nowMs) {
    st = ST_RECORDED;
    latched = latchedKgIn;
    peak = peakKgIn;
    sumUp = peakKgIn;
    records = 1;
    sessionFlags = FLAG_RESUMED;
    sessionStart = nowMs;
    beyond = 0;
    resetCandidate(latchedKgIn, nowMs);
  }

  DetEvent update(float w, uint32_t nowMs) {
    DetEvent ev;
    w = median3(w);
    if (w > cfg.capacityKg * 1.02f) sessionFlags |= FLAG_OVERLOAD;

    // stability candidate: restart whenever the spread exceeds tolerance
    if (candN == 0) resetCandidate(w, nowMs);
    else {
      float lo = w < candMin ? w : candMin, hi = w > candMax ? w : candMax;
      if (hi - lo > cfg.stableTolKg) resetCandidate(w, nowMs);
      else { candMin = lo; candMax = hi; candSum += w; candN++; }
    }
    bool stable = candN >= cfg.minStableSamples && (nowMs - candStart) >= cfg.stableMs;
    float mean = roundDiv((float)(candSum / candN));

    // empty detection (negative weights, e.g. tared container removed, count as empty)
    if (w <= cfg.zeroBandKg) { if (!emptySince) emptySince = nowMs ? nowMs : 1; }
    else emptySince = 0;
    bool empty = emptySince && (nowMs - emptySince) >= cfg.zeroMs;
    // a stable residue below the minimum load also counts as empty
    if (stable && mean < cfg.minLoadKg) empty = true;

    switch (st) {
      case ST_IDLE:
        if (w > cfg.minLoadKg) {
          st = ST_LOADING;
          sessionStart = nowMs; unlatchedSince = nowMs;
          latched = 0; peak = 0; sumUp = 0; records = 0; sessionFlags = 0; beyond = 0;
          if (w > cfg.capacityKg * 1.02f) sessionFlags |= FLAG_OVERLOAD;
        }
        break;

      case ST_LOADING:
      case ST_STABILIZING:
        if (empty) { ev = closeSession(nowMs); break; }
        st = (nowMs - candStart) >= 500 ? ST_STABILIZING : ST_LOADING;
        if (stable && mean >= cfg.minLoadKg) {
          ev = latch(mean, nowMs, 0);
        } else if (w > cfg.minLoadKg && (nowMs - unlatchedSince) >= cfg.unstableTimeoutMs) {
          // vibrating / hanging load that never settles: record a flagged average
          ev = latch(roundDiv(ema), nowMs, FLAG_UNSTABLE);
        }
        break;

      case ST_RECORDED: {
        if (empty) { ev = closeSession(nowMs); break; }
        if (fabsf(w - latched) > rearmBand(latched)) {
          if (++beyond >= cfg.rearmSamples) {
            st = ST_LOADING; unlatchedSince = nowMs; beyond = 0;
            resetCandidate(w, nowMs);
          }
        } else beyond = 0;
        break;
      }
    }
    ema = (st == ST_IDLE) ? w : ema + 0.1f * (w - ema);
    return ev;
  }

 private:
  DetState st = ST_IDLE;
  float latched = 0, peak = 0, sumUp = 0, ema = 0;
  uint16_t records = 0, sessionFlags = 0;
  uint32_t sessionStart = 0, unlatchedSince = 0, emptySince = 0;
  uint8_t beyond = 0;
  // stability candidate
  float candMin = 0, candMax = 0; double candSum = 0; uint32_t candN = 0, candStart = 0;
  // median-of-3 spike filter
  float m[3] = {0, 0, 0}; uint8_t mi = 0, mn = 0;

  float rearmBand(float ref) const {
    float p = fabsf(ref) * cfg.rearmPct;
    return p > cfg.rearmKg ? p : cfg.rearmKg;
  }
  float roundDiv(float v) const {
    return cfg.divisionKg > 0 ? roundf(v / cfg.divisionKg) * cfg.divisionKg : v;
  }
  void resetCandidate(float w, uint32_t now) {
    candMin = candMax = w; candSum = w; candN = 1; candStart = now;
  }
  float median3(float w) {
    m[mi] = w; mi = (mi + 1) % 3; if (mn < 3) mn++;
    if (mn < 3) return w;
    float a = m[0], b = m[1], c = m[2];
    if (a > b) { float t = a; a = b; b = t; }
    if (b > c) { float t = b; b = c; c = t; }
    if (a > b) { float t = a; a = b; b = t; }
    return b;
  }
  DetEvent latch(float value, uint32_t now, uint16_t extraFlags) {
    DetEvent ev;
    float diff = value - latched;
    bool first = records == 0;
    st = ST_RECORDED; beyond = 0;
    sessionFlags |= extraFlags;
    // bumped / leaned on and came back to the same weight: not a new record
    if (!first && fabsf(diff) < rearmBand(latched)) return ev;
    if (diff > 0) sumUp += diff;
    ev.prevKg = latched;
    latched = value;
    if (value > peak) peak = value;
    if (sumUp > peak + rearmBand(peak)) sessionFlags |= FLAG_RELOAD;
    records++;
    ev.type = first ? EV_NEW : (diff > 0 ? EV_ADD : EV_PARTIAL_REMOVE);
    ev.weightKg = value; ev.peakKg = peak;
    ev.durationMs = now - sessionStart; ev.flags = sessionFlags;
    return ev;
  }
  DetEvent closeSession(uint32_t now) {
    DetEvent ev;
    if (records > 0) { // sessions that never produced a record end silently
      ev.type = EV_REMOVED; ev.weightKg = 0; ev.prevKg = latched; ev.peakKg = peak;
      ev.durationMs = now - sessionStart; ev.flags = sessionFlags;
    }
    st = ST_IDLE; latched = 0; records = 0; beyond = 0;
    return ev;
  }
};
