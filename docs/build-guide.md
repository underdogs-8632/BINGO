# Build guide: seven phases

Each phase lists what to do, the tools, the cost, and what "done" means. Do not
start a phase until the previous one passes. Overview: [Graphic 10](graphics/G10-assembly-installation.svg).

Safety that applies throughout: work with power disconnected; the module is
12 V DC only, never open mains adapters or the mains section of the indicator;
measure the buck converter's output before connecting the ESP32; if the scale
carries a Legal Metrology seal, do not break it.

---

## Phase 1 – Investigation (1–2 days, ₹0–400)

Tools: phone camera, screwdriver, multimeter (₹400).

1. Photograph the indicator: front, label, back, underside, every connector. Note make, model, capacity, division.
2. Look for a 9-pin D connector, a round 3–5 pin connector, an RJ socket, a USB-B socket, or a blanking plate marked RS232/COM/PRINTER.
3. Find the manual (search the model number) and look for serial settings: baud rate, "continuous / stream" versus "print key" mode.
4. If there is a connector: with the indicator on, measure DC volts between pin 5 (ground) and pins 2 and 3 of a DB9. The transmit pin sits at about −5 to −12 V when idle. Write down which pin it is.
5. If there is no connector and no seal: unplug, open the case, photograph the board, look for unpopulated pads labelled TXD/RXD/GND or a missing MAX232 chip.
6. Follow the load-cell cable: one cell or a junction box with four? (Only matters for Option B.)
7. Check the site: mains socket near the scale? Wi-Fi? Which mobile network is strongest (run a speed test at the scale)?
8. Send me the photos and notes.

**Done when:** you know (a) whether a serial output exists and on which pin, (b) its baud rate or at least the candidates, (c) which internet path you will use.

## Phase 2 – Prototype (half a day, about ₹900)

Parts: ESP32 DevKit, MAX3232 module, DS3231 + CR2032, breadboard, jumper wires, DB9 cable, USB cable.
Tools: laptop.

1. Wire on the breadboard exactly as [Graphic 4](graphics/G04-esp32-pinout.svg): MAX3232 VCC→3V3, GND→GND, R1OUT (often labelled `RXD` or `TTL-TX` on modules; it is the 3.3 V output)→GPIO16; DS3231 VCC→3V3, GND→GND, SDA→21, SCL→22. Add one LED with 330 Ω on GPIO25 and the buzzer if you have it.
2. Power from the laptop's USB only.
3. Install [VS Code](https://code.visualstudio.com/) with the PlatformIO extension, open the `firmware` folder, edit `src/config.h` (Wi-Fi name and password; leave the backend URL for Phase 3), press **Upload**, then **Monitor** (115200 baud).
4. Type `status`. You should see the device ID, `rtc ok`, and the Wi-Fi state.
5. Take the laptop and breadboard to the scale. Connect **ground first**, then the indicator's transmit pin to the MAX3232's RS-232 input.
6. Type `sniff on`. Put a weight on the scale. You should see hexadecimal bytes scrolling. If nothing appears: enable continuous output in the indicator's menu, try the other DB9 pin, try other baud rates in `config.h` (9600, 4800, 2400, 1200).
7. Type `sniff off`, then `status` a few times while changing the load: the `weight` shown must equal the display.
8. If the weight is wrong or missing, copy 20 lines of the sniff output and send them to me; the parser will be adjusted to your indicator's format.

**Done when:** `status` shows the same weight as the display for at least five different loads, including zero.

## Phase 3 – Firmware and backend (half a day, ₹0)

1. Follow [`backend/README.md`](../backend/README.md): Telegram bot, Google Sheet, script properties, `setup`, deploy.
2. Put the web-app URL and token into `config.h`, upload again.
3. Type `test` in the serial monitor. Within about 10 seconds a "Feed Measurement Recorded" message for 12.3 kg should arrive, and rows appear in Records and Sessions. Delete those rows.
4. Set your thresholds in `config.h`: `DIVISION_KG` = your display step, `STABLE_TOL_KG` = two steps, `MIN_LOAD_KG` ≈ twenty steps, `CAPACITY_KG`.
5. Fill in the Schedule tab with your real feeding times and roster.

**Done when:** a real weighing on the scale produces one phone message with the right weight and time, and the dashboard link shows it.

## Phase 4 – Testing (3 days beside the scale, ₹0)

First run the PC tests to confirm the logic is intact after any edits:

```bash
g++ -std=c++17 -I firmware/src firmware/test/test_host.cpp -o /tmp/t && /tmp/t
node backend/test_mock.js
```

Then on the real scale, with a helper and some feed bags:

| # | Do this | Expected |
|---|---|---|
| 1 | Place one bag, wait | One beep, one message, weight equals display |
| 2 | Leave it 30 minutes | No further messages |
| 3 | Add two bags one at a time with 5 s pauses | "Feed added" messages; Sessions tab shows one row with the total |
| 4 | Push down on the load briefly | No message |
| 5 | Remove one bag | "Part of the load removed"; session total unchanged |
| 6 | Put the same bag back | Message flagged "taken off and put back" |
| 7 | Clear the scale | Session row becomes CLOSED |
| 8 | Put a bag on and take it off within 2 s | Nothing recorded |
| 9 | Switch the router off, do three weighings, switch it on | Yellow LED blinks; all three arrive later, in order, with the original times, no duplicates |
| 10 | With a load latched (green solid), pull the module's power for a minute | No second record for that load after power returns |
| 11 | Unplug the scale data cable for 20 minutes | "No data from the weighing indicator" alert, then "data is back" |
| 12 | Compare ten weighings across the range (5 kg to the heaviest normal load): display vs sheet | Identical with Option A; within one division with Option B |

Also leave it running for three normal working days and compare the day's sheet with the attendants' own notes.

**Done when:** all 12 cases pass and three days show no duplicate, no missed weighing and no false record. If the wind causes missed or late records, raise `STABLE_TOL_KG` by one division; if intermediate records annoy you while stacking bags, raise `STABLE_MS` to 5000.

## Phase 5 – Board (1–2 weeks elapsed, ₹600–1,600)

Tools: soldering iron (₹500–900), solder, side cutters, multimeter.

1. First unit: build on strip-board following [`hardware/netlist.md`](../hardware/netlist.md) and [Graphic 3](graphics/G03-circuit-connections.svg), using header sockets for every module.
2. Before fitting any module: apply 12 V, set the buck converter to 5.1 V, check 0 V between the two ground points, check polarity at every socket.
3. Reverse the 12 V supply on purpose once: nothing should happen (and nothing should get warm).
4. Fit the modules, repeat Phase 4 cases 1, 9 and 10.
5. When the strip-board unit has run for a month, draw the PCB in KiCad from the same netlist and order five boards. Keep one assembled spare.

**Done when:** the soldered board passes the same tests as the breadboard and draws under 150 mA at 12 V.

## Phase 6 – Farm installation (half a day, ₹800–3,500 for box, glands, conduit, UPS, router)

Tools: drill with step bit, screwdrivers, cable ties, conduit clips, silicone sealant.

1. Drill the gland holes in the **bottom** face of the box only. Fit glands, vent and PCB stand-offs.
2. Mount the box beside the indicator, out of the loading path, LEDs at eye level, shaded. It must not touch the platform.
3. Run the data cable and the 12 V cable in flexible conduit with a drip loop below each gland.
4. Put the UPS, adapter and router in the feed store or another dry place; fix the router high up with line of sight to the box if possible.
5. Tighten glands, add silica gel, close the lid.
6. Stick a pictorial label on the box: load → wait for beep and green light → unload.
7. Do three test weighings and confirm the messages arrive.
8. Train each attendant in two minutes, and tell them plainly that every weighing is recorded with its time.

**Done when:** three weighings by an attendant, without your help, arrive correctly on your phone.

## Phase 7 – Long-term operation

1. **Reports:** the 8:30 pm summary arrives automatically. Bookmark the dashboard.
2. **Fault alerts** (automatic): device offline, indicator silent, missed feeding, unusual weighing.
3. **Weekly:** count the feed store and add a `COUNT` row; add a `PURCHASE` row at every delivery. Investigate differences of more than a bag.
4. **Parallel run:** keep the old video routine for two weeks and compare. Then stop the videos.
5. **Maintenance:** as listed in the blueprint, section 8.
6. **Spares:** one programmed ESP32, one MAX3232 module, one adapter (about ₹800 total).
7. **Growth:** a second scale needs only a second module with `DEVICE_ID "SCALE-02"`; the same sheet, bot and dashboard handle it. Beyond about ten devices, move the backend to a small server with a proper database.

**Done when:** a month has passed with daily summaries, at least one stock reconciliation, and no manual videos.
