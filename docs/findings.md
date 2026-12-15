# Findings

The lab notebook of this project: what was measured and decided in the car, newest first. It is kept as written
during the work, so earlier sections describe builds and settings that later ones replaced (the README describes the
current state).

- **Logs:** files named `logs/...` were the author's local logs. They are not published: raw MOST traces contain the
  car's GPS position. The tests use trimmed copies in `tests/data/` (engine speed only).
- **"The driver":** the owner of the test car (a 2019 F32 430i, B46, ZF 8HP, NBT Evo ID6 with a 6WA cluster and HUD).
- **Build numbers** (e.g. e5b2d4fc) are the first 8 hex digits of a build's SHA-256.

# A week of events.log, and boost over MOST (2026-11-24)

**Pulls** (`logs/2026-11-24-events.txt`): 71 pulls came within 500 rpm of the shift point (5,500, then 6,500 for a
while, then 6,250). 59 showed orange. The other 12 all ended below the shift point (5,131–6,095 rpm), 11 of them by an
upshift. At 6,250 the upshifts came at ~5,750–6,100, either the driver's or the gearbox's own; the log can't tell
which. They showed white stage 1 or 2, as designed.

**"No rpm broadcast for 5 s":** 252 such lines. 231 were false: "back" came at the next 1 s check or the one after.
The service loop reads `now` at the top of an iteration, then reads its settings files. A CD0 reading arriving in
between is stamped by the DSI thread after `now`, so `now - g_bc_us` wrapped to ~71 minutes. The flag only wrote the
log, so the bars were not affected. The other 21 were real: 6 came back after 14 s to 6 min, and 15 never came back
before the worker ended, most likely with the engine off.
- **The same race elsewhere:** the watchdog reads the clock before loading `g_alive_us`, which the main loop stores
  every ~2 ms. A hit would `_exit(3)`: the plugin starts a new worker at once, and the bars are gone for the ~6 s it
  takes to draw. The log has no unexplained restart, so it never fired. Also in the step-aside quiet time, and (dev
  modes) the OBD fallback and the 2 s warning.
- **Fix:** `us_since(t, now)` in `src/util.c` gives 0 when `t` is up to ~1 s after `now`, and "back" now comes at the
  next reading (by sequence number). Tested in `tests/test_pure.c`. Worker e6c50a98 is on the car: 3 minutes parked without a false gap, where the old
  one logged about one a minute.
- **After the ID6 apps update**, CD0 arrives addressed to 0x2018 instead of 0x2021. The worker filters on the sender
  (0x5000) only, so this has no effect.

**Boost over MOST** (read-only, parked, engine running): `libslrate.so` with `SL_DID=4205`, the DME (12) DID that
BoostDeck uses for boost. It is absolute charge pressure, raw ÷ 128 kPa; ambient is 4201, raw ÷ 256.
- **Speed:** 800 of 800 answered. Round trip median 77 ms (52–91), 13.1 reads/s, no timeouts.
- **Fresh on every read:** the value changed on 566 of 799 consecutive reads. Idle was 102.35 ± 0.01 kPa, so those
  changes are the last bits. OBD `01 0C` rpm, by contrast, refreshes only every ~200 ms.
- **Three free-rev blips:** the pressure dips to ~99 kPa as the throttle opens, jumps to 106–111 kPa within one read
  when it closes, then decays over ~3 s. Free revs make no real boost (~1.2 psi at most).
- **So:** a HUD boost number could be read ~13 times a second without the cable. The HUD is the limit: one SetText per
  update, an estimated ~4 updates a second next to the shift light's calls, against ~1.2 a second for HUD Gauges'
  8–9-call batches. It would have to take the ID6 apps' diagnostics lease to share the tunnel with them.

# After a weekend of driving: logs and the 5th-gear gap (2026-11-23)

**Reported by the driver:** once the bars didn't draw; later "something weird"; and no bars at all when throttling
through 5th around 100+ mph.

**What `events.log` showed** (17 iDrive starts since the update, `logs/2026-11-23-events.txt`):
- **Every start:** the worker started normally at ~24 s. No crash, no "MOST link gone", and no step-aside except the
  route tests.
- **Start 4:** the worker ran 22 minutes, made 26 stage changes, then was stopped and restarted at once (the menu
  untick/tick). The files `on` and `sport-only` carry the time of that re-tick. Why the bars didn't show before it can't
  be told: the event log didn't record drive-mode changes or the stages.
- **The "something weird":** nothing beyond a normal start.

**5th gear:** the timed white stages come 0.7 / 0.35 s before the shift point. At ~150 rpm/s, the climb near 100 mph in
5th, that is only ~100 rpm. Simulated through `src/logic.c` (shift point 5,500):

| Climb rate | Stage 1 | Stage 2 | Orange |
| --- | --- | --- | --- |
| 100 rpm/s | 5,419 | 5,460 | 5,490 |
| 150 rpm/s | 5,375 | 5,436 | 5,481 |
| 200 rpm/s | 5,341 | 5,401 | 5,479 |
| 600 rpm/s | 5,121 | 5,240 | 5,420 |

A 5th-gear pull ending short of ~5,400 showed nothing.

**Fixes (worker 3c2f3da7, not on the car yet):**
- **Minimum lead:** the white stages come at least 300 / 150 rpm before the shift point (`lead_min`). On a slow climb
  stage 1 is at ~5,180, 1.5–3 s ahead of orange. At 600 rpm/s and faster nothing changes. Tests: 150 rpm/s gives
  stage 1 2.07 s and stage 2 1.07 s before orange.
- **`events.log` with the head unit's clock (UTC):** drive-mode changes (shown / hidden); one line per pull that reaches
  within 500 rpm of the shift point (top rpm, stage shown, logic stage, hidden by Only in SPORT, ended by an upshift or
  not); "no rpm broadcast for 5 s" and back. Past ~30 KB it is renamed `events.old.log`.
- **Idle redraw:** at stage 0, below 3,000 rpm and not climbing, the pictures are drawn again unseen every 2 minutes,
  in case something wiped them (the Friday case was fixed by a re-tick, which also redraws).

# Living with the app: first drives (2026-11-19, evening)

**Route tests, parked (2026-11-19 evening):**
- **The BMW navigation's HUD drawing is invisible to our MOST client.** With guidance on, the driver saw arrows and the map on the HUD, but the worker saw no call (with the plugin's `guidanceStatus` 1 at 138 s, 0 at 155 s). So "another client draws" never fires for it.
  - Before the fix, in SPORT the bars would have fought its picture. After the route the navigation clears the HUD, wiping our prepared pictures while the worker thought they were there. That alone can explain "no bars until ticked again".
  - **Fix (worker ed1b4c84):** step aside while `navigation.guidanceStatus` > 0 (if a stage shows, only the panel goes off), and draw again from scratch 5 s after it is 0. Re-test: aside at 356 s (status 1), status 0 at 368 s, "drawing again" 372 s, drawn 379 s.
- **CarPlay route:** stepped aside at 270 s (route file), route ended 285 s, drawn again 292 s. No HUD call while aside.

The driver's report after a session of shifts:
- **High shift points are unusable.** At 7,000 the car held revs and cut power before stage 3. At 6,750 orange came ~200 ms before that, the shift barely made it and hesitated. 6,500 felt right. The limiter / rev-hold sits below the nominal 7,000 redline. So the menu goes up to 6,500.
- **Once, at 5,500, floored in 3rd from ~4,000: nothing, then straight to orange.** Most likely a kickdown to 2nd. The revs jump ~4,000 → ~6,000 (3rd/2nd = 1.49) in a few hundred ms. The white stages come and go within one or two readings at that rate, so orange right away is the right answer. Not changed.
- **Once, after a start and some waiting, no bars at 5,500;** the menu showed "Shift light" ticked, and ticking it again helped.
  - The likeliest cause: the worker had stepped aside earlier (another client drew on the HUD), and that waited for the next iDrive start or tick. When the car only sleeps, iDrive does not restart, so the next drive started with the light still aside. The logs were in RAM, so it can't be confirmed.
  - **Fix (worker f05dde6f):** it no longer waits for a restart. It comes back once `navigation.guidanceStatus` (iDrive car data) is 0 and the HUD has been quiet 5 s; with no status, after 60 s quiet; at the latest after 300 s quiet.
  - **Event log (plugin a1a21558):** rare events now also go to `events.log` on flash, so the next hiccup can be read after a reboot. The plugin also subscribes `navigation.guidanceStatus` (`{"guidanceStatus":%hu}`) and `vehicle.statePWF` (`{"statePWF":%d}`), found in `libhmiremoting.so`.

# Step 6 results: the Shift Light app in My Vehicle (2026-11-19)

**Installed:** `/var/opt/hmi/data/ID5/Plugins/ShiftLight`, connector ID 230. Final: plugin 96b23738, `ShiftLight.xml` 182a248f, manifest 338b46e3, worker 3baeb3d2. Four iDrive starts, every one counted good by the boot guard.

**Plugin in iDrive (HmiMain3D):**
- st1ng's skeleton (vtable copy, 41 slots, onInit at slot 22) works on this firmware.
- The car's frameworks have all the symbols: `PluginApp::post` 0x14, `cdsAddPropertyChangedEventHandler` 0x4c, `bmw::Runnable` vtable 0x14, `PluginApp` vtable 0xac.
- The menu: a My Vehicle entry (VehicleInformation) with plain lists, checkboxes and radio buttons, inline texts. It shows and saves as designed.

**Starting a process from iDrive:**
- `spawnl(P_NOWAITO, "/bin/ksh", ...)` returned −1 every time.
- QNX `spawn()` works, the way ID6's plugins call it: an fd map of 3 (only stdin/stdout/stderr), a `struct inheritance` of 88 bytes, flags 6 (SETSIGMASK | SETSIGDEF; sigmask at 8, sigdefault at 16), and `waitpid(pid, 0, 64)`, WNOHANG = 64. All of these were read from ID6's compiled `libShiftDeck.so`.
- The worker started 24 s after boot, drew at 30–31 s, and the blips were fine.

**Car data (CDS, read from a plugin):**

| Property | Values |
| --- | --- |
| `driving.mode` | ECO PRO 7, COMFORT 3 (also at start-up), SPORT 4, SPORT+ 5 |
| `driving.mode35up` | never reports |
| `driving.gear` | P 3, R 2, N 1, D 5; **S and M1 also 5** |
| `driving.shiftIndicator` | 0 in P, D, S and M1 |

- The other CDS properties `libhmiremoting.so` offers are listed in it. There is no gearbox-mode property.
- **No manual mode on MOST either:** a 90 s trace while switching D/S/M1 (`logs/2026-11-19-trace-gearbox.txt`) showed no message following the switches. The selector likely reaches iDrive over CAN only. So the "Only in manual mode" row was taken out.
- **"Only in SPORT and SPORT+"** (car-map `mode 4 5`): COMFORT → "hidden: not a sport mode", SPORT → "showing", within the 1 s poll.

**ImageGetSize (C04) is not drawing:** st1ng's CarPlay client asks it at every start without a route. The worker no longer counts C04 as another client drawing; otherwise it would step aside for a whole drive.

# Third drive run: orange off at the first falling reading (2026-11-19)

**Run:** `libshiftlight.so` e5b2d4fc, `SL_SHIFT=5500 SL_VERBOSE=1`, 5 min, log `logs/2026-11-19-drive3.txt`. Only 1st and 2nd gear (police about).
- 12 stage changes, 124 cluster answers, 0 errors. It stopped by itself and cleared the HUD.
- Day/night switched twice (night at 31.8 s, day at 39.9 s) and the orange was redrawn each time.
- **Upshifts:** all 3 went 3 → 0, logged "shift". Each was cut at the first falling reading: ~100 ms after the last reading before the fall (204 ms after the peak at 259.5 s, where the first step fell only 2,300 rpm/s). On the second drive it took 300–410 ms. The first falling step was 3,570–7,300 rpm/s (closest to the 3,000 line at 167.3 s: one reading later at worst).
- No stage in between, no flashes. The steepest non-shift fall was 2,220 rpm/s.
- **Driver:** "From what I saw ... it'll do."

# Second drive run: timed stages, upshift falls (2026-11-19)

**Run:** `libshiftlight.so` 61a33a69, `SL_SHIFT=5500 SL_VERBOSE=1`, 20 min by day, log `logs/2026-11-19-drive2.txt` (every reading). Summary: `python3 -I tools/drive_stats.py <log>`.
- 72 stage changes, 362 cluster answers, 0 errors, 9.8 broadcast samples/s. It stopped by itself and cleared the HUD.

**Upshifts:** all 16 went straight from 3 to 0, each marked "landed". None stepped through a stage; on the first drive 14 of 17 did.
- The revs fell 970–1,560 rpm in 200–310 ms, at a steepest 5,560–8,860 rpm/s per step.
- The steepest fall that was not a shift (a lift-off) was 2,720 rpm/s, so the 3,000 rpm/s line sits between the two. A lift-off past it would also go straight to off, which is harmless.
- Orange went off 300–410 ms after the revs started falling: the reading after the fall ended, plus the HUD's ~250 ms to show it. It could go off at the first falling reading instead, ~0.2–0.3 s sooner, if it feels late.

**Stage spacing:**
- Slow and medium pulls (280–1,300 rpm/s): ~0.2–0.5 s between stages, against 0.8–1.8 s on the first drive. In the slowest pulls stage 1 came at 5,080–5,260 rpm instead of 4,500.
- Stage 2 → 3 ran ~400–500 ms, a bit over 350: the climb slows near 5,500 (the turbo runs out).
- Fast pulls (≥ 1,750 rpm/s): 0.1–0.4 s, as before.
- The spacing is uneven when the rate jumps (e.g. 96 ms then 409 ms at 388 s).

**Faster off at upshifts (driver: "slightly faster ... in line with the request to shift", build e5b2d4fc):**
- **The change:** with timed stages, a shift always lands at "off", so the light now goes off at the first falling reading.
- **Tested on this drive's real readings:**
  - The logic as it drove reproduces the run exactly: 16 upshifts, 72 changes.
  - With the cut, orange goes off 215 ms sooner on average (100–304 ms) at all 16, and nothing else changes.
  - Simulated: off 81 ms after the fall starts on average (164 at most), against 258.
- **Not done:** reacting to the paddle pull itself. That would need a shift or gear signal on MOST. None is known, and finding one would mean a trace while driving, which is the significant cost the owner chose to skip.

**Flashes:** 1 stage 1 flash (5 on the first drive), at 386 s. It came from a ~0.4 s kickdown flare, 2,930 → 4,135 rpm, held 308 ms; the ≥ 300 ms rate can't tell those from a pull. There was also one 1 → 2 → 1 wobble on a kickdown at 309 s before the pull went on to 3.

# First drive run: stages 4,500 / 5,000 / 5,500 (2026-11-19)

**Run:** `libshiftlight.so` 15e66127, 20 min at night, log `logs/2026-11-19-drive.txt`, summary with `python3 -I tools/drive_stats.py <log>`.
- 119 stage changes, 500 cluster answers, 0 errors, 9.8 broadcast samples/s. A stage change was confirmed in a median 256 ms (32–285 ms).
- Driver: "overall pretty good". Two complaints: the stages lag after upshifts in 1st and 2nd gear, and the white stages take too long in 3rd and 4th.

**Upshifts step down through a stage in between.**
- At an upshift the revs fell at 4,760–9,400 rpm/s. Lifting off fell at most 2,515 rpm/s.
- 14 of 17 upshifts went 3 → 2 → 1/0 or 3 → 1 → 0. One sample during the fall (~4,800–5,150 rpm) still met stage 2 (≥ 5,000 − 250 hysteresis), and SL_MINON held that stage ≥ 300 ms.
- The revs landed at ~4,050–4,750, rising again at once.
- The driver wants the samples during the shift ignored, going straight from 3 to the stage where the revs landed.

**The time between stages depends on the gear (fixed 500 rpm spacing).**
- Fast pulls, 2,400–4,300 rpm/s at stage 1 (1st/2nd): stage 1 to 3 took 200–500 ms, 100–400 ms per stage.
- Slow pulls, 280–900 rpm/s (3rd/4th, or part throttle): stage 1 to 3 took 1.7–2.7 s, 0.8–1.8 s per stage.

**Stage 1 flashes.** 5 times stage 1 came on at ~3,850–4,100 rpm for 300–500 ms and the revs went no higher. In each case one 100 ms step of 2,800–5,000 rpm/s pushed the prediction just over 4,500. These were likely kickdown blips or quick stabs of throttle.

**Parked check of 61a33a69 (log `logs/2026-11-19-parked-timed.txt`):** 47 stage changes, 0 errors.
- Free-rev blips rose at ~3,000–4,600 rpm/s, so the stages came at their limits (2,000 / 2,500 / 3,000), as designed.
- They fell at only 800–1,000 rpm/s, far below the 3,000 rpm/s of an upshift. So they stepped down like a lift-off (3 → 2 → 1 → 0, ~0.5 s each), as designed. The upshift skip needs a real upshift on the road.

**Fix built (`libshiftlight.so` 61a33a69, on the head unit since the parked check).** `SL_SHIFT` is the only rpm setting, at the driver's choice ("rather it look nicer").
- **Timed white stages:** 0.7 s and 0.35 s before the shift point at the current climb rate, never more than 1,000 and 500 rpm before it. Tests: 350 ms per stage at 300–1,300 rpm/s, and 1st/2nd as on the drive (115–250 ms).
- **Upshifts:** a fall of ≥ 3,000 rpm/s keeps the stage, then goes straight to where the revs land. With the timed stages that is orange straight to off. Tests: 0 of 600 modelled upshifts went through a stage in between (169 with the drive's logic). The final stage came at most ~180 ms after the revs landed.
- **Flashes:** the rate over ≥ 300 ms stops them only when the blip is shorter than ~300 ms (modelled: 5 → 0 for 200 ms blips, 5 → 5 for 400 ms). A drive with `SL_VERBOSE=1` will show which kind they were.

# Step 5 results: three stages in the car, and how the HUD stacks shapes (2026-11-19)

**Stages run (`libshiftlight.so` d618fd01, SL_SHIFT=3000, night, log `logs/2026-11-19-stages.txt`):**
- 65 stage changes and 316 cluster answers, 0 errors. Calls per change were as designed.
- Driver: "in person it felt great". On video against the cluster's needle, stage 1 came at ~1,350, stage 2 at ~1,600–1,950 and stage 3 at ~2,100 on fast blips. Going down, the needle read ~2,900 when our broadcast said ~2,700.
- So the needle lags the real revs by ~200 ms, which is ~800–1,000 rpm at free-rev rates (4,000–5,700 rpm/s). In real rpm the stages came 100–550 rpm early on blips, by the 150 ms prediction lead. At ~1,300 rpm/s in gear that is ~200 rpm.
- Two quirks:
  - Stage 2 drew its left bar, then its right: two calls, rendered one after the other.
  - Going 2 → 1 blinked: picture 5 was redrawn.

**HUD tests through st1ng's test channel** (`tools/bars.sh`, picture 6):

| Test | Result |
| --- | --- |
| `mask 7`: black (7) over a white bar | **black covers white**: two ends with a gap |
| `unmask`: ImageRemoveItem 0x21F | 3, 4 and 5-byte payloads: Error 05 (invalid length); 6 bytes: no answer, no effect. **Not usable yet.** |
| AddPolygon with an item number already used | does not replace: the new shape is added |
| `order`: black item 5 sent first, white item 2 after | **one whole white bar: stacking is by send order**, not by item number |
| `twobars`: both stage 2 bars as one 8-point shape joined along the top edge | **two bars**: non-convex shapes fill. A really faint grey hairline shows where the join runs; the driver likes it. |

Design from this (the driver's idea): each stage's two bars are one shape (one call, both sides at once). Coming down, a black mask is added on top (one call, no blink). Picture 5 is reset while hidden.

**Stages v2 in the car** (`libshiftlight.so` 46fbc3c7, SL_SHIFT=3000, night, log `logs/2026-11-19-stages-v2.txt`):
- 49 stage changes and 258 cluster answers, 0 errors. The 8-point shapes and black masks were all accepted.
- Driver: stage 2's bars now appear **both at once**, and stage 2 → 1 is a **clean shrink, no blink**.
- Calls per change:

  | Calls | Changes | Which |
  | --- | --- | --- |
  | 1 | 21 | |
  | 2 | 19 | a colour call plus one shape |
  | 3 | 1 | |
  | 5 | 8 | going to 0: panel off, then picture 5 reset while hidden |

# Step 4 results: the proof of concept in the car (2026-11-19)

Tool: `shiftlight/` → `/var/opt/shiftlight-dev/libshiftlight.so`. Parked, engine running, no route, CarPlay connected. Logs: `logs/2026-11-19-*.txt`.

**It works without the cable, on our own MOST client.**
- The cluster accepted every call: 265 answered calls across 4 runs (33 + 43 + 41 + 148), 0 errors.
- The bar showed and hid as the driver revved and feathered around 3,000. The driver said it felt "pretty dang responsive", and the bar went away about as the revs left 3,000.
- The HUD was cleared after every run.

**HUD call timing:**
- The cluster confirms each call (ResultAck) 240–275 ms after it is sent, median ~258 ms. That is the same for all three show/hide methods: `frame` (panel 1), `buffer` (picture 6) and `switch` (5↔6).
- By eye the bar is quicker than that, so the confirmation comes after the drawing.
- The driver saw no difference between `frame` and `buffer`, while `switch` maybe felt a little off. `frame` stays the default.
- Waiting for each confirmation makes the set-up take ~3.3 s for 13 calls. The show/hide calls themselves don't wait.

**rpm from a broadcast: no DME requests at all**

- **Source:** device 0x5000 (FBlock 05.00, the vehicle) sends **CD0 Status** every ~101 ms (95–120 ms). The data is a big-endian u16 of rpm × 4, the same scale as OBD.
- **Fresher than OBD:** 515 of 591 messages carry a new value, against 279 of 820 OBD readings. It runs **~100 ms ahead** of the OBD reading (r = 0.993).
- **Subscription:** our client only sees it with `SetNotification` 0x80000001…7 and 0xC0000003 (st1ng's kSubs, `SL_ALL=1`). Without them the server delivers only what is addressed to us.
- **Recipient:** it is addressed to HMI device 0x2021. We read a copy and send nothing.
- **Test run:** 588 samples in 62 s, OBD fallback never needed.

**Day/night: confirmed against the headlight switch**

| Signal | Day | Night | Notes |
| --- | --- | --- | --- |
| 0x5000 `05.00 C31` Status | 01 | 02 | Sent on a change. A property Get (op 1, no data) answered in 12 ms. |
| HMI → CarPlay `24.70 CD7` | 00 | 01 | Matches st1ng's "non-zero = night". |

- Auto lights at night count as night, and auto → on caused no change.
- The tool draws orange 4 at night and 8 by day, and redraws on a change (4 calls, ~80 ms).
- **Known effect:** switching the lights while the bar is up shows it white for ~0.5 s (index 4 is white by day, 8 is pale at night) until the redraw lands.

**Other traffic** (`SL_ALL=1`, 60 s parked): 6,795 messages, none lost.
- No 82.00 drawing calls from anyone at idle, so watching for the BMW navigation causes no false step-asides.
- Our own HUD calls come back with source 0x2000 and are recognised by function, length and payload hash, as st1ng does it.

**MOST registry (109 entries):** the parts that matter here.
- **Our targets:** 82.00 HUD at 0x0101; 06.F0 tunnel at 0x1002; 05.00 vehicle at 0x5000.
- **CarPlay / HMI:** 24.70 at 0x202d.
- **Full list:** `logs/2026-11-19-trace.txt`.

**Scripts:** `tools/analyze_trace.py` (fields vs rpm, rarely changing fields) and `tools/cd0_lag.py`.

# Step 3c results: where bars can go, and the chosen look (2026-11-18)

Method: `tools/bars.sh` through the same test channel, picture buffer 6; the driver read the HUD. Every call was accepted (`op d`).

**Drawing area:** the navigation picture (buffers 5/6, 126 × 77) sits above and to the right of the speed reading. Visible part:

| Test | Seen |
| --- | --- |
| Outline at the buffer edges (x 0–2 / 123–125, y 0–2 / 74–76) | only the top edge |
| Outline inset 12 (x 12–113, y 12–64) | top, bottom, left fully; right edge faint, lower part only |
| Top row ruler (y 0–3) | bar x 14–73 whole; segments 76–83, 86–93 seen; 96–103 barely, cut off |
| White bar at y −8…−3 (above the buffer) | accepted by the cluster, not shown: drawing is clipped to the buffer |

- Visible: x ≈ 12…96 at the top, reaching ≈ 111 lower down (the right side is slanted); y from 0 down to between 64 and 73.
- The left end fades softly (edge of the visible window and/or the HUD eyebox).
- **y = 0 is the highest a bar can go.** The HUD space above (where the media list shows) belongs to the cluster, not to 82/00.

**Chosen look (the driver, after four previews):** bars along the top, x 21–95, all stages 6 px tall (y 0–5). The driver kept 21–95 over the widest possible span (~14–96, which has more fade at the left).

| Stage | Look | Colour index |
| --- | --- | --- |
| 1 | a bar at each end, 20% of the span each | 6 white |
| 2 | a bar at each end, 35% each (gap ~30% in the middle) | 6 white |
| 3 (shift) | one bar across | orange: 8 by day, 4 by night |

- Rejected: grey (3) for stage 1 (invisible at night), 2 px bars (too faint by day), white as the shift colour (orange reads as more urgent), orange 8 at night (weak; 4 is solid).
- Needs day/night detection to pick 8 or 4. st1ng's hud.h watches MOST messages for night mode (FB 24/70 fkt CD7, FB 05 fkt C31; "not seen in a car yet").
- In the previews each stage was redrawn (RemoveAll, colour, line width, 1–2 polygons, text: 5–6 calls). For speed, the final tool should draw the stages ahead of time and switch them with single visibility calls (buffers 5/6, and 7/8 on the same coordinates).

# Step 3b results: HUD fill colours, seen in the car (2026-11-18)

Method: st1ng's colours probe through the CarPlay plugin's test channel (`tools/colours.sh`): a filled square (40,20)-(80,63) in picture buffer 6 and the index as digits in the distance text. The cluster answered `op d` (accepted) to every call, all indexes 0–31. the driver read the HUD from the driver's seat, engine running, parked, no route.

| Index | Night (headlights on) | Day (headlights off) |
| --- | --- | --- |
| 0, 1 | nothing | nothing |
| 2 | fairly solid orange | slightly translucent white |
| 3 | very faint orange | faint grey |
| 4 | solid orange | fairly solid white |
| 5 | medium orange (between 2 and 4) | orange, ~50% |
| 6 | **white** | **most solid white** |
| 7 | nothing | nothing |
| 8 | orange, between 2 and 3 | **orange, ~70% (most solid orange)** |
| 9, 10 | nothing | nothing |
| 11 | orange, a bit more solid than 8 | orange, about like 5 |
| 12–15 | nothing | nothing |
| 16–31 | nothing | nothing (16–19 re-run and seen) |

- At night the HUD maps its palette onto shades of orange (the speed reads orange too). Index 6 stays white: the only non-orange colour at night.
- "Nothing" may be black or a very dark colour: black emits no light on a HUD. NBT-AAD's F20 sweep had 7 = black.
- **No red found** in 0–31, day or night: all 32 indexes seen in both modes. Orange in both modes: 5, 8, 11. White in both modes: 6.
- Shift light colour plan from this: orange bars = 8 (or 5/11), final "shift" stage = 6 (white in day and night) and/or blinking. Red would need another route (e.g. ImageAddBitmap, not tried).
- Picture buffer 5/6: 126 × 77 (ImageGetSize). Where it sits on the HUD and how much of it is visible beyond the arrow box (36,16)-(89,69) is not known yet: needed for bars "along the top".

# Step 3 results: rpm over MOST, measured in the car (2026-11-18)

Tool: `shiftlight/src/slrate.c` → `/var/opt/shiftlight-dev/libslrate.so`. Parked, engine idling, ENET in (only for SSH), no route, no ID6 workers running, CarPlay connected (mm-ipod up).

| Run | Requests | Replies | Round trip (min / median / p90 / max / mean) | Rate |
| --- | --- | --- | --- | --- |
| OBD `01 0C`, idle | 300 | 300 | 61 / 69 / 78 / 88 / 70.2 ms | 13.9 replies/s |
| OBD `01 0C`, throttle blips to 3,156 | 170 | 170 | 60 / 69 / 79 / 90 / 71.0 ms | 13.7 replies/s |
| UDS `22 F40C` | 5 | 0 | negative `7F 22 31` (out of range), also ~70 ms | stopped |

- The cable-free path works: open the MOST client in 7 ms, then the tunnel 06/F0 at device 0x1002 in 7 ms.
- Round trip is ~70 ms whatever the reply, so it's tunnel transport, not DME work.
- **The DME refreshes its OBD rpm only every ~200 ms.** During blips the value changed every 2–3 readings (140–210 ms apart, mean 227 ms incl. steady stretches); 88 of 142 intervals above 1,000 rpm repeated the last value. So: ~5 fresh values/s, not 14.
- Free-rev blip in Park rose ~4,300 rpm/s (852 → 3,077 in 420 ms). Under load in 2nd it will be far slower (~1,300 rpm/s estimate).
- Registry: HUDTerminal 82/00 is at device 0x0101 (the cluster), as CLAUDE.md says.
- Log of the blip run: `logs/2026-11-18-slrate-rev-blips.txt`.

## What it means for the shift light

Age of the rpm we act on: DME hold 0–200 ms + reply leg ~35 ms + wait for our next reading 0–70 ms, i.e. **~170 ms on average, ~300 ms worst**, plus the HUD call.
At 1,300 rpm/s that is ~220 rpm late on average, ~400 worst.

- Trigger on a prediction: `rpm_last + slope × (age + HUD delay) ≥ shift point`, with the slope taken across fresh values (not readings, since 2 of 3 repeat).
- Keep polling back to back (~14/s) to catch each new DME value within ~70 ms of its refresh.
- Worth looking for a faster source before building on this one: a BMW DME DID for engine speed (unknown; none in the three repos) or vehicle data the head unit already gets over K-CAN/MOST. `22 F40C` is not it.

# Step 2 findings (source read, no car)

Repos cloned here:
- `ID6_apps_prerelease` @ d0df14a — `source/` is **MIT**.
- `nbtevo-carplay-advanced` @ 9a80636 (v1.3.0) — **PolyForm Noncommercial 1.0.0**.

## How the ID6 apps read rpm without the cable

Files: `ID6_apps_prerelease/source/native/src/most/*`, `src/diag_link.c`, `src/collector.c` (ShiftDeck part, `SHIFT_DECK_ONLY`).

1. **Fallback:** a loop worker tries HSFZ to 169.254.66.49:6801; after 5 failed connects it opens MOST (`diag_link.c`). With `--transport most` it goes straight to MOST.
2. **Library:** `dlopen("libsys_dsi_base.cpp-ne.so.4")`, then `/opt/sys/lib/...`. C API: `DSIInit`, `DSIClientInit(app,"DSYSMOSTServer","MOSTSubSystem",4,5)`, `DSIClientRun` on its own thread.
3. **Open:** wait for `responseMOSTClient` → register key `0x06F0` (FBlock 0x06, inst 0xF0) → wait for informationConnect. Each phase 2 s max.
4. **Request:** UDS wrapped in RoutineControl `31 01 0F0B`:
   `[63][F0] 31 01 0F 0B 12 <len:2> 01 0C` sent as FktID `0x050`, op 0 to the 06/F0 owner.
   Reply: `71 01 0F 0B 12 <len:2> 41 0C AA BB` → **rpm = (AA·256 + BB) / 4**.
5. **One request in flight**, synchronous (condition variable). `7F 01 78` (pending) extends the wait up to 5 s.
6. **Lease:** all ID6 workers share a loopback UDP lock on 127.0.0.1:42861. On MOST a loop worker takes it per request (waits ≤300 ms). ShiftDeck/BoostDeck running at the same time will compete with us.

ShiftDeck loop (`collector.c` ~line 300): reads `01 0C` (rpm) then `01 0D` (speed) each cycle, cycle padded to **70 ms** (or 20 ms in the `NATIVE_FAST` build). Speed costs a second round trip — we don't need it.

## How fast could it go

Not measured anywhere in either repo. MOST.md only says "ShiftDeck and the gauges refresh more slowly on MOST" and "MOST latency may differ from ENET".

What sets the rate: one tunnel round trip per sample (head unit → MOST → gateway → PT-CAN → DME → back), nothing else, if we poll back-to-back with only `01 0C`.

My estimate, to be replaced by the measurement: **~40–100 ms per read → ~10–25 samples/s.**

Lag budget at 1,300 rpm/s:

| Part | Estimate |
| --- | --- |
| rpm sample age (½ period + round trip) | 50–150 ms |
| HUD show/hide (1 call, cluster ~10 calls/s) | ~100 ms |
| **Total** | **~150–250 ms ≈ 200–330 rpm late** |

So fire the bar at `threshold − rpm_rate × measured_lag`, with rpm_rate from the last 2–3 samples.

## How st1ng draws on the HUD (`src/hud.h`)

- Different DSI library: C++ `libsys_dsi_colibry.gpp.so.8` (`CDSIClient`), not ID6's `libsys_dsi_base`. Both talk to the same `DSYSMOSTServer`.
- Finds the 0x82/00 owner in the registry, sends request `0x02` with `[client][0][1][0][dst][self][82][00][fkt][op=6][seq][len][data]` — the same message layout as ID6's `dsi_send_fn`.
- Paces 20 ms between calls. Steps aside while another client (BMW nav) sent to 0x82 recently (`g_navMs`).
- AddPolygon 0x21D: `[h:2][idx:2][03][n][x:2 y:2]…`, big-endian.
- **Gotcha:** on this HUD-only install the MOST client lives in **mm-ipod, which runs only during a CarPlay session**. So st1ng's test channel (`hud_probe.sh colours`) needs the iPhone connected on CarPlay (no route). Our tool can't rely on mm-ipod for daily use.
- **Run trick:** st1ng runs standalone code as `LD_PRELOAD=lib.so /bin/cat` (constructor starts a thread). That avoids needing QNX crt files to build an executable.

## HUD Gauges (ID6 `packages/hud-gauges.zip`)

- Binary only, no source in the ID6 repo. `hud-shape-qnx` is not stripped; built with QNX GCC 4.4.2.
- Reads rpm over **HSFZ only** (hard-coded 340i gateway 169.254.21.3, `--check-parked`, `--draw-live`). No MOST rpm path, so it can't help with cable-free rpm.
- Its HUD code is `nbt::hudterm` / `nbt::most` from **NBT-AAD** (Required Notice in the zip), PolyForm Noncommercial. That source is public and cloned here as `NBT-AAD` @ f288ab9, in `milestone-7/src/cluster/`.
- Fill colours are picked at run time, so the indexes can't be read from the binary. Its white/orange modes show that orange exists on an F3X HUD.

### Useful from NBT-AAD (`hudterm.hpp`, `hud_terminal.hpp`, `hud6wa_profile.hpp`)

- **Colour is a role index; the cluster's colour scheme picks the RGB.** On their F20 6WA: 4 = white at night (the nav picture colour; orange on a related firmware), 7 = black, 3 = light grey. Red is still unknown: probe.
- 6WA canvas: about (0,0)–(199,129), clipped; glyph box (70,20)–(170,120). st1ng's ImageGetSize said 126 × 77 on this car. Check on the car with ImageGetSize.
- Extra handles: 7/8 are a double-buffered route overlay on the same coordinates as 5/6, and 9/10 are lanes. 7/8 could hold the bar so it's independent of picture 5/6.
- Other calls: ImageAddCircle 0x21E; SetLineColor 0x218; SetFillMode 0x21C. Polygons have at most 99 points. IsVisible 0x205 gets no answer.
- **Rate:** calls are pipelined, with up to 8 in flight and reply timeout 1.5 s. So the "10 calls/s" figure is batch throughput, and one SetVisibility should land faster than 100 ms. Measure it.
- **Nav yield logic:** a route has started once the nav sends SetVisibility(frame 1,1), a switch, an item or text. It ends with SetVisibility(1,0) and then 5 s of quiet. The nav only sends on changes, so quiet alone does not mean the route has ended.
- At route end the nav leaves 3, 4 and buffer 6 visible. Clean up our handles after the nav has finished.

## Shift point

- Redline 7,000. The driver short-shifts (~5,500–6,000; the turbo runs out past 5,500). The gearbox may upshift on its own ~6,000 outside manual mode.
- The trigger point is set from the iDrive menu; the M-style stages are placed relative to it.

## Smallest standalone tool (proposal)

One process, one `.so`, run as `LD_PRELOAD=/var/opt/shiftlight-dev/libshiftlight.so /bin/cat`, built with clang + ld.lld like st1ng's `build.sh`.

- Reuse ID6's MIT DSI client (`dsi_bind.c`, `dsi_client.c`, `most_link.c`, `most_proto.c`), keeping the license notice.
- Mode `rate` (first, read-only): open MOST, loop `01 0C` for 30 s, print min/median/max round trip, samples/s and rpm. Take the 42861 lease per request like ID6 does.
- Later mode `hud`: extend the same client to find the owner of key `0x8200` in the registry and send HUD calls there; probe colours; then draw bar in picture 5, flip with one SetVisibility.

Needs on the Mac: `brew install lld` (no ld.lld yet; clang is there).

Open questions for the car:
- Real round trip of `01 0C` over MOST.
- Whether the HUD and tunnel calls slow each other down.
- Palette indexes for orange/red.
- Redline — confirm with the owner.

## F80 6WA cluster firmware (PSdZData, 2026-12-02)

SVT: KOMBI SWFL 000025A5 002.117.045 (348 KB, entropy 7.88: compressed/encrypted, unknown scheme - not zlib,
lzma, LZSS, LZ4, LZF), 000025A6 002.117.055 (main MCU program, plain Thumb, file offset 0 = 0x423EFB40),
000025A8 (resources, texts), FLSL 000025AA (names C6_BMW_L7_JADE.img, APIX links FE/HUD).
- HUDTerminal function table at 0x424549?? (file 0x64FFC): 200..247, 300, C01..C09.
- ImageAddBitmap: 0x42432C1C copies FBlock 82/52 C05 payloads (len-10 to 0x4364B8C0, 10-byte header kept);
  0x42432374 parses: handle u16 (only 0x13/0x14 = 19/20 take pictures), X u16, Y u16, type, segment (1..),
  segments in all, one unused byte. Type 0x83 with segment 1: data starts with width u16 BE, height u16 BE
  (stored in the picture); other types keep the old size. Data appended (max 0x21174 bytes), drawn when
  segment >= total. No GDC registers in this program: the pixels are drawn by the Jade's own firmware (probably
  the compressed 000025A5), so the pixel / run-length format is NOT in 000025A6.
- Car, type 83 + 250x116 + N+1 runs ending at row ends, RGB555 BE: all GREEN showed green with white and black,
  all RED showed white top / red bottom with a jagged edge: still wrong.
- Correction: 000025A6 IS the Jade's program (ARM926, Thumb): it builds Fujitsu GDC display lists itself
  (SetRegister words 0xF1nnRRRR at 0x424F3000..0x42508000). So the picture drawing code is in 000025A6 too;
  not found yet. The bootloader 000025A4 is Fujitsu FR (big-endian, RET 0x9720): another MCU.
- 000025A8 resources: a directory at offset 4, 13 u32 per image: width, height, stride (px), colour raw size
  (stride*h*2), colour packed size, colour offset, ?, alpha raw size (stride*h), alpha packed size, alpha offset,
  ?, 0, 1. The cluster's own icons are packed; the packing is not plain PackBits / N+1 RLE (no variant gave the
  raw size). Decoding these = the cluster's own picture format: next step.
- 000025A8 directory fields (13 u32): w, h, stride, colour raw bytes (stride*h*2), packed bytes, ?, packed
  offset (the block at field 6 is exactly "packed bytes" long), alpha raw, alpha packed, alpha offset, ?, 0, 1.
  Image 40 (177x31, no alpha) packed block starts like RLE with 16-bit ARGB1555 LITTLE-endian pixels (bit 15 set =
  opaque: a clean grey ramp 8421, 98c6, a108 ... ce73): 11 00 80 = run of 18 x 8000; 91 + 18 pixels = literal;
  01 74 ce = run 2; 81 + 2 px; 17 94 d2 = run 24 x d294; then "81 74 ce 73 ce 73 ce 53 ca ..." breaks the simple
  (c&0x7f)+1 rule (the literal goes on longer). Unsolved: no simple variant decodes whole blocks to w*h or
  stride*h pixels (tools: docs/rle_try.py, rle2/rle3 in the session). Note the pixel order (LE, bit 15 = opaque)
  differs from what was sent to the car (BE, bit 15 = 0): every picture sent so far was transparent/garbled.
- Correction (later the same day): directory field 5 (not 6) is the packed colour offset: field-5 blocks of
  "packed bytes" never overlap; field 6 is something else (the grey ramp seen there belongs to another block, so
  its token boundaries were guessed). Field-5 blocks still decode with no simple RLE / bit-6-skip variant to
  w*h or stride*h (tools g2.py, rle2.py, rle3.py, smooth.py, rend.py in /home/claude/kfw). Tiny images
  (127x2, 41x2) show long repeating "00 81 ff 81" runs past their own packed size: blocks may be shared, or
  this is an LZ-style format. The pixel decoder is not found in 000025A6 (maybe GDC hardware or 000025A5).
- 2026-12-02 noon: st1ng's coding (nbtevo-carplay-advanced release-2.0.0 tools/hud_c05.py: 4-byte A B G R pixels, runs
  0x80|n / literals n, rows never crossed, segments <= 438) gives the RIGHT COLOURS on the F80 6WA over the whole
  250 x 116, but streaked; segment sizes 100/200/438/one call and n vs n+1 all streak alike, a white picture is clean.
  Theory: the Jade reads each row from an aligned word; rows are 10..40 bytes, so most start unaligned. Test ready:
  SP_BMPREV variants pad each row to 4 / 8 / 2 / 16 bytes (zeros), 5 = none (thu-vong-tua-anh.bat).
- 2026-12-02 evening, NBT firmware (PSdZData N18092I, swfl_0000271a -> NavigationFully / NavNBTEvoController), read
  from the ARM code, no guesses: the NBT's navigation picks the compressor by name: "NBT_RLE32" -> the Bosch coder,
  "NBT_RLE16" -> CRLE16Compressor (0x8a1a7c). NavNBTEvoController logs "NBT_RLE16 (Conti)" and "RLE_2 (Jade/Conti/L7)"
  for config 1, and with the same config sets BitmapType 0x83 (0x81 otherwise) - the 6WA is a Jade (C6_BMW_L7_JADE).
  st1ng's coding is the Bosch RLE32: that is why the 6WA showed it streaked. CRLE16 (0x8a1df4 -> 0x8a2a90, 0x8a1238,
  0x8a1b80, 0x8a1d9c, 0x8a1350):
  1. 16-bit pixels: bit 15 = (alpha == 255), R5 G5 B5 ("gv_argb1555_rle"); rows padded to stride = w*2 rounded up to
     8 bytes with copies of the row's last pixel;
  2. the little-endian buffer byte-swapped in 32-bit words, then read as little-endian halfwords;
  3. over all stride*h halfwords (rows not split): run [0x80|(n-1)][lo][hi], n = 2..128; literal [n-1][n x lo hi],
     n = 1..128, a literal stops before two equal halfwords;
  4. zeros to a multiple of 4, then the whole stream byte-swapped in 32-bit words.
  src/bitmap.c bmp_rle16nbt; checked byte for byte against a Python model of the ARM code and decoded back to the
  picture. SP_BMPREV now sends variants 1-4 in RLE16 (tx 0/4/0/1, seg 200/200/438/200) and 5 the old RLE32.
- Same evening, KOMBI 000025A8 checked against it: with field 6 as the packed offset, 395 of the cluster's 477 own
  icons decode BYTE-EXACTLY (stride*h pixels, ending in the last word) with the NBT_RLE16 rules above (both 32-bit
  swaps, 0x80|(n-1) runs, n-1 literals, ARGB1555 with R in bits 14..10): the night-vision deer/person come out
  orange/red. The other 82 parse to the end too but overshoot (other padding). So the 6WA's own picture format IS
  NBT_RLE16. Row stride differs: NBT 4 px (250 -> 252), the icons 16 px; SP_BMPREV variants 2..4 send 240 wide
  (x 5), where both agree. 000025A5 (348 KB, entropy 7.88) stays unreadable; 000025A6 has no software RLE loop.
  Follow-up: of the 82, 75 end in one last run of 0xCDCD (MSVC "uninitialised heap" fill: BMW's PC converter read
  past its buffer) that only crosses the end, so the pictures are exact: 470 of 475 16-bit icons decode fully, 5 miss
  their last 2..14 pixels; the 2 icons with raw = stride*h are 8-bit (same packets, 1-byte pixels) and decode too.
- 14:5x, KOMBI 000025A6 HUDTerminal function table (file 0x64FFC): 200 201 203 204 205 20E 210 211 215 218 219 21B
  21C 21D 21E 21F 220 226 227 229 22B 247 300 C01..C09; length checks: 201:5 203:2 204:3 20E:4 211:7 215:10 21C:3
  21E:19 226:4 227:7 229:18 22B:7. The dispatcher (0x42431B82) queues render commands (0x42432888 jump table).
  0x227 on handles 0x15/0x16 (21/22): value u32 at bytes 2..5, fill = value x height / max ([obj+0x20]) -> redraw;
  0x229 stores max (bytes 8..11) at [obj+0x20]. A native bar the cluster redraws from a 7-byte call (objects
  0x4369c754 / 0x4369c77c); which bar it is on screen is not known yet (SP_BARPROBE). M View itself is drawn by the
  cluster from its own rev signal: nothing to feed it.
- 2026-12-04 simulation (sim/sim_dsi.c SIM_BMP=f80: the 6WA's C05 parser + NBT_RLE16 decoder, segment time SIM_SEGMS,
  19/20 layered, SIM_PULL rev profile; the real worker): delay of the band behind the engine, rising through 6000 /
  after a shift: old (1 layer, 20 ms pause) ~400-530 ms; 1 layer no pause ~270 ms; 2 layers ~230 ms; 2 layers +
  look-ahead (up only, 200 ms max) ~165 / 235 ms; 2 layers at 25 ms a segment ~270 / 400 ms. The floor is the rev
  signal itself: CD0 comes every ~100 ms (~80 ms old on average) - only the look-ahead gets under it.
- 2026-12-04, the car felt laggy: every picture went over the MOST control channel (~4 KB = ~10 segments, each
  answered ~100 ms later). Now: the 6WA places a picture at the header's X, Y (parser 0x42432374 -> 0x4242a222 /
  0x4242a26c), so the band layer (20) is only the lit band's box, inside only, no smoothing: 0.3-0.7 KB = 1-2
  segments; the static layer (19) cropped too and sent only on a gear / mode change; at most one band picture per
  CD0 reading. Simulation (SIM_ANSMS=100): delay ~130 ms (rising: ~0 with the look-ahead; after a shift ~230 ms),
  bus load ~6x less than the one-picture version.
- 2026-12-04 simulation checks before the car (service mode, the app's own path; sim/sim_dsi.c f80 model, 19/20 in
  either order, answers after 100 ms, scripts with stop / nav / gone): no pixel outside the design in any frame; the
  band within 18 px of the ideal; same picture whichever layer lies on top (stripes moved to the band layer, the
  static outline never under it); the pictures leave the HUD when the BMW navigation or another client draws (they
  had stayed before); tyre screen at a 5 s stop and back; surfaces gone and back; 3 min run, 0 refusals.
  Only the ~0.25 s switch to and from the tyre screen shows the band without its stripes.
- 2026-12-04 09:29-09:31 on the car: two pictures (19 + 20) are fine with the engine off and break up into pieces
  once the revs move (the cluster redraws the HUD often then): back to ONE picture on 19. A picture smaller than
  the surface, placed at X, Y, IS shown right (engine-off photo). Now one picture: static part smooth + lit band
  crisp, cut to its box (~2.9-3.7 KB), one per rev reading; simulation (sim models the two-picture breakage):
  rising ~130 ms behind with the look-ahead, ~300 ms after a shift, ~180 ms a picture.
- 2026-12-04 14:38 the car, engine running (thu-toc-do v6 A): revs 49-50 per 5 s (10 a second); a ~4.1 KB picture
  acknowledged in ~38 ms (110 ms with the engine off); 83 pictures in 30 s. The next run then found surface 19
  without a size (ImageGetSize unanswered) for ~30 s: the cluster was still drawing the pictures it had acknowledged.
  That is the lag the driver saw (gear 2 on the HUD in 6th). Now each picture is followed by ImageGetSize and the
  next waits for its answer (SP_SYNC); the simulation (SIM_DRAWMS=350) shows the lag bounded (~0.8 s) instead of
  growing (2+ s). The real drawing time per picture is logged ("drawn ... ms").
- 2026-12-04 14:44 car (thu-toc-do v7): with the ImageGetSize barrier the cluster drew each bitmap in 715 ms avg (748
  max) cropped (~4.1 KB) and 747 ms (813 max) whole (~4.4 KB), 0 unconfirmed: no backlog any more, but a bitmap
  band can move only ~1.3 times a second, whatever its size. Next (built, not yet on the car): the band as ONE
  filled polygon on 20 (mh_band_poly: a convex slant cut where the revs end, + the flat bar; <= 8 points) over the
  static picture on 19 (sport-band "p" / SP_BANDPOLY=1): rising = one AddPolygon, falling / shift colour =
  RemoveAll + fill + AddPolygon; ImageGetSize on 20 every ~2 s logs the cluster's drawing time. Simulation (sim
  draws polygons at once): ~180 ms behind the engine, the shape matches the band outline. Test: thu-vong-tua-nhanh.bat
  (A polygon band 40 s, B SP_BARPROBE 0x227 bar on 21/22).
- 2026-12-08 10:46 CAR (thu-da-giac v4, the driver answered at the HUD, no video): filled polygons SHOW only on 5/6
  with panel 1 shown (phase 5). NOT seen: 20 over picture 19, 20 alone, 20 + panel 1, 19 after its picture, 20 via
  SwitchVisibility 19->20, and SwitchVisibility + panel 1 + 16 (the "old recipe" control). Every call of every phase
  was acknowledged (op d). Real timing, same in all phases: RemoveAll + fill + AddPolygon, each waited for, 797 ms
  median (726-839) = ~265 ms per call; ImageGetSize after that 242 ms median (241-286). So 19/20 take bitmaps only;
  the polygon band must live on 5/6 (126 x 77, the nav-arrow area). Next: thu-vung-56.bat (SP_P56): 5/6 without
  panel 1, 5/6 next to the M picture (black patch?), a photo of a ruler on 19 + the 5/6 box, and pipelined /
  waited / double-buffer timing on 6.
- 2026-12-10 14:35-14:37 CAR (thu-di-chuyen, thu-kich-thuoc-anh; engine off; driver's answers):
  - C06 ImageSetPositionRotation on 20 (offset and absolute forms): all 46 acknowledged (262 ms avg), NOTHING moved.
  - Pictures do NOT stack on one surface: a small piece at X,Y on 19 replaced the whole M picture (driver: not both).
    So the delta HUD cannot work. The driver also saw pictures overlap during the two-surface tests and wants ONE
    surface only (19 or 20).
  - ImageAddBitmap time vs size, sent + ImageGetSize answered, 3 each:
    - tx 0: 484 B 375 ms, 1412 B 441, 2640 B 617, 3508 B 728, 4340 B 853 = 289 ms + 0.127 ms/byte (~7.9 KB/s).
    - **tx 1: 324-336 ms whatever the size** (sent in ~70 ms). If tx 1 pictures are really shown whole, a full
      picture takes ~330 ms instead of ~850 (2.5x).
  - Next: thu-tx1.bat (SP_TXCHECK: tx 0 vs tx 1 on 19, then 12 s of revs over tx 1, driver answers).
    cai-hud-tx1.bat installs the one-surface bitmap HUD with sport-tx 1, only after that test says yes.
- 2026-12-10 14:42 CAR (thu-tx1, engine off, driver's answers): tx 1 pictures on 19 are SHOWN whole and sharp (B yes);
  12 s of revs over tx 1: 38 pictures, 319 ms avg / 345 max each (sent + drawn), 0 failed, driver: smoother and
  faster, no picture faults (C yes). tx 0 reference: the same picture drawn after 242 ms (ImageGetSize only, after
  sending). Next: cai-hud-tx1.bat (one surface, sport-tx 1), then a drive to confirm with the engine running.
- 2026-12-10 14:45 CAR (owner, after cai-hud-tx1 and a drive): "very smooth". Then NBT-load work (SIM only, the NBT's
  own CPU/RAM not yet measured - do-hieu-nang.bat):
  - hysteresis SP_HYST (60 rpm): idle wobble (820 +-30 rpm, SIM_IDLE) sent 35 pictures in 20 s, now 1; launch lag
    780 -> 790 ms in the simulator (tx 1 model), no wrong frames;
  - the app's settings files (6 on flash) read once a second instead of 4 times; navigation is now seen from the
    car file read every 50 ms (it yields at once);
  - waits for an answer poll every 2 ms (was 1), the bitmap loop sleeps 8 ms (was 5);
  - worker + simulated cluster in strace, 20 s launch profile: sleeps 3995 -> 3337, file opens 706 -> 430.
  - rendering cost per picture (host, -O2): mh_frame 0.10 ms, crop 0.03 ms, RLE16 0.07 ms - small at ~3 pictures/s.
- 2026-12-10 15:14 owner: "switching from the rev HUD to the tyre screen is very laggy". Code: the screen waited a
  fixed 5 s stopped, the tyres were asked only every 5 s (so up to ~10 s), and the tyre picture went uncropped
  (250 x 116) without waiting for it to be drawn. Now: sport-tyre-delay (default 2 s); the tyres are asked the moment
  the car stops; the picture is cropped like the rev picture and waited for (no rev picture queues behind it). SIM
  (tx 1 model 280 ms, car file every ~0.5 s): stop -> tyre screen 2.8 s, moving -> rev picture 0.58 s.

## 2026-12-12 — a second HUD style: "curve" (choosable)

- From the owner's photo (a sports-bike dash): an S-shaped rev band from bottom left (0) to top right (8,000 rpm),
  thin to thick, filled white up to the revs, dark grey beyond, red stripes from the shift point (7,200), all red at
  the shift; white top edge with ticks every 500 rpm and labels every 1,000; the gear big at the bottom right (N
  green), the mode left of it. `mh_curve()` in src/mhud.c, band per column from design/gen_mhud_curve.py
  (src/mhud_curve.h); preview docs/hud-style-curve.png (colours cut to the car's 16 bits).
- Chosen by the file `sport-style` in the plugin folder (`m` default, `curve`); the worker reads it once a second, so
  the HUD changes within ~1 s, no restart. Written by kit-f80/chon-giao-dien.bat, or by two new radio buttons in
  My Vehicle → Shift Light ("Giao dien: M", "Giao dien: Duong cong"; actions 27/28, models 57/58) once
  kit-f80/cai-menu-giao-dien.bat has put the new libShiftLight.so and ShiftLight.xml in (old ones kept in
  /var/opt/hudsport/menu-truoc/, bo-menu-giao-dien.bat puts them back; files swapped by rename, never overwritten
  while loaded). SP_STYLE overrides the file.
- SIMULATOR ONLY: the switch m → curve mid-drive shows in the next picture (event "bitmap HUD: style curve"); curve
  pictures all accepted (sim/scenarios.py check 4).
- NOT YET ON THE CAR: a curve picture is ~5.8–6.9 KB RLE16 against ~3.6 KB for the M band (the slanted band spans
  ~80 rows). tx 1 took ~320–336 ms whatever the size in the sizes measured so far, which were smaller; whether a
  7 KB picture keeps that is to be read from the log ("sent ... ms avg"). With tx 0 it would be ~1.1 s a picture:
  the curve style is for tx 1 only.

## 2026-12-12 — the oil and coolant screen (choosable)

- From the owner's photo: OIL (50..150 C) and COOLANT (50..130 C), each a label, the value, a bar red up to the value
  with a pointer, pale beyond and orange/red at the hot end (8-px steps: ~5.3 KB a picture), the scale under it; the
  value red from 130 C oil / 115 C coolant; "--" and an empty bar when unknown. `mh_temps()`; preview
  docs/hud-temps.png.
- Source: CDS `engine.temperature`, `{"temperature":{"engine":19,"oil":18}}` (MGD4096's Gauge App for NBT Evo /
  EntryNav2 reads it; "engine" is taken as the coolant there too, marked "compare with the cluster"). The plugin
  subscribes it, logs the first 8 raw texts, and writes `coolant` / `oil` lines (-999 none) to the car file.
  An oil 0 beside a coolant above 40 C is treated as unknown (the placeholder Gauge App saw, its commit c3742f9).
- Chosen by `sport-temps` (on / off): the iDrive radio "HUD: Nhiet do dau/nuoc" (action 29, model 59; needs
  cai-menu-giao-dien.bat) or chon-giao-dien.bat option 3. While on, no rev pictures; a new picture when a value moves
  by 1 C.
- SIMULATOR ONLY (scenarios 5): shown, follows a warming engine, oil-0 placeholder and no data give dashes.
- NOT YET ON THE CAR: whether this F80's NBT publishes engine.temperature to a plugin at all, and whether "engine" is
  the coolant. The plugin log ("car: engine.temperature coolant .. oil .. ('raw')") and events.log ("temperature
  screen coolant .. oil ..") will say; compare with the iDrive or cluster reading.

## 2026-12-15 — the car is an F30 (N20) with an F80 6WA cluster; the shift point follows the menu

- Correction from the owner: the test car is an **F30 with an N20**, fitted with an F80 M3 6WA cluster and the factory
  HUD (not an F80). Cluster and HUD findings stand; engine-specific ones (S55 rows in research-2026-12-14) do not.
- The bitmap HUD's shift point was a fixed 7,200 rpm (the M3's). The N20's limiter is ~7,000, so the red shift never
  showed. It now follows the iDrive menu's "Shift point" (shift-rpm, 5,000–6,500; default 5,500 when never set),
  read once a second; event "bitmap HUD: shift point N rpm". SP_SHIFT overrides. Sim check 7.
- The band still reads 0–8,000 (the 6WA's own scale); the N20 fills it to ~7/8.

## 2026-12-15 — CAR LOG: no worker since 2026-12-10 07:43 reached the car

- hud-tool-result.txt, cai-hud-tx1 on 2026-12-10 15:45 and 2026-12-12 17:13: `cp: Can't open destination file
  (.../shiftlight-worker.so): Resource busy`. The `&&` chain stopped there; the worker stayed the 313,504-byte file of
  2026-12-10 07:43 (UTC), the tx 1 build the owner called "very smooth". So the clean-up, the NBT-load work, the faster
  tyre screen, the styles, the temperatures and the shift point never ran on the car. The menu did change:
  cai-menu-giao-dien.bat puts its files in by rename (`mv -f`), which QNX allowed over the loaded libShiftLight.so.
- Fix (kit-f80 cai-hud-tx1 / cai-hud-bitmap / bo-hud-bitmap): copy to `shiftlight-worker.so.moi`, `mv -f` over the
  worker, check the size, recreate `on`, then SIGTERM the running worker (SLP_PID) so the plugin's watcher starts the
  new file (≤ ~20 s). Not yet run on the car.
- CAR (2026-12-15 09:23–09:25): the renamed install worked ("DA CAI HUD BITMAP", worker 264,476 bytes on the head
  unit, sport-style curve, tx 1). Owner, 09:29: the HUD shows all its information. Picture timing of the curve style
  and the temperature source still to be read from the logs.

## 2026-12-15 09:30 — CAR (F30 N20): styles, temperatures and shift point confirmed

From kiem-tra-giao-dien (plugin log, worker log, events.log; engine idling in P, cold start):
- **CDS `engine.temperature` exists on this car** and reaches the plugin: `{"temperature":{"engine":30,"oil":30}}` at
  start, then engine 30→34 while oil 30→32 in ~60 s, later coolant 51 / oil 41. "engine" rising faster than oil fits a
  coolant reading (still worth one look against the iDrive/cluster value when warm). No oil-0 placeholder seen.
- **Temperature screen drawn on the HUD:** 5,192 bytes, 310 ms, accepted.
- **Curve style on the HUD:** 9,424 bytes a picture (larger than the sim estimate: gear P and COMFORT), 53 of 53
  accepted, sent 255 ms avg, drawn 246 ms avg / 285 max. So tx 1 keeps ~250–330 ms a picture up to 9.4 KB.
- **Live switches work:** style m ↔ curve and screen revs ↔ temperatures from the iDrive menu, within a second.
- **Shift point from the menu:** the shift-rpm file holds 5,000 (set 2026-12-02), and the HUD took it ("shift point
  5000 rpm").
- kiem-tra-giao-dien.bat: QNX has no `head`; that line removed.

## 2026-12-15 — with nbtevo-carplay-advanced (CarPlay arrows on the HUD)

- st1ng's nbtevo-carplay-advanced (1.5.3) draws CarPlay turn-by-turn on a 6WA HUD itself (polygons on the navigation's
  handles: 1 frame, 2 street, 3 distance, 4 unit, 5/6 picture; README: tested on a BMW F30 NBT Evo ID5 1803). It writes
  the route to /dev/shmem/carplaymenu-routeguidance; we step aside while route_state is 1/5/6 (ported from jdog-35).
- Gap found: stepping aside removed our picture but left **panel 1 hidden** (we hide it while drawing, see the black
  trapezoid). On the 6WA the 5/6 picture only shows with panel 1 visible (car, 2026-12-08), so CarPlay's arrow would
  likely have stayed invisible. bmp_layers_off() now shows panel 1 again (also before the BMW navigation and at the
  end). SIM: hidden while we draw, shown when the route starts (scenario 8). Not yet with carplay-advanced in the car.
- kiem-tra-giao-dien.bat also lists carplay-advanced's folders and the route files.

## 2026-12-15 — the band trails the cluster: where the time goes, and the look-ahead

- CAR log (09:30, engine idling): each rev reading 4–80 ms old (CD0 ~10 a second); a picture 255 ms all told, of which
  246 ms waiting for the 6WA to draw it (ImageGetSize answer). So the cluster's drawing sets the pace (~4 pictures a
  second, any size), and the band shows revs ~0.3–0.5 s old. The cluster's needle is drawn by the cluster itself.
- The look-ahead (draw where the revs will be) had been off since 2026-12-04 (a laggy run before the draw-sync). Its
  slope came from the drawing loop, which saw one reading in three. Now the slope is taken in the receive thread from
  every reading (mean of the last two steps; a drop below -3000 rpm/s taken alone).
- SIM (6WA draw 246 ms, launch with two shifts, sim/scenarios.py 9): rising lag median ~530 ms without, ~260–280 ms
  with the look-ahead (300 ms, at most +500 rpm ahead). Cost: the one picture after a shift can stand ~1,200 rpm
  high (~840 without). Now on by default; sport-pred "off" (chon-giao-dien.bat 4/5) turns it off. Not yet on the car.
- **Owner 18:31: no prediction - real revs only.** The look-ahead is removed from the code (not just off); the band
  shows the newest CD0 reading. SIM with real revs: rising lag median ~510 ms (scenario 9).
- What is left to try with real revs: whether the ~246 ms wait is drawing or a fixed answer delay (it is the same for
  every size and for tx 0 / tx 1). sport-sync "2" (chon-giao-dien.bat 4; 5 = back to normal) waits after every 2nd
  picture so one goes while the cluster still draws. If the cluster really draws (as the simulator models it), the
  wait doubles and the band gets slower (sim 515 -> 640 ms): the worker then goes back to waiting after every picture
  by itself (a wait > 380 ms; event "back to waiting after every picture"). Not yet on the car.
- 2026-12-15 18:40 owner: "smooth and accurate" with real revs. The band now follows the revs in 40-rpm steps (the
  drawing's own resolution; was 80) and the anti-flicker margin (60 rpm) applies only below 1,500 rpm (idle wobble);
  before, any change under ~60–100 rpm was never drawn at any revs. SIM: idle 20 s still 5 pictures; a launch 39
  pictures (36 before), the error there being the cluster's ~0.5 s, not the rounding. The pace stays the 6WA's.
