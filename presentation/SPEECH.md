# NightOwls — Presentation Speech

**Total runtime:** ~13.5–14.5 minutes (target: 10–15 min).
Read each line as a separate sentence. Pause between sentences. Look at the audience, not the screen.

## Speaker breakdown (slide ownership)

| Presenter        | Slides             | Approx. time |
|------------------|--------------------|--------------|
| **Hikmatillo**   | 1 (open) · 4 · 6 · 7 · 11 · 14 (close) | ~6.0 min |
| **Mirjalol**     | 2 · 3 · 12 · 13                         | ~3.7 min |
| **Fozil**        | 9 · 10 (demo video)                     | ~2.8 min |
| **Sherzod**      | 5 · 8                                   | ~2.2 min |

If you want a different split, tell me and I'll rebalance.

---

## SLIDE 1 — TITLE — **Hikmatillo** (opening) — 30 s

> Good [morning / afternoon], everyone.
>
> We are team **NightOwls**, and today we will present our project: an **ESP32-based vehicle tracker**.
>
> The team is myself, **Tohirov Hikmatillo**, and my teammates **Bo'taboyev Sherzod**, **Mamadaliyev Fozil**, and **Choriyev Mirjalol**.
>
> Each of us will present the part of the project we worked on. I will hand over to Mirjalol, who will explain the problem we set out to solve.
>
> *(turn to Mirjalol)*

---

## SLIDE 2 — PROBLEM STATEMENT — **Mirjalol** — 50 s

> Thank you, Hikmat. So, what problem are we solving?
>
> Vehicle theft and unauthorized use are still common — especially for motorcycles and small cars.
>
> The existing GPS trackers on the market all share the same problems: they are subscription-locked, closed-source, and expensive to install or service.
>
> Drivers and small business owners want to monitor their own vehicles in real time — but without paying every month, and without being locked to one company.
>
> So we asked: can we build an open, low-cost tracker that anyone can build, modify, and self-host?
>
> Our goal is on the screen — an ESP32-based tracker with live cloud telemetry, under twenty-five dollars in parts, fully self-built.

---

## SLIDE 3 — OBJECTIVES — **Mirjalol** — 50 s

> We set six clear objectives for the project.
>
> First, **live GPS tracking** — position, speed, and heading at one update per second.
>
> Second, **motion awareness** — using an IMU sensor to detect whether the vehicle is moving or parked.
>
> Third, **geofence alerts** — the firmware detects when the vehicle leaves a defined zone and emits an event.
>
> Fourth, a **real-time web dashboard** — a live map and status panel viewable from any browser.
>
> Fifth, a **low-cost open BOM** — only off-the-shelf parts, nothing proprietary.
>
> And sixth, a **cellular fallback** for places without WiFi — this part we deferred to future work.
>
> The first five objectives are met today. I will hand over to Hikmat to explain the system architecture.

---

## SLIDE 4 — SYSTEM OVERVIEW — **Hikmatillo** — 70 s

> Thank you, Mirjalol. This is the full system in one diagram.
>
> In the center is the **ESP32** — the main microcontroller.
>
> On the left side are the inputs. The **NEO-6M GPS** module connects on UART2 at 9600 baud. The **MPU-6500 IMU** connects on I²C, address 0x68. And there are two **status LEDs** — green for GPS fix, red for breach.
>
> On the right side are the outputs. The ESP32 connects to a **2.4 GHz WiFi network** and publishes telemetry to **HiveMQ Cloud**, our MQTT broker, over TLS on port 8883.
>
> The **browser dashboard** subscribes to the same broker over WebSocket-over-TLS on port 8884.
>
> The faded box is the **SIM800L** — designed in for cellular fallback, deferred for the demo.
>
> At the bottom, the **power chain**: 12 V from the source, stepped down to 5 V by an LM2596 buck converter, then into the ESP32's VIN pin.
>
> Now Sherzod will walk through the hardware in detail.

---

## SLIDE 5 — HARDWARE DESIGN — **Sherzod** — 70 s

> Thank you, Hikmat. On this slide is our bill of materials and the ESP32 pin assignments.
>
> The **microcontroller** is an ESP32 DevKit V1 — dual-core, 240 megahertz, with WiFi and Bluetooth.
>
> For positioning we use the **u-blox NEO-6M** — fifty channels, up to 10 Hz update rate.
>
> The **MPU-6500** is our 6-axis IMU — accelerometer plus gyroscope.
>
> The **SIM800L** is the cellular module designed in for future work.
>
> For power we use an **LM2596 buck converter** to step 12 V down to 5 V.
>
> The right side shows the GPIO pin assignments — UART2 for GPS, I²C for the IMU, dedicated GPIOs for the LEDs and SIM module.
>
> One important detail at the bottom: we never connect 12 V directly to the ESP32, because its onboard regulator would dissipate too much heat. We always step down to 5 V first using the LM2596, with a 1-amp fuse on the positive lead for protection.
>
> *(turn to Hikmat)* Hikmat will now explain the firmware.

---

## SLIDE 6 — SOFTWARE / ALGORITHM — **Hikmatillo** — 70 s

> Thank you, Sherzod. Our firmware runs on **PlatformIO with the Arduino framework**.
>
> We use **TinyGPS++** to parse NMEA sentences from the GPS, a **custom I²C driver** for the IMU, and **PubSubClient** with **WiFiClientSecure** for MQTT over TLS.
>
> The right side shows the main loop — six steps every iteration.
>
> Step one: pump any new bytes from the GPS into the parser.
>
> Step two: sample the IMU at 50 Hz and update the moving / parked flag.
>
> Step three: every second, calculate the great-circle distance from the geofence center using the **Haversine formula**. If the vehicle leaves the radius, we emit a breach event.
>
> Step four: build a JSON telemetry message with the current state.
>
> Step five: publish that JSON to the MQTT topic.
>
> Step six: update the LEDs and keep the MQTT connection alive.
>
> Motion detection is simple but effective: we check if the magnitude of the acceleration vector deviates from one g by more than a threshold.
>
> Next, the communication layer.

---

## SLIDE 7 — COMMUNICATION / IoT — **Hikmatillo** — 70 s

> The communication is built on **MQTT** — a lightweight publish-subscribe protocol designed for IoT.
>
> The **ESP32 publishes** to two topics: `tracker/telemetry` once per second, and `tracker/event` whenever a breach occurs.
>
> The broker is **HiveMQ Cloud**, on their free tier. We chose a cloud broker over a local one because the campus network was blocking peer-to-peer connections — but every device can reach the cloud easily.
>
> Both legs use **TLS encryption**: the ESP32 connects on port 8883, and the browser connects on port 8884 with secure WebSockets.
>
> On the right is a sample of our JSON telemetry — uptime, fix status, latitude, longitude, speed, heading, motion flag, fence flag, and IMU readings.
>
> We chose MQTT over plain HTTP for three reasons: it keeps a persistent connection, it scales naturally with publish-subscribe, and the on-wire footprint is small enough for the ESP32.
>
> Now Sherzod will walk through the key features.

---

## SLIDE 8 — KEY FEATURES — **Sherzod** — 60 s

> Thank you, Hikmat. Here are six features that we believe make this build stand out.
>
> First, a **live OpenStreetMap view** — built with Leaflet, showing an animated marker and a 200-point trail polyline.
>
> Second, a **3-state GPS health pill** — LOCKED, SEARCHING, or OFF. We compute this in the dashboard from the rate of NMEA bytes coming in, not just the fix flag.
>
> Third, **encrypted cloud transport** — TLS on both legs, which means we can demo from any network.
>
> Fourth, **network portability** — because we use a cloud broker, there is no laptop IP to update every day.
>
> Fifth, the firmware is **modular** — clean separation between GPS, IMU, and MQTT, so any sensor can be replaced.
>
> And sixth, the total **bill of materials is under twenty-five dollars**, with no proprietary or subscription components.
>
> Now Fozil will share our results.

---

## SLIDE 9 — RESULTS & PERFORMANCE — **Fozil** — 60 s

> Thank you, Sherzod. We tested the system in real-world conditions, and these are the numbers.
>
> The **cold-start GPS fix** takes between thirty and sixty seconds with a clear view of the sky.
>
> Position **accuracy** is about three to five meters with at least six satellites locked.
>
> Telemetry is published at **one hertz**, and the **end-to-end latency** from the device through the cloud to the browser is around two hundred milliseconds.
>
> If WiFi or the broker drops, the firmware **reconnects in about three seconds** with backoff.
>
> The firmware uses **70 percent of flash and 14 percent of RAM**, leaving plenty of headroom for the future SIM800L code.
>
> The total estimated **bill of materials is under twenty-five dollars**.
>
> We field-tested the device near a window in Tashkent and ran continuously for thirty minutes. No telemetry frames were dropped, and breach detection was verified by walking outside the geofence.
>
> Now I will play the demo video.

---

## SLIDE 10 — DEMO VIDEO — **Fozil** — 90 to 120 s (including the video)

> *(start the video)*
>
> What you are seeing is the full sequence: the ESP32 boots, connects to WiFi, then connects to the HiveMQ Cloud broker over TLS. The dashboard is open in the browser, and the connection pill flips to "connected".
>
> The GPS then acquires its first fix, and the marker appears on the map. As we move, the trail polyline draws behind us. When we step outside the geofence circle, the dashboard fires a breach event in red, and the firmware logs the same event.
>
> *(when the video ends)*
>
> That is the live system, end to end. Now Hikmat will talk about the challenges we faced.

---

## SLIDE 11 — CHALLENGES FACED — **Hikmatillo** — 80 s

> Thank you, Fozil. We hit several real engineering challenges, and we want to be honest about them.
>
> First, the **SIM800L power problem**. The UPS module we bought had no exposed battery-tap pad, so we could not power the SIM800L cleanly. We pivoted to a WiFi-only demo and deferred cellular to future work.
>
> Second, **campus WiFi client isolation**. The campus network puts clients on different subnets and blocks device-to-laptop TCP. Our laptop could ping the ESP32, but the ESP32 could not connect back. We solved this by moving to HiveMQ Cloud, where both sides make outbound connections to the internet — the campus restriction no longer applies.
>
> Third, a **snap-installed Mosquitto** was secretly running on port 1883 and blocking our apt-installed Mosquitto. We had to remove the snap version with `snap remove --purge`.
>
> Fourth, the **laptop's IP address rotated daily** on the campus network, which broke our hardcoded MQTT host every morning. The cloud broker has a fixed hostname, so this issue disappeared.
>
> And fifth, the **MPU-6500 returned an unexpected WHO_AM_I value** — 0x70 instead of the documented 0x68. We confirmed it was a clone variant via I²C scan, kept the driver, and the data was correct.
>
> Each challenge taught us something. Now Mirjalol will talk about future improvements.

---

## SLIDE 12 — FUTURE IMPROVEMENTS — **Mirjalol** — 60 s

> Thank you, Hikmat. Here is where the project can go next.
>
> First, **SIM800L cellular fallback** — auto-switch from WiFi to GSM when out of range, with SMS breach alerts.
>
> Second, an **anti-theft buzzer** with remote arm and disarm from the dashboard.
>
> Third, **trip recording and replay** — store tracks server-side, let the user scrub through past journeys.
>
> Fourth, **OTA firmware updates** — push new firmware over WiFi, no USB cable needed.
>
> Fifth, a **mobile app** with push notifications, instead of an open browser tab.
>
> And sixth, **proper TLS certificate pinning** — replace the demo's `setInsecure` call with the HiveMQ root certificate pinned in firmware.
>
> All six are concrete, feasible follow-ons.

---

## SLIDE 13 — SKILLS GAINED — **Mirjalol** — 60 s

> This project taught all of us across six different areas.
>
> In **embedded systems**, we wrote real-time C++ on the ESP32 with PlatformIO, and worked at the I²C and UART level.
>
> In **networking and IoT**, we built MQTT publish-subscribe with TLS on both ends, and debugged a tricky asymmetric WiFi setup.
>
> In **frontend engineering**, we built a Leaflet-based map dashboard with live MQTT-over-WebSocket subscriptions.
>
> In **Linux and DevOps**, we configured Mosquitto, ufw, and systemd, and resolved package conflicts.
>
> In **hardware**, we learned power regulation with an LM2596 buck converter and proper grounding.
>
> And in **engineering discipline**, we iterated through three different broker designs — Blynk, Mosquitto, and finally HiveMQ Cloud — and learned when to defer a feature versus push through.
>
> Now I will hand it back to Hikmat for the conclusion.

---

## SLIDE 14 — CONCLUSION — **Hikmatillo** (team standing together) — 45 s

> Thank you, Mirjalol.
>
> To summarize: we built a working WiFi-based real-time vehicle tracker on the ESP32, with a live web dashboard showing the map, the trail, breach alerts, and GPS health. The whole telemetry pipeline runs end-to-end with TLS encryption through HiveMQ Cloud.
>
> The path forward is cellular fallback, an anti-theft alarm, OTA updates, a mobile app, and stronger security with proper certificate pinning.
>
> On behalf of team NightOwls — myself, Sherzod, Fozil, and Mirjalol — thank you for your attention. We are happy to take any questions.

---

## Rehearsal tips

- Practice your section out loud at least three times before the day.
- **Time yourself** — if you finish more than 10 seconds under or over, adjust pace.
- Don't read word-for-word — keep the speech as a guide, look at the audience.
- For numbers and acronyms (TLS, MQTT, I²C, GPIO), say them slowly and clearly.
- Pause briefly when the slide changes, so the audience catches up.
- During the demo video, narrate what's happening — never let it play silently.
- If asked a question you don't know, it's fine to say *"That's a great question — we didn't measure that, but we expect X based on Y."*

## Q&A — likely questions and short answers

- **Why MQTT and not HTTP?** Persistent connection, pub/sub fan-out, small footprint.
- **Why HiveMQ Cloud and not your own broker?** Campus network was blocking peer-to-peer; cloud is portable.
- **Is the data secure?** Yes — TLS on both legs. For production we'd add cert pinning.
- **What's the battery life?** With proper sleep modes, several days; we power it from the vehicle's 12 V.
- **How accurate is the GPS?** 3–5 m with sky view; degrades indoors.
- **Why deferred SIM800L?** Power was the blocker, not the firmware. Future work.
- **Could you scale to a fleet?** Yes — give each device a unique topic prefix; the broker handles the fan-out.
