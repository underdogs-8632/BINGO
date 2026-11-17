# Hardware specification: netlist, pin table and PCB brief

**Status: provisional.** The ESP32 side uses standard, well-documented module
pinouts. The indicator side (J2) and Option B (J3/U4) depend on your machine and
must be confirmed in Phase 1. Nothing here has been built or measured yet.

No `.kicad_sch` / `.kicad_pcb` files are included: hand-written KiCad files
that have never been opened in KiCad would be untrustworthy. This document is
the complete input needed to draw them (about two hours in KiCad 8 using the
footprints named below).

## 1. ESP32 pin-to-pin table

| ESP32 pin | Net | Goes to | Direction | Notes |
|---|---|---|---|---|
| VIN | +5V | U1 buck output via C2 | power in | 5.0 to 5.2 V. Never connect USB and VIN supply at the same time on the bench without a diode |
| 3V3 | +3V3 | U2 VCC, U3 VCC, U4 VCC, J6-1 | power out | From the DevKit's regulator; total external load under 100 mA |
| GND (both) | GND | Everything | – | Single ground; star point at J1 |
| GPIO16 (RX2) | SCALE_RX | U2 R1OUT | in | Weight data from the indicator |
| GPIO17 (TX2) | SCALE_TX | U2 T1IN | out | Only needed if the indicator must be polled |
| GPIO21 | SDA | U3 SDA, J6-3 | I²C | Pull-ups are on the DS3231 module |
| GPIO22 | SCL | U3 SCL, J6-4 | I²C | |
| GPIO32 | HX_DOUT | U4 DOUT | in | Option B only |
| GPIO33 | HX_SCK | U4 SCK | out | Option B only |
| GPIO25 | LED_G | R1 330 Ω → D3 → GND | out | Green: blinking = weighing, solid = recorded |
| GPIO26 | LED_Y | R2 330 Ω → D4 → GND | out | Yellow: solid = online, blinking = records waiting, off = no Wi-Fi |
| GPIO27 | LED_R | R3 330 Ω → D5 → GND | out | Red: solid = no scale data / storage fault, blinking = clock invalid |
| GPIO14 | BUZ | R4 1 kΩ → Q1 base | out | Q1 BC547: emitter GND, collector to BZ1 −; BZ1 + to +5V |
| GPIO34 | VIN_SENSE | R7/R8 midpoint, C5 100 nF to GND | analog in | R7 100 kΩ to +12V_P, R8 22 kΩ to GND. 12 V → 2.16 V; 24 V → 4.3 V is too high, so change R8 to 10 kΩ for 24 V systems |
| GPIO18/19/23/5/4 | SPI (reserved) | J5 header | – | For RC522 RFID or microSD later |
| GPIO0/2/12/15 | – | not connected | – | Boot-strapping pins, left free deliberately |

## 2. Netlist

```
+12V_IN : J1-1, F1-1
N_FUSE  : F1-2, D1-anode
+12V_P  : D1-cathode, D2-cathode, C1+, U1-IN+, R7-1
+5V     : U1-OUT+, C2+, U5-VIN, BZ1+
+3V3    : U5-3V3, U2-VCC, U3-VCC, U4-VCC, J6-1, C3..C6 (+)
GND     : J1-2, D2-anode, C1-, C2-, U1-IN-, U1-OUT-, U5-GND(x2), U2-GND, U3-GND, U4-GND,
          J2-3, J6-2, D3/D4/D5 cathodes, Q1-E, R8-2, C5-2
SCALE_RX: U5-GPIO16, U2-R1OUT          RS_TXD_IN : J2-1, U2-R1IN   (indicator TXD)
SCALE_TX: U5-GPIO17, U2-T1IN           RS_RXD_OUT: J2-2, U2-T1OUT  (indicator RXD, optional)
SDA     : U5-GPIO21, U3-SDA, J6-3      SCL       : U5-GPIO22, U3-SCL, J6-4
HX_DOUT : U5-GPIO32, U4-DOUT           HX_SCK    : U5-GPIO33, U4-SCK
LC_E+   : U4-E+, J3-1    LC_E- : U4-E-, J3-2    LC_A+ : U4-A+, J3-3    LC_A- : U4-A-, J3-4
LED_G   : U5-GPIO25, R1-1 ; R1-2, D3-anode     (same pattern for LED_Y/R2/D4 on GPIO26, LED_R/R3/D5 on GPIO27)
BUZ     : U5-GPIO14, R4-1 ; R4-2, Q1-B ; Q1-C, BZ1-
VIN_SENSE: U5-GPIO34, R7-2, R8-1, C5-1
```

## 3. Voltages and limits

| Rail | Nominal | Allowed | Source | Typical / peak load |
|---|---|---|---|---|
| +12V_IN | 12 V | 9 to 24 V DC | adapter or mini UPS | 60 mA / 250 mA |
| +5V | 5.1 V | 4.9 to 5.25 V | U1 (set with its trimmer **before** fitting U5) | 120 mA / 450 mA during Wi-Fi transmit |
| +3V3 | 3.3 V | 3.2 to 3.4 V | regulator on the DevKit | under 60 mA external |
| RS-232 lines | ±5 to ±12 V | ±25 V max at U2 R1IN | indicator | – |

## 4. Protection, and why each part exists

| Part | Protects against |
|---|---|
| F1 polyfuse 1.1 A | Short circuits inside the box; resets when the fault is removed |
| D1 SS34 | Supply connected backwards |
| D2 SMBJ15A | Voltage spikes from pump motors, generators and nearby lightning on the supply cable |
| C1, C2 | Supply dips; Wi-Fi current bursts resetting the ESP32 |
| U2 MAX3232 | RS-232 voltages (up to ±12 V) that would destroy a GPIO; has ±15 kV ESD protection on the cable side |
| Receive-only wiring (J2-1 and GND only) | Any possibility of the module disturbing the indicator: with only the indicator's transmit line connected, the module can listen but cannot send |
| Q1 | Buzzer current (about 30 mA) exceeding what a GPIO should supply |
| Sockets for U1–U5 | Long repair times: a failed module is swapped in a minute |

Precautions for the weighing machine: never connect anything to the load-cell
cable while the indicator is in use (Option A does not touch it); power the
indicator and the module from the same socket strip so their grounds are at the
same potential; connect signal ground (DB9 pin 5) first and disconnect it last.

## 5. PCB brief (for KiCad or any PCB service)

- Board: 100 × 80 mm, 2 layers, FR-4 1.6 mm, 1 oz copper, HASL, green mask, 4 × M3 holes 4 mm from the corners.
- Footprints: U5 = 2 × `PinSocket_1x15_P2.54mm_Vertical`, row spacing 25.4 mm for the 30-pin DOIT board (**measure your board**: 38-pin boards differ);
  U2/U3 = `PinSocket_1x04_P2.54mm`; U4 = 2 × `PinSocket_1x04/1x06_P2.54mm`; U1 = 4 pads at the module's corner spacing (measure);
  J1–J4 = `TerminalBlock_Phoenix_MKDS-1,5-x_P5.08mm`; D1/D2 = `D_SMA` / `D_SMB`; F1 = radial 5.1 mm; C1/C2 = radial D8 P3.5; LEDs 5 mm; Q1 TO-92; BZ1 12 mm P7.6.
- Rules: ground plane on the bottom layer; 1.0 mm tracks for +12V_P and +5V, 0.3 mm for signals, 0.3 mm clearance; no copper under the ESP32 antenna
  (top 10 mm of the board); HX711 input pair routed side by side, away from U1; test pads on +12V_P, +5V, +3V3, GND, SCALE_RX, SDA, SCL.
- Cost: 5 boards from an Indian or overseas prototype service is typically ₹600–1,500 delivered, i.e. ₹120–300 per board.

Placement is shown in `docs/graphics/G05-pcb-placement.svg` (a concept drawing, not a fabrication file).
