// Host-side tests for the detector and parser. Build and run on any PC:
//   g++ -std=c++17 -Wall -I firmware/src firmware/test/test_host.cpp -o /tmp/t && /tmp/t
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <string>
#include "StableDetector.h"
#include "ScaleParser.h"

static int fails = 0;
#define CHECK(c) do { if (!(c)) { printf("  FAIL line %d: %s\n", __LINE__, #c); fails++; } } while (0)

struct Sim {
  StableDetector d;
  uint32_t t = 1000;
  std::vector<DetEvent> ev;
  // hold weight w for `secs` seconds at 10 Hz with +-noise kg of jitter
  void hold(float w, float secs, float noise = 0.03f) {
    int nS = (int)(secs * 10);
    for (int i = 0; i < nS; i++) {
      float j = noise * (((rand() % 2001) - 1000) / 1000.0f);
      DetEvent e = d.update(w + j, t);
      if (e.type != EV_NONE) ev.push_back(e);
      t += 100;
    }
  }
  void ramp(float a, float b, float secs) {
    int nS = (int)(secs * 10);
    for (int i = 0; i < nS; i++) {
      DetEvent e = d.update(a + (b - a) * i / nS, t);
      if (e.type != EV_NONE) ev.push_back(e);
      t += 100;
    }
  }
};
static bool near(float a, float b, float tol = 0.11f) { return fabsf(a - b) <= tol; }

int main() {
  srand(7);

  printf("1. example from the brief: 25.2 > 37.8 > 49.1 > 52.4 > 52.6 ...\n");
  { Sim s; s.hold(0, 3);
    for (float w : {25.2f, 37.8f, 49.1f, 52.4f}) s.hold(w, 0.6f);
    s.hold(52.6f, 6);
    CHECK(s.ev.size() == 1); CHECK(s.ev[0].type == EV_NEW); CHECK(near(s.ev[0].weightKg, 52.6f));
    s.hold(52.6f, 3600); // left on the scale for an hour: no duplicates
    CHECK(s.ev.size() == 1);
    s.ramp(52.6f, 0, 2); s.hold(0, 4);
    CHECK(s.ev.size() == 2); CHECK(s.ev[1].type == EV_REMOVED); CHECK(near(s.ev[1].peakKg, 52.6f));
  }

  printf("2. bags added with pauses: one NEW, then ADDs, peak is the total\n");
  { Sim s; s.hold(0, 3); s.ramp(0, 25, 1); s.hold(25, 5); s.ramp(25, 50, 1); s.hold(50, 5);
    s.ramp(50, 75.3f, 1); s.hold(75.3f, 5); s.ramp(75.3f, 0, 2); s.hold(0, 4);
    CHECK(s.ev.size() == 4);
    CHECK(s.ev[0].type == EV_NEW && near(s.ev[0].weightKg, 25));
    CHECK(s.ev[1].type == EV_ADD && near(s.ev[1].weightKg, 50) && near(s.ev[1].prevKg, 25));
    CHECK(s.ev[2].type == EV_ADD && near(s.ev[2].peakKg, 75.3f));
    CHECK(s.ev[3].type == EV_REMOVED && near(s.ev[3].peakKg, 75.3f) && !(s.ev[3].flags & FLAG_RELOAD));
  }

  printf("3. load bumped / leaned on, returns to same weight: no new record\n");
  { Sim s; s.hold(0, 3); s.ramp(0, 40, 1); s.hold(40, 5);
    s.hold(47, 1.0f); s.hold(40, 6);          // someone leans on it for a second
    s.hold(40.4f, 30);                         // small drift inside the re-arm band
    CHECK(s.ev.size() == 1);
  }

  printf("4. partial unload, then reload of the same feed is flagged\n");
  { Sim s; s.hold(0, 3); s.ramp(0, 50, 1); s.hold(50, 5); s.ramp(50, 30, 1); s.hold(30, 5);
    CHECK(s.ev.size() == 2 && s.ev[1].type == EV_PARTIAL_REMOVE && near(s.ev[1].weightKg, 30));
    CHECK(near(s.ev[1].peakKg, 50));
    s.ramp(30, 50, 1); s.hold(50, 5);
    CHECK(s.ev.size() == 3 && s.ev[2].type == EV_ADD && near(s.ev[2].peakKg, 50));
    CHECK(s.ev[2].flags & FLAG_RELOAD);
  }

  printf("5. brief touch below min load / quick on-off: nothing recorded\n");
  { Sim s; s.hold(0, 3); s.hold(1.2f, 10); s.hold(0, 3);
    s.ramp(0, 30, 0.5f); s.hold(30, 1.5f); s.ramp(30, 0, 0.5f); s.hold(0, 4);
    CHECK(s.ev.empty()); CHECK(s.d.state() == ST_IDLE);
  }

  printf("6. tared container: net goes negative when everything is lifted off\n");
  { Sim s; s.hold(0, 3); s.ramp(0, 35.5f, 1); s.hold(35.5f, 5); s.ramp(35.5f, -4.8f, 1); s.hold(-4.8f, 5);
    CHECK(s.ev.size() == 2 && s.ev[1].type == EV_REMOVED);
    s.hold(0, 3); s.ramp(0, 20, 1); s.hold(20, 5);
    CHECK(s.ev.size() == 3 && s.ev[2].type == EV_NEW && near(s.ev[2].weightKg, 20));
  }

  printf("7. power cut with load on the scale: resume, no duplicate\n");
  { Sim s; s.d.resume(52.6f, 52.6f, s.t); s.hold(52.6f, 20);
    CHECK(s.ev.empty());
    s.ramp(52.6f, 0, 1); s.hold(0, 4);
    CHECK(s.ev.size() == 1 && s.ev[0].type == EV_REMOVED && (s.ev[0].flags & FLAG_RESUMED));
  }
  { Sim s; s.d.resume(52.6f, 52.6f, s.t); s.hold(0, 4); // load removed during the outage
    CHECK(s.ev.size() == 1 && s.ev[0].type == EV_REMOVED);
  }
  { Sim s; s.d.resume(52.6f, 52.6f, s.t); s.hold(80, 6); // feed added during the outage
    CHECK(s.ev.size() == 1 && s.ev[0].type == EV_ADD && near(s.ev[0].weightKg, 80));
  }

  printf("8. load that never settles: one flagged record, not a stream\n");
  { Sim s; s.hold(0, 3);
    for (int i = 0; i < 2400; i++) { // 4 minutes of +-1.5 kg swinging around 60
      DetEvent e = s.d.update(60 + 1.5f * sinf(i * 0.9f), s.t); s.t += 100;
      if (e.type != EV_NONE) s.ev.push_back(e);
    }
    CHECK(s.ev.size() == 1 && (s.ev[0].flags & FLAG_UNSTABLE) && near(s.ev[0].weightKg, 60, 1.6f));
  }

  printf("9. single-sample spikes are filtered\n");
  { Sim s; s.hold(0, 3); s.ramp(0, 45, 1); s.hold(45, 2);
    DetEvent e = s.d.update(300, s.t); s.t += 100; CHECK(e.type == EV_NONE);
    s.hold(45, 2.5f);
    CHECK(s.ev.size() == 1 && near(s.ev[0].weightKg, 45));
  }

  printf("10. serial parser\n");
  { ScaleParser p; int got = 0; float last = 0;
    auto run = [&](const std::string& bytes) { got = 0; for (unsigned char c : bytes) if (p.feed(c)) { got++; last = p.kg; } };
    run("ST,GS,+  52.6kg\r\n"); CHECK(got == 1 && near(last, 52.6f, 0.001f) && p.hasStableFlag && p.stableFlag);
    run("US,NT,-   4.8 kg\r\n"); CHECK(got == 1 && near(last, -4.8f, 0.001f) && !p.stableFlag);
    run("   123.45\r"); CHECK(got == 1 && near(last, 123.45f, 0.001f));
    run("  52600 g\r\n"); CHECK(got == 1 && near(last, 52.6f, 0.001f));
    run("=6.25000=6.25000=0.00100="); CHECK(got == 3 && near(last, 100.0f, 0.001f));
    run("\x02+000526" "1" "1B\x03"); CHECK(got == 1 && near(last, 52.6f, 0.001f));
    run("\x02-000048" "1" "1B\x03"); CHECK(got == 1 && near(last, -4.8f, 0.001f));
    run("garbage\r\n"); CHECK(got == 0);
  }

  printf(fails ? "\n%d CHECK(S) FAILED\n" : "\nALL TESTS PASSED\n", fails);
  return fails ? 1 : 0;
}
