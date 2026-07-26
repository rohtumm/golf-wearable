# Golf Swing Wearable — Design Document

**Status:** Pre-hardware planning. Firmware toolchain (Arduino IDE) started; hardware not yet ordered/arrived.
**Target hardware:** Adafruit Feather nRF52840 Sense + Adafruit LiPo (400mAh), plug-in JST-PH.

---

## 1. Product Goal

A wrist-worn device that captures IMU data during a golf swing and surfaces **one actionable stat at a time**, not a data dashboard. First metrics: tempo ratio (backswing:downswing) and session-level consistency.

**V1 done-criteria:** device on wrist reliably logs a full swing → data gets to a phone/laptop → tempo ratio + consistency score computed across a session.

---



## 2. System Architecture

Four layers, each with a narrow job:

```
[Wearable]                [Bridge]                    [Analysis]                  [Presentation]
Feather Sense       →     nRF Connect for Mobile  →    Python (pandas/numpy)  →    One flagged stat
LSM6DS IMU                (temporary, pre-app)         swing detection +           + trend line across
BLE GATT/NUS stream                                    tempo/consistency math      sessions
                                                        (later ported into app)
```

- **Wearable:** onboard 6-axis IMU (accel + gyro) is the only sensor this project needs. The PDM mic, BMP280, and any magnetometer are not used — a 1–1.5s swing window doesn't benefit from absolute heading.
- **Bridge:** nRF Connect is a stand-in BLE central until a real app exists. It's a scanner/logger, not a product component.
- **Analysis:** all the actual product logic (swing detection, tempo math, consistency scoring) lives here first, in Python, validated against ground truth before it goes anywhere else.
- **Presentation:** deliberately narrow — one flagged tendency per session, not a raw metrics dump.

---



## 3. Tech Stack


| Layer              | Tools                                                                        | Notes                                                                                                             |
| ------------------ | ---------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| Firmware           | Arduino IDE (prototyping, already installed) → PlatformIO/VS Code (real dev) | Move to PlatformIO once past hello-world sketches                                                                 |
| Firmware           | Adafruit nRF52 board package                                                 | Adds Feather nRF52840 Sense support                                                                               |
| Firmware           | Adafruit LSM6DS library                                                      | I2C accel/gyro reads                                                                                              |
| Firmware           | Bluefruit BLE stack, Nordic UART Service (NUS) template                      | Start from NUS example, don't build GATT from scratch                                                             |
| Bridge             | nRF Connect for Mobile (iOS/Android)                                         | Free, generic BLE scanner/logger                                                                                  |
| Analysis           | Python, pandas, numpy, matplotlib, Jupyter                                   | Swing detection + metrics math built and validated here                                                           |
| Mobile app (later) | React Native + `react-native-ble-plx`, or native Swift/Kotlin                | Python logic gets *ported*, not copy-pasted — expect a rewrite                                                    |
| Enclosure          | Fusion 360                                                                   | Remix Adafruit's open-source BLE Vibration Bracelet (ships Fusion 360 source, already sized for a Feather + LiPo) |
| Enclosure          | PrusaSlicer or Cura                                                          | Only if printing yourself vs. a print service                                                                     |


**Hardware BOM:** Feather nRF52840 Sense, LiPo 350mAh or 400mAh (JST-PH), USB-C/Micro-USB cable (confirm which the Sense uses), PETG or TPU filament, velcro strap, hot glue/zip ties (V1 mount), M2.5/M3 screws if the enclosure calls for them.

---



## 4. Data & Metrics Design

**Computed internally** (feed the analysis, never shown raw):


| Metric                          | Sensor(s)            | How                                                                                        |
| ------------------------------- | -------------------- | ------------------------------------------------------------------------------------------ |
| Tempo ratio                     | Gyro                 | Angular velocity magnitude flags swing-start, top-of-backswing, impact; ratio of intervals |
| Tempo variance across session   | Gyro                 | Same events, per swing, variance across the set                                            |
| Peak angular velocity at impact | Gyro                 | Peak magnitude in the impact window                                                        |
| Backswing plane angle deviation | Accel + Gyro (fused) | Accel gives a gravity reference; gyro gives rotation; complementary filter fuses both      |
| Wrist hinge/release timing      | Gyro                 | Rotation rate on hinge axis; inflection point = release timing vs. impact                  |
| Impact jerk                     | Accel                | Derivative of accel signal around impact; spikes flag mishits                              |


**Surfaced to the user** (per session):

- "Tempo was inconsistent on X of Y swings" — variance, translated to a countable fact
- "Tempo ratio today: ~3.4:1 (target ~3:1)" — single averaged number, not a chart
- One flagged tendency (e.g. "releasing early on longer swings")
- Trend line after multiple sessions ("consistency improving vs. last week")

Peak angular velocity, plane deviation, and raw jerk stay internal — they *decide* which single tendency gets flagged, they aren't displayed themselves. That's the actual mechanism behind the one-fix-at-a-time framing.

**Open product question to settle before Phase 6 UI work, not during it:** offer an "advanced" drill-down into raw metrics, or keep them hidden entirely?

---



## 5. Development Roadmap

Reordered so you're not blocked on hardware arriving — front-load everything that only depends on software.

### Stage 1 — Pre-hardware software foundation *(now)*

- Finish firmware toolchain on top of Arduino IDE: PlatformIO, nRF52 board package, LSM6DS + BLE libraries
- Draft the BLE packet format (timestamp + accel xyz + gyro xyz) and a GATT/NUS service skeleton — won't run yet, but the interface contract between firmware and analysis can be agreed now
- **B**uild the Python analysis pipeline against synthetic swing data — hand-generate or simulate gyro/accel time series shaped like a real swing, and get swing-detection + tempo-ratio logic working structurally before any real data exists.
- Rough out the enclosure remix in Fusion 360 against the Adafruit reference design (can't finalize dimensions until the battery is in hand, but you can scope what needs to change)



### Stage 2 — Bench validation *(hardware arrives)*

- Flash a basic sketch printing raw accel/gyro to Serial; sanity-check peak values against a phone's own accelerometer app
- Battery bring-up: plug into the onboard JST port, confirm charge LED behavior, run briefly untethered, then one full charge-to-discharge cycle for a real runtime number



### Stage 3 — BLE streaming bring-up

- Implement the GATT/NUS service designed in Stage 1
- Verify via nRF Connect: clean, gap-free 60-second stream, consistent timestamp deltas



### Stage 4 — Real swing data collection

- V1 mount: velcro strap + hot glue/zip ties, no enclosure yet
- Log 20–30 real swings via nRF Connect → CSV, with simultaneous phone slow-mo video
- Hand-mark backswing-top and impact frames in each video — this becomes ground truth



### Stage 5 — Analysis validation against real data

- Re-run the Stage 1 pipeline against real logged swings instead of synthetic data
- Compare detected tempo ratio to video ground truth
- **Hard gate:** if the computed ratio doesn't track the video within a reasonable margin, stop here. Every later stage inherits this error — don't move to enclosure or app work until it's fixed.



### Stage 6 — Enclosure

- Swap in the actual battery's measured dimensions
- Modify the strap piece for velcro instead of the stock mechanism
- Print a prototype, wear-test at the range, iterate at least once on fit/comfort before finalizing



### Stage 7 — Phone app

- Build a BLE central + port the Stage 5-validated math into the app's language
- Preserve the one-fix-at-a-time output — a flagged tendency, not a raw dashboard
- End-to-end test: strap on, swing, sync, see output, nothing breaks across the full chain

---



## 6. Testing Gates


| Layer                | Validation                                                                 |
| -------------------- | -------------------------------------------------------------------------- |
| IMU sanity           | vs. phone accelerometer during a hand-shake test                           |
| Battery/charging     | full charge-discharge cycle, real runtime logged                           |
| BLE reliability      | no timestamp gaps across a long streaming session                          |
| Swing detection      | vs. hand-marked slow-mo video                                              |
| Tempo ratio accuracy | vs. hand-timed video, same swings                                          |
| Consistency metric   | a deliberately mixed-tempo session shows higher variance than a steady one |
| Enclosure fit        | real range session, note discomfort or shifting                            |


---



## 7. Open Risks

- **IMU g-range vs. impact peak:** unconfirmed whether the onboard IMU clips at real swing-impact accelerations — check datasheet against Stage 4 data.
- **Velcro-strap stability:** unconfirmed whether it shifts/adds noise at full swing speed — only answerable after Stage 4.
- **Enclosure fit:** the Vibration Bracelet reference is close in form factor but unverified against your exact battery dimensions until it's in hand.
- **Compute placement:** how much of the Python logic eventually moves on-device vs. stays in the phone app — deliberately deferred until the math itself is validated (Stage 5).

