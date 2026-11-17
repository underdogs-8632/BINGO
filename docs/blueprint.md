# Smart fish-feed weighing system: engineering blueprint

Farm: 15-acre pond, Haryana. Existing machine: digital platform scale, about 700 kg capacity.
Goal: every feed weighing is recorded and reported automatically, with nothing for the attendant to do.

**How to read the status of each part of this document**

| Label | Meaning |
|---|---|
| TESTED | Logic was run and passed automated tests on a PC (stable-weight detector, serial parser, backend) |
| STANDARD | Uses documented, widely used module pinouts and practices, but has not been built for this project |
| PROVISIONAL | Depends on facts about your machine that are not yet known |
| CONCEPT | Illustration or layout idea, not a manufacturing file |

Nothing in this repository has been run on real hardware yet. The ESP32
firmware could not be compiled here (the build toolchain could not be
downloaded in this environment), so expect to fix small compile errors on first
build.

---

## 1. What I need from you first

The whole design hinges on how the module gets the weight out of your machine. Please send:

1. A photo of the **indicator's front** and its **rating label** (make, model, capacity, division "e" or "d").
2. Photos of the **back and underside** of the indicator showing every connector, including blank or capped ones.
3. If you can open it safely (unplugged): a photo of the **main board**, especially any unpopulated connector marked `RS232`, `TXD`, `RXD`, `COM`, `J…`.
4. The **user manual** or a photo of the settings pages mentioning `baud`, `RS232`, `print`, `continuous`.
5. Where the **load-cell cable** enters, and whether there is a **junction box** under the platform (one cell or four).
6. What the display resolution is (does it step in 0.05, 0.1 or 0.2 kg?).
7. Is the scale **stamped by Legal Metrology** (lead seal on the indicator)?
8. Is there **mains power and any Wi-Fi** at the weighing spot? Which mobile network has the best signal there?
9. How feeding works today: how many feedings a day, typical kg per feeding, is feed weighed in bags, crates or a trolley, and is the tare key used?

Until those arrive, everything below assumes: the indicator has (or can be
given) an RS-232 output, mains power is available, and mobile data coverage
exists. Each assumption has a fallback.

---

## 2. The limitation you must know about: weighed is not fed

The scale proves that a certain weight **stood on the platform**. It cannot
prove the feed went into the pond. An attendant could weigh feed and carry it
elsewhere, weigh the same bags twice on different days, or weigh something
that is not feed.

Affordable ways to close the gap, cheapest first:

| Method | Cost | What it proves |
|---|---|---|
| **Weekly stock reconciliation** (built into the backend): opening stock + purchases − weighed = expected stock; compare with a physical count | ₹0 | Feed that left the store without being weighed, or was weighed but returned, shows up as a difference |
| **Session behaviour flags** (built in): load on the scale for only a few seconds, weighing outside feeding hours, feed removed and put back | ₹0 | Suspicious weighings are marked "CHECK" on your phone |
| **One 4G/Wi-Fi CCTV camera** covering the scale and feed-store door, recording to SD card | ₹2,500–4,000 once | You can look at any flagged weighing by its timestamp. Replaces the daily videos |
| **Feeding-point check-in**: a second ESP32 with a button or RFID reader at the feeding platform, or a camera there | ₹800–3,500 | That someone was at the pond shortly after each weighing |
| **Biological check**: monthly sample weighing of fish vs feed recorded (feed conversion ratio) | labour only | Over months, feed that was never fed shows up as an impossible FCR |

Recommendation: start with the two free methods and one camera at the feed store.

---

## 3. Connecting to the existing machine

See [Graphic 1](graphics/G01-before-after.svg) and [Graphic 2](graphics/G02-system-architecture.svg).

| Approach | Extra cost | Accuracy | Difficulty | Reliability | Risk to the machine |
|---|---|---|---|---|---|
| **A. Read the indicator's serial output** (RS-232; RS-485 or USB-serial handled the same way with a different ₹60–150 adapter) | ₹60–200 | Identical to the display, including its calibration, zero and tare | Low | High | None when wired receive-only; no seal broken if the port is external |
| **E. Replace the indicator** with a new one that has RS-232 (many generic platform indicators offer it) and then use A | ₹2,500–6,000 + recalibration by a scale technician | As good as the new calibration | Medium (technician) | High | Old indicator kept as spare |
| **B. Read the load cells directly** with an HX711: the load-cell cable is moved from the indicator to the module, which becomes the indicator | ₹50–300 | Good only after you calibrate it with known weights; HX711 drifts more with temperature than a commercial indicator | High | Medium | Original display stops working; four 350 Ω cells load the HX711 module's regulator heavily |
| B2. Tap the load-cell signal in parallel while the indicator keeps working | ₹50–300 | Uncertain: the HX711 is not referenced to the indicator's excitation, needs a 5 V supply and level shifting | High | Low–medium | Can disturb the reading and breaks any metrology seal. Not recommended |
| **D. Camera reading the display** (ESP32-CAM + digit recognition) | ₹600–900 | Depends on light, glare, dust on the lens | Medium–high | Low–medium outdoors | None |
| F. Tap the display driver signals inside the indicator | ₹100 | Exact | Very high, model-specific | Medium | High |

**Decision path (Phase 1 settles it):**

1. Indicator has a serial connector, or the manual has a serial/print menu → **A**.
2. No connector, but the board has a labelled, unpopulated serial header → **A** with a three-wire lead soldered by a scale technician (first check the seal question).
3. No serial facility at all → **E** if you want the lowest risk and are happy to spend ₹3–5k; **B** if you want the lowest cost and are comfortable calibrating.
4. **D** only if the machine must not be touched in any way.

Notes for Option A:
- Many indicators only transmit when a menu setting is changed from "print on key" to **continuous** output. Typical defaults are 9600 baud, 8 data bits, no parity, 1 stop bit, but 1200/2400/4800 are common too.
- The data format differs by manufacturer. The firmware's parser handles three common framings and has a `sniff on` mode to show the raw bytes so it can be adjusted with certainty. **Until we see your indicator's output this part is PROVISIONAL.**
- If the scale is used to buy or sell by weight and carries a Legal Metrology seal, do not open the indicator; use an external port or ask the licensed repairer.

The carrier board has positions for both the MAX3232 (Option A) and the HX711 (Option B), so the same hardware serves either outcome.

---

## 4. Hardware

### 4.1 Component choices

| Function | Chosen | Why, and what was rejected |
|---|---|---|
| Controller | **ESP32-WROOM-32 DevKit** | Two cores (weighing never waits for the network), built-in Wi-Fi, 4 MB flash for offline storage, spare UARTs. ESP8266 is only ₹150 cheaper and has one usable UART and less memory for HTTPS |
| Scale interface | **MAX3232 module** (A) / **HX711** (B) | MAX3232 is the standard 3.3 V RS-232 receiver. HX711 is the cheapest adequate load-cell ADC; an ADS1232 is better but costs ten times more and is hard to buy as a module |
| Time | **DS3231** with coin cell | ±2 min/year, keeps time through power cuts. The ESP32's own clock is lost at every power cut and cannot timestamp offline records |
| Offline storage | **ESP32 internal flash (LittleFS)** | About 3,000 records with no extra part. A microSD card adds a connector that corrodes; only worth it in the advanced build |
| Internet | **Wi-Fi to a 4G router** (or the farm's broadband) | See 4.2 |
| Power | **12 V input → buck converter → 5 V**, fed from a **12 V mini DC UPS** | 12 V tolerates long cable runs; the same UPS powers the router. Phone power banks are unsuitable: most switch off at this low current |
| Attendant feedback | **3 LEDs + buzzer** | Language-free. A display is optional |
| Enclosure | **IP65 box, glands underneath, breather vent, silica gel** | Dust, fog and washing-down. See [Graphic 6](graphics/G06-enclosure-installation.svg) |

### 4.2 Wi-Fi or SIM?

| | ESP32 Wi-Fi + separate 4G router/dongle | 4G modem inside the box (SIMCom A7670C) |
|---|---|---|
| Hardware cost | ₹1,200–2,500 for the router | ₹1,200–1,900 for the modem board + antenna |
| Firmware | Simple, uses the ESP32's own HTTPS (provided) | More work: modem driver, its own TLS, 2 A peak supply design (not provided) |
| Field repair | Router replaced from any phone shop | Needs someone who understands the box |
| Extras | Also serves a CCTV camera and visitors' phones | SMS fallback possible when data is down |
| Power | 4–6 W for the router | under 1 W average |

**Recommendation:** Wi-Fi with a 4G router on the mini UPS. Before buying, stand
at the scale with phones on Jio, Airtel and Vi and pick the network with the
strongest data signal. Because every record is stored locally first, an
intermittent connection only delays notifications; it does not lose data. Move
to an integrated modem only for a later product version.

### 4.3 Bill of materials

Full list with part numbers, purposes and links: [`hardware/bom.csv`](../hardware/bom.csv).
Prices are approximate retail prices seen on Indian suppliers in November 2026 and vary by ±30 %.

| Item | Model | ₹ approx. | Needed? |
|---|---|---|---|
| ESP32 DevKit (WROOM-32) | [robu.in](https://robu.in/product/esp32-38pin-development-board-wifibluetooth-ultra-low-power-consumption-dual-core/) | 449 | Essential |
| RS-232 converter | [MAX3232 module](https://robu.in/product/rs232-to-ttl-serial-interface-module/) | 59 | Essential (A) |
| Clock | [DS3231 module](https://robu.in/product-category/rtc-module/) + CR2032 | 155 | Essential |
| 5 V converter | MP1584EN or LM2596 module | 60 | Essential |
| Protection + capacitors | polyfuse 1.1 A, SS34, SMBJ15A, 2 × 470 µF, ceramics | 60 | Essential |
| LEDs, resistors, buzzer, BC547 | – | 45 | Essential |
| Terminals + header sockets + strip-board | 5.08 mm blocks | 180 | Essential |
| IP65 enclosure + 3 glands | ≈158 × 90 × 60 mm | 410 | Essential |
| Data cable | DB9 or 3-core shielded, 2 m | 150 | Essential (A) |
| 12 V 2 A adapter | BIS-marked | 250 | Essential |
| **Module subtotal** | | **≈ 1,820** | |
| 12 V mini DC UPS | router-type, lithium | 1,500 | Recommended |
| 4G Wi-Fi router / dongle | any with SIM slot | 1,800 | If no Wi-Fi at the scale |
| HX711 module | [robu.in](https://robu.in/product/hx711-weighing-sensor-dual-channel-24-bit-precision-ad-weight-pressure-sensor/) | 49 | Only Option B |
| Replacement indicator with RS-232 | via local scale dealer | 2,500–6,000 | Only path E |

### 4.4 Three configurations

| | Ultra-budget | **Recommended** | Advanced |
|---|---|---|---|
| Aim | Cheapest dependable prototype | Best balance | Better connectivity, monitoring, anti-tampering |
| Core | ESP32 + MAX3232 + DS3231 on strip-board | Same, with full input protection, sockets, later a custom PCB | Custom PCB, conformal coated |
| Power | Good 5 V USB charger | 12 V adapter + mini DC UPS | UPS + supply-voltage alerts |
| Internet | Existing Wi-Fi or a phone hotspot | 4G router on the UPS | Integrated A7670C modem with SMS fallback, or router + modem |
| Enclosure | Small IP65 box | IP65 box, glands, vent, conduit | Same + lid tamper switch |
| Extras | LEDs + buzzer | LEDs + buzzer | OLED display, RFID attendant tags, feed-store camera, microSD copy |
| Hardware cost | **₹1,100–1,400** | **₹3,500** with existing Wi-Fi, **₹5,200–5,800** with router | **₹9,000–12,000** |
| Monthly cost | ₹0 | ₹0–300 (SIM) | ₹300–500 |

Essential: ESP32, scale interface, RTC, protected power, LEDs/buzzer, sealed box.
Add later without redesign: UPS, router, camera, RFID (SPI header reserved), display (I²C header reserved).
Not recommended at all: SD card in the basic build, power banks, ESP8266, unprotected 5 V wiring over long cables.

### 4.5 Running costs

| Item | Per month |
|---|---|
| Google Sheet, Apps Script, Telegram | ₹0 |
| SIM for the router (data use is under 100 MB/month without a camera; choose the cheapest plan that keeps the SIM active) | roughly ₹200–300, check current plans |
| Electricity (module 1 W, router 5 W) | under ₹40 |
| Consumables (silica gel, CR2032 every few years) | under ₹10 |
| **Total** | **about ₹250–350, i.e. ₹3,000–4,000 a year** |

---

## 5. Circuit

- Schematic: [Graphic 3](graphics/G03-circuit-connections.svg) (STANDARD for the ESP32 side, PROVISIONAL at the indicator connector).
- ESP32 pins: [Graphic 4](graphics/G04-esp32-pinout.svg).
- Full pin table, netlist, voltages, protection rationale and PCB brief: [`hardware/netlist.md`](../hardware/netlist.md).
- Board placement: [Graphic 5](graphics/G05-pcb-placement.svg) (CONCEPT).
- Enclosure and cable entry: [Graphic 6](graphics/G06-enclosure-installation.svg) (CONCEPT).

Power path: 12 V in → polyfuse → Schottky diode (reverse protection) → TVS diode and 470 µF → buck converter set to 5.1 V → 470 µF → ESP32 `VIN`. The DevKit's own regulator provides 3.3 V for the MAX3232, DS3231 and HX711.

Signal path, Option A: indicator TXD → MAX3232 `R1IN` → `R1OUT` → GPIO16. Ground to ground. Nothing else. With only these two wires the module is electrically incapable of sending anything to the indicator.

Safety: the module is entirely low-voltage (12 V DC). Do not open the mains adapter or the indicator's mains section. Make all connections with power off. Set the buck converter's output with a multimeter before plugging in the ESP32: these modules often ship set to a higher voltage, which would destroy it.

---

## 6. Stable-weight detection (TESTED)

Code: [`firmware/src/StableDetector.h`](../firmware/src/StableDetector.h). Tests: [`firmware/test/test_host.cpp`](../firmware/test/test_host.cpp). Diagram: [Graphic 7](graphics/G07-stable-weight-algorithm.svg).

### 6.1 Idea

A **session** is everything from the moment the scale leaves empty until it
returns to empty. A session gets one `NEW` record at its first stable weight.
If feed is then added or removed and the weight settles again, it gets `ADD` or
`PARTIAL` records. When the scale is empty again it gets `REMOVED`. **The feed
quantity of a session is its highest stable weight.** Totals are sums of
session quantities, so one load can never be counted twice however many
records it produced.

### 6.2 Parameters (all in `config.h`)

| Parameter | Default | Reasoning |
|---|---|---|
| Sampling | every frame from the indicator, typically 5–10 per second; HX711 at 10 per second | Faster adds nothing: a platform takes about a second to settle |
| Spike filter | median of 3 | Removes single corrupted frames |
| Minimum load | 2.0 kg | Ignores a hand, a broom, an empty sack |
| Stable tolerance | 0.2 kg (two display divisions) | Wind and vibration move a 700 kg platform by one division |
| Stabilisation time | 3 s and at least 6 samples | Long enough to ride out a bag being adjusted, short enough not to annoy |
| Re-arm band | 1.0 kg or 2 % of the load, 3 samples in a row | A change smaller than this is drift or a bump, not feed |
| Empty | ≤ 0.5 kg for 2 s, or any stable weight under 2 kg | Works with residue on the platform and with negative readings |
| Unstable timeout | 90 s | A swinging or vibrating load still gets one (flagged) record |

Set the tolerance to two divisions of *your* display and the minimum load to about twenty divisions.

### 6.3 Lifecycle

`IDLE → LOADING → STABILIZING → RECORDED → (LOADING → … → RECORDED)* → IDLE`

- **IDLE**: scale empty. Weight above the minimum load opens a session.
- **LOADING / STABILIZING**: the spread (max − min) of recent samples is tracked. Any sample that breaks the tolerance restarts the timer.
- **RECORDED**: the stable value is latched, a record is written, the buzzer sounds and the green LED goes solid. Nothing more can be recorded until the weight moves away from the latched value by more than the re-arm band.
- Back to **IDLE** when the scale is empty for 2 s.

### 6.4 How real situations are handled

| Situation | Result | Test |
|---|---|---|
| 25.2 → 37.8 → 49.1 → 52.4 → 52.6 → 52.6 … | One `NEW` at 52.6 kg | 1 |
| Load left on the scale for an hour | Still one record | 1 |
| Bags stacked with pauses longer than 3 s | `NEW` 25, `ADD` 50, `ADD` 75.3; session counts 75.3 kg once | 2 |
| Someone leans on the load or bumps it | No record when it returns to the same weight | 3 |
| Part of the load taken off | `PARTIAL`; session still counts its peak | 4 |
| Same feed taken off and put back | Flagged "feed taken off and put back" | 4 |
| Hand, tool or sack under 2 kg; load on for under 3 s | Nothing recorded | 5 |
| Tare pressed with a container, everything lifted off (display goes negative) | Negative counts as empty; next load is a new session | 6 |
| Power cut while loaded | Latched weight restored from flash: no duplicate; any change during the cut is reported correctly | 7 |
| Load that never settles (wind, animal, hanging sack) | One flagged average after 90 s | 8 |
| Corrupted reading (single spike) | Ignored | 9 |
| A person stands on the scale | Recorded as a weighing, but outside a feeding window and short → marked "CHECK" by the backend | – |
| Attendant unloads before the beep | No record; the missed-feeding alert fires. Train: "wait for the beep" | – |

### 6.5 Tare and containers

With Option A the indicator does the taring and the module reads whatever the
display shows, so net weights are recorded as net. If feed is always weighed in
the same crate or trolley and nobody presses tare, put its weight in
`CONTAINER_TARE_KG`. If the indicator's format includes gross/net markers they
are visible in sniff mode and can be recorded once we see them.

### 6.6 What distinguishes one weighing from the next

Only a return to empty. This is deliberately strict: it cannot be fooled by
pauses, bumps, or long waits. The cost is one rule for attendants: clear the
platform between loads.

---

## 7. Software and notifications

### 7.1 Options compared

| Channel | Cost | Reliability | Verdict |
|---|---|---|---|
| **Telegram bot** | Free | High; works in any country; group chats; instant push | **Primary notification** |
| **Google Sheets via Apps Script** | Free | High; data in your own account; easy export | **Database and dashboard** |
| WhatsApp Business Cloud API | Per-message fee, business verification, approved templates | High once set up | Not worth it for one user. Unofficial "free WhatsApp" gateways are unreliable |
| Firebase | Free tier | High | More setup, needs an app or web front-end to be useful |
| MQTT + dashboard (e.g. a hosted broker with Node-RED/Grafana) | Free tiers or ₹400+/month for a small server | Good, but a server to maintain | Useful at 10+ scales, not for one |
| Email | Free | Slow, easily missed | Fallback at most |
| SMS | Needs a modem in the device, or a paid gateway with DLT registration in India | Works without data | Advanced build only |

**Chosen:** ESP32 → HTTPS → Apps Script → Google Sheet, with Telegram for push. Zero recurring cost and no server to maintain.

### 7.2 Architecture

[Graphic 8](graphics/G08-communication-flow.svg) shows the sequence; [Graphic 9](graphics/G09-phone-notification-dashboard.svg) shows the result.

Device (TESTED logic, firmware not yet compiled for ESP32) — [`firmware/`](../firmware):
- Weighing task: read scale → detector → write record to flash → beep.
- Uploader task on the other core: keep Wi-Fi connected, upload stored records oldest-first, acknowledge only on `{"ok":true}`, back off 15 s → 5 min on failure, heartbeat every 15 min.
- Record IDs come from a counter stored in flash, so they never repeat or reset.
- Clock: DS3231, corrected from internet time whenever online. If the clock is ever invalid the record is flagged and the server's receive time is used.

Server (TESTED against simulated Google services) — [`backend/Code.gs`](../backend/Code.gs):
- Rejects wrong tokens; ignores a record it already has (so retries are harmless).
- **Records** tab: every event. **Sessions** tab: one row per load with its final weight. Totals are computed from Sessions.
- Matches each load to a row of the **Schedule** tab to name the feeding and the attendant on duty.
- Flags: outside every feeding window, above/below the expected range, removed after under 15 s, taken off and put back, never settled, power cut, overload.
- Every 15 minutes: "device offline" after 40 min of silence; "missed feeding" when a window closes with no weighing; "no data from indicator" when the indicator is off or the cable is cut.
- 8:30 pm: daily summary with day, 7-day and month totals, per-attendant totals and the stock position.
- Dashboard web page with the same information.

### 7.3 Attendant identification

- Included: by duty roster (Schedule tab). Free, no hardware, as accurate as your roster.
- Advanced: RFID tag tapped before loading (RC522 reader, header reserved on the board, firmware not written yet). Tags can be lent, so treat it as convenience, not proof.

### 7.4 Weighed versus fed in the interface

Everything the system reports is labelled "feed **weighed**". The Stock tab and
the daily summary add the reconciliation: what the store should contain and how
far the last physical count was from that. See section 2.

### 7.5 Security

The device token and dashboard key are simple shared secrets, adequate for
this purpose. The firmware does not verify the server's TLS certificate
(`setInsecure()`), which keeps it working when Google rotates certificates;
the trade-off is that someone controlling your Wi-Fi could read the token.
Use a strong Wi-Fi password and change the token if the router is ever replaced
by someone you do not trust.

---

## 8. Rural conditions

| Threat | Measure |
|---|---|
| Dust, fog, washing down | IP65 box, glands underneath only, breather vent, silica gel, conformal coating on the PCB |
| 45 °C summers | Light-coloured box in shade; parts run far below their limits (the module dissipates about 1 W); 105 °C capacitors |
| Power cuts | 12 V mini UPS for module and router; every record written to flash before upload; session state restored at power-up |
| Dirty power (pumps, generator) | TVS diode, fuse, bulk capacitors; adapter on a surge-protected strip |
| Patchy internet | Offline queue of about 3,000 records; automatic reconnect every 30 s; retry with back-off; duplicates impossible |
| Inexperienced users | No controls at all. Beep + green light means "done". One-page pictorial instruction on the box |
| Cable damage | Cables in 16 mm flexible conduit, strain relief at glands, drip loops; a cut scale cable raises a phone alert within 15 minutes |
| Rodents | Conduit; no cable lying on the floor; glands leave no gaps |
| Lightning | Unplug during severe storms if practical; the TVS protects against induced spikes, not direct strikes |
| Firmware hang | Hardware watchdog restarts the controller after 30 s |

Maintenance: weekly, glance at the LEDs and the dashboard's "last seen"; monthly, wipe the box and check glands and conduit; every six months, replace silica gel, check the clock against your phone, put a known weight (a sealed 50 kg bag is fine) on the scale and compare display, notification and sheet.

---

## 9. Graphics

All ten are in [`docs/graphics/`](graphics/) (open [`index.html`](graphics/index.html) to see them on one page). Regenerate with `python3 tools/make_graphics.py`.

| # | Subject | Status |
|---|---|---|
| 1 | [Before and after](graphics/G01-before-after.svg) | CONCEPT |
| 2 | [System architecture](graphics/G02-system-architecture.svg) | Matches the code |
| 3 | [Circuit connections](graphics/G03-circuit-connections.svg) | STANDARD / PROVISIONAL at J2, J3 |
| 4 | [ESP32 pin-to-pin](graphics/G04-esp32-pinout.svg) | STANDARD; verify your board's pin order |
| 5 | [PCB placement](graphics/G05-pcb-placement.svg) | CONCEPT |
| 6 | [Enclosure and mounting](graphics/G06-enclosure-installation.svg) | CONCEPT |
| 7 | [Stable-weight algorithm](graphics/G07-stable-weight-algorithm.svg) | TESTED logic |
| 8 | [Communication flow](graphics/G08-communication-flow.svg) | Matches the code |
| 9 | [Phone notification and dashboard](graphics/G09-phone-notification-dashboard.svg) | Mock-up with sample data |
| 10 | [Assembly and installation](graphics/G10-assembly-installation.svg) | Build sequence |

---

## 10. Building it

The phase-by-phase guide with tools, costs, and pass criteria is in [`build-guide.md`](build-guide.md).

---

## 11. Final recommendation

1. **Architecture:** existing scale → indicator's serial output → MAX3232 → ESP32 with DS3231 and flash queue → Wi-Fi → 4G router → Google Apps Script → Google Sheet + Telegram. One camera at the feed store and a weekly stock count for verification.
2. **Modify or interface externally?** Interface externally through the serial port, receive-only. Do not touch the load cells or calibration. If there is no serial facility, replacing the indicator with an RS-232 model is safer than tapping the load cells.
3. **Buy first (about ₹900):** ESP32 DevKit, MAX3232 module, DS3231 + CR2032, breadboard and jumper wires, a DB9 cable, a multimeter if you have none (₹400 more). That is enough to find out what your indicator sends, which decides everything else.
4. **Hardware budget:** ₹3,500 if Wi-Fi already reaches the scale; ₹5,200–5,800 with a 4G router and UPS; add ₹3,000 for a camera. Allow ₹3,000–6,000 contingency in case the indicator must be replaced.
5. **Operating cost:** ₹250–350 a month, almost all of it the SIM.
6. **Hardest problems, in order:** (a) getting data out of an indicator of unknown make, (b) proving feed reached the pond, which no scale can do alone, (c) tuning stability thresholds to your site's wind and vibration, (d) keeping connectors dry through winter fog for years, (e) attendants unloading before the beep in the first week.
7. **Towards a product:** one 60 × 45 mm PCB with a bare ESP32-C3/S3 module, on-board MAX3232 and isolated RS-485, DS3231M, LTE Cat-1 modem with eSIM, 9–36 V input, potted in a DIN-rail or pole-mount IP67 housing with M12 connectors; a parser library covering the top ten Indian indicator brands, selected automatically; setup by phone over Bluetooth; over-the-air updates; a multi-farm backend replacing the spreadsheet. At 500 units the hardware is roughly ₹1,500–2,000 a unit. Radio certification (WPC ETA) is needed, simplified by using pre-certified modules; a device that only reads a scale's output is not itself a weighing instrument, but confirm the Legal Metrology position before selling.
