# 13-iot-architecture (IoT links: boards to the Nitro laptop, optional VPS)

DESIGN ONLY. No firmware edited, nothing compiled or uploaded, no broker or VPS set up, no accounts or keys, nothing
sent. `00-inbox-raw/` was only read (grep/Read; PDFs/DOCX converted to text in a scratch folder outside the project).
The older folder `/home/marven/Documents/final year project /` was NOT opened (it reportedly has an "MQTT API").

| File | Content |
|---|---|
| `mqtt-status.md` | Part 1: what exists vs not, with file:line evidence. MQTT: nothing anywhere. Data paths P1-P6 with status level (designed / mocked / coded / hardware-tested) |
| `iot-architecture.md` | Part 2 (main doc, ~4 pages): current path, options table (HTTP pull, local MQTT on Nitro or Pi, VPS broker, hybrid), recommended offline-first hybrid, topic tree, QoS/retain/LWT/keep-alive, timestamps, RAM, camera image path, security, offline behaviour, step plan with test points, what not to claim, open questions |
| `appendix.md` | Sources actually fetched (URLs), illustrative Mosquitto config + ACL + firewall, optional out-only VPS bridge, example messages, network-task pseudocode, size arithmetic, why not ESP-NOW |

Key recommendation: keep USB serial as ground truth; build the read-only HTTP Wi-Fi spec first; then (stretch) publish
the same `fyp-sensor-status/1` JSON to Mosquitto on the Nitro (LAN only, per-device users, ACL, no `cmd` topic writable,
boards subscribe to nothing); images stay off MQTT; a VPS, if any, is an out-only mirror bridged from the laptop.
