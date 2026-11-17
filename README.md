# Smart fish-feed weighing and monitoring system

Turns an existing digital platform scale into an internet-connected one: when
feed is placed on it and the weight settles, the weight, date, time, machine ID
and a record ID are stored and sent to the owner's phone. The attendant does
nothing except wait for a beep.

![System architecture](docs/graphics/G02-system-architecture.svg)

## Start here

| Read | For |
|---|---|
| [`docs/blueprint.md`](docs/blueprint.md) | The full design: integration options, hardware, costs, algorithm, software, recommendation |
| [`docs/build-guide.md`](docs/build-guide.md) | Seven build phases with tools, costs and pass criteria |
| [`docs/graphics/`](docs/graphics/) | The ten diagrams ([all on one page](docs/graphics/index.html)) |
| [`hardware/netlist.md`](hardware/netlist.md), [`hardware/bom.csv`](hardware/bom.csv) | Pin table, netlist, PCB brief, bill of materials |
| [`firmware/`](firmware/) | ESP32 firmware (PlatformIO) |
| [`backend/`](backend/) | Google Apps Script backend, setup guide |

## Status

| Part | State |
|---|---|
| Stable-weight detector and serial parser | Tested on a PC: `g++ -std=c++17 -I firmware/src firmware/test/test_host.cpp -o /tmp/t && /tmp/t` |
| Backend logic | Tested against simulated Google services: `node backend/test_mock.js` |
| ESP32 firmware as a whole | Written, **not yet compiled or run on hardware** |
| Circuit | Standard module wiring, **not yet built**; the connection to the indicator is provisional |
| PCB and enclosure drawings | Concepts |

The connection to the weighing indicator cannot be finalised until its make,
model and connectors are known. Section 1 of the blueprint lists the photos and
facts needed.
