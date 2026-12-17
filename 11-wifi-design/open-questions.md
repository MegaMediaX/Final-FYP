# Open questions for Ameer (WP5 Wi-Fi reporting)

1. **Who views it, where?** Does the farmer have a Wi-Fi router at the chamber, or should the board's own access point be the normal mode (not only the fallback)?
2. **Task or loop?** Are you OK with a separate network task on core 0 (recommended), or do you prefer `handleClient()` in `loop()` with a measured worst-case loop time?
3. **Credentials:** NVS written by a small provisioning sketch, or a gitignored `wifi_secrets.h`? Who keeps the AP password?
4. **Order of work:** will you apply proposals 02 (pump after reset), 04 (cooler min-off at boot) and 09 (CO2 warm-up) before Wi-Fi? Wi-Fi makes brown-out resets more likely (spec F7).
5. **Supply:** what feeds the NodeMCU 3.3 V/5 V rail, and is there a bulk capacitor near it? Wi-Fi TX peaks share it with the relay coils.
6. **Read-only is enough?** Confirm no relay or mode control over Wi-Fi for the FYP. (If ever wanted: separate design, login, and proposal 01 first.)
7. **Board restarts on the page:** OK to keep a boot counter in NVS (one write per boot) and show `reset_reason`?
8. **New serial line:** OK to print one `NET,...` line on link change? It does not change ALL/CTRL.
9. **Time stamps:** is wall time needed on the page? The sensor board has no RTC and the design avoids NTP (offline). Age and uptime are shown instead.
10. **MQTT later?** Is a laptop or Pi broker planned? If not, HTTP only.
11. **Arduino core version** you build with (2.x or 3.x)? Wi-Fi and watchdog APIs differ between them.
12. **AP password:** who provisions the AP password (8+ characters)? Until it is set the AP stays off (spec 3.1). Is "serial only" acceptable on a first boot with no router?
13. **Hung network task:** accept that a hang may reset the board (watchdog-safe plan, F9) once proposals 02/04/09 are in?
