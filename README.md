# Sport HUD for the BMW F30  (NBT Evo ID6, 6WA M3 cluster, factory HUD)

*English below · [Tiếng Việt ở phần sau](#tiếng-việt)*

![M-style HUD (simulator picture)](docs/images/hud-m-mau.png)

## English

An app for the NBT Evo head unit (QNX). It draws a BMW-M-style HUD on the factory head-up display, through the
instrument cluster's HUDTerminal (MOST FBlock 0x82):

- an M rev band;
- the gear next to the km/h;
- the drive mode;
- a tyre-pressure screen.

Test car: BMW F30 fitted with an F80 M3 6WA (Continental / Jade) cluster and the factory HUD, NBT EVO N18092I.

### What works (seen in the car)

- **Pictures on the HUD:** the cluster's picture format, NBT_RLE16, was found by reading the NBT firmware
  (`src/bitmap.c`). Pictures show sharp, without streaks.
- **One surface only (19)**, with the navigation panel (1) hidden, so there is no black trapezoid and no overlapping.
- **Smooth revs:** pictures go on the MOST **asynchronous channel (tx 1)**. Measured in the car (2026-12-10):
  - tx 1: every picture drawn in ~320 ms, whatever its size, about **3 pictures a second**;
  - tx 0: ~850 ms for a full picture.

  The driver's verdict was "very smooth". Each picture waits until the cluster has drawn it (ImageGetSize), so
  nothing queues behind it.
- **The gear** comes from iDrive's `driving.gear`. An unknown code shows "-", never a guess.
- **The drive mode** follows the car.
- **The HUD steps aside** for BMW and CarPlay turn arrows.
- **Light on the NBT:**
  - no new picture while the revs only wobble (60-rpm hysteresis);
  - the settings are read once a second;
  - drawing a picture takes ~0.2 ms (host).
- **Tyre screen:** shown 2 s after stopping (`sport-tyre-delay`), in bar, psi or kPa (`sport-tyre-unit`).

### Known limits (measured, not guessed)

- The factory **M View** is drawn by the cluster itself from its own rev signal. Its state machines are
  `TachoHud`, `TachoShiftLightsHud` and `GearMHud` (firmware 000025A6). The head unit cannot feed it.
- Things that do **not** work on this cluster, all tried in the car:
  - polygons on 19/20 (they show only on the navigation surfaces 5/6, behind its black panel);
  - stacking small pictures on one surface (a picture replaces the last);
  - moving a picture with ImageSetPositionRotation (C06);
  - two picture surfaces at once (they break up with the engine running).
- **Tyre pressures:** this car's 05.00 C02/C09 answered `FFFE` (no value). No CDS property carries pressures. A real
  source is still being looked for, and nothing is shown without valid values.

### Install (Windows, folder `kit-f80/`)

You need an ENET cable, SSH on the head unit and Windows with `ssh`. Every bat asks for the **root password**: type
it yourself; it is not stored in this repository. The iDrive app (ShiftLight plugin, `kit/install-app.bat`) must
already be installed.

| File | What it does |
|---|---|
| `cai-hud-tx1.bat` | **Install** the bitmap HUD on one surface, tx 1 (recommended) |
| `cai-hud-bitmap.bat` | Install the same HUD on tx 0 (fallback) |
| `bo-hud-bitmap.bat` | Uninstall: back to the previous HUD |
| `status.bat` | Status |
| `lay-log-so-lop.bat` | Read-only: gear codes and raw tyre data after a drive |
| `thu-ap-suat-lop.bat` | Read-only: scan of 05.00 C00..C3F (tyre data hunt) |
| `do-hieu-nang.bat` | Read-only: CPU / RAM of the HUD and iDrive, HUD on vs off |

`files/hudsport-worker-bitmap.so` and `files/bmptest.so` are the same build; checksums are in
`files/SHA256SUMS.txt`. Results go to `hud-tool-result.txt`. `tools/analyze_carlog.py` summarises a result file.

**Settings** (files in the plugin folder `/var/opt/hmi/data/ID5/Plugins/ShiftLight`):

| File | Values |
|---|---|
| `sport-tx` | `1` (fast) or `0` |
| `sport-tyre-delay` | Seconds stopped before the tyre screen (2) |
| `sport-tyre-unit` | `bar`, `psi` or `kpa` |
| `sport-gear-est` | `1` estimates the gear only when the car sends none (default off) |

### Build, tests, simulator

```
./build.sh                 # clang + ld.lld (no QNX SDK); runs the host tests
sim/build.sh && python3 -I sim/scenarios.py   # simulator scenarios (stale revs, gear codes, tyres)
```

The simulator (`sim/`) runs the real worker against a model of this car's cluster: the NBT_RLE16 decoder, drawing
time (`SIM_DRAWMS`, `SIM_BPS`), rev profiles (`SIM_PULL`, `SIM_IDLE`) and scripted states. Every measurement is in
[`docs/findings.md`](docs/findings.md). The reports are:

- [`docs/audit-2026-12-08.md`](docs/audit-2026-12-08.md) and [`docs/audit-2026-12-08b.md`](docs/audit-2026-12-08b.md):
  the audit;
- [`docs/research-2026-12-10.md`](docs/research-2026-12-10.md): other ID6/MGU repositories and the factory M view;
- `docs/archive/`: dropped experiments.

> ⚠️ Test while **parked**. Keep `bo-hud-bitmap.bat` and SSH at hand. The app only reads car data and draws through
> the HUDTerminal: it never writes to engine, gearbox, DSC or TPMS.

### HUD styles (2026-12-12)

Two styles for the rev HUD: `m` (the M band, default) and `curve` (an S-shaped band rising to the right, gear at the
bottom right; preview `docs/hud-style-curve.png`). Pick one with `kit-f80/chon-giao-dien.bat`, or in iDrive
(My Vehicle → Shift Light → "Giao dien: M / Duong cong") after `kit-f80/cai-menu-giao-dien.bat` and an iDrive restart.
The HUD changes within about a second. The curve style is simulator-tested only so far and is meant for tx 1.

| Revs: curve (top four) and M (bottom) | Oil and coolant |
| --- | --- |
| ![HUD styles](docs/hud-style-curve.png) | ![Oil and coolant](docs/hud-temps.png) |

### Oil and coolant screen (2026-12-12)

A third HUD screen: **OIL** (50–150 °C) and **COOLANT** (50–130 °C), each with its value, a bar filled red up to the
value with a pointer, an orange-to-red hot end and the scale under it (preview `docs/hud-temps.png`). The value turns
red from 130 °C oil / 115 °C coolant; "--" and an empty bar when the car sends nothing.

- **Choose it:** iDrive → My Vehicle → Shift Light → "HUD: Nhiet do dau/nuoc" (after `kit-f80/cai-menu-giao-dien.bat`
  and an iDrive restart), or option 3 of `kit-f80/chon-giao-dien.bat`. "HUD: Vong tua" goes back to the revs.
- **Source:** the CDS property `engine.temperature` (`{"temperature":{"engine":94,"oil":111}}`), as MGD4096's Gauge App
  reads it on NBT Evo / EntryNav2. `engine` is taken as the coolant. An oil value of 0 beside a warm coolant is shown
  as unknown (a start-up placeholder).
- **Status:** simulator only. Whether this car's NBT publishes `engine.temperature` to the plugin, and whether
  `engine` is the coolant, is still to be checked: the plugin logs the first raw values, compare them with iDrive.

## Tiếng Việt

Ứng dụng chạy trên đầu NBT Evo (QNX). Nó vẽ HUD kiểu BMW M lên HUD zin thông qua HUDTerminal của cụm đồng hồ
(MOST FBlock 0x82):

- dải vòng tua M;
- số đang chạy cạnh km/h;
- chế độ lái;
- màn áp suất lốp.

Xe thử: BMW F30 lắp cụm đồng hồ 6WA của F80 M3 và HUD zin, đầu NBT EVO N18092I.

### Đã làm được (đã thấy trên xe)

- **Ảnh lên HUD:** đã tìm ra định dạng ảnh NBT_RLE16 bằng cách đọc firmware NBT. Ảnh lên HUD rõ nét, không sọc.
- **Chỉ vẽ 1 lớp (19)** và tắt tấm khung, nên không còn mảng đen, không bị chồng hình.
- **Vòng tua mượt:** gửi ảnh qua **kênh tx 1**. Đo trên xe ngày 10/12/2026:
  - tx 1: mỗi ảnh khoảng 320 ms, ảnh to hay nhỏ cũng vậy, tức khoảng **3 ảnh mỗi giây**;
  - tx 0: khoảng 850 ms cho một ảnh đầy đủ.

  Chủ xe nhận xét "rất mượt". Mỗi ảnh đều đợi đồng hồ vẽ xong nên không bị dồn hàng.
- **Số đang chạy** lấy từ `driving.gear` của iDrive. Gặp mã lạ thì hiện "-", không đoán.
- **Chế độ lái** theo xe.
- **Tự nhường HUD** cho mũi tên dẫn đường của BMW và CarPlay.
- **Nhẹ cho NBT:**
  - vòng tua chỉ dao động nhẹ thì không gửi ảnh mới;
  - file cài đặt đọc 1 lần mỗi giây;
  - vẽ một ảnh mất khoảng 0,2 ms.
- **Màn áp suất lốp:** hiện sau khi dừng xe 2 giây, đơn vị bar, psi hoặc kPa.

### Giới hạn (đã đo, không phải đoán)

- **M View zin** do đồng hồ tự vẽ từ tín hiệu vòng tua của nó. Đầu NBT không đưa dữ liệu vào được.
- Những cách **không chạy** trên đồng hồ này (đều đã thử trên xe):
  - vẽ đa giác trên lớp 19/20;
  - ghép ảnh nhỏ đè lên ảnh lớn;
  - dịch chuyển ảnh bằng lệnh C06;
  - dùng 2 lớp ảnh cùng lúc.
- **Áp suất lốp:** xe chưa trả về số thật (FFFE). HUD không hiện số khi không có dữ liệu thật.

### Cài đặt (thư mục `kit-f80/`)

Xem bảng file ở phần English. Tóm tắt:

- **Cài:** `cai-hud-tx1.bat`.
- **Gỡ:** `bo-hud-bitmap.bat`.
- **Dự phòng (tx 0):** `cai-hud-bitmap.bat`.
- Mỗi file bat sẽ hỏi mật khẩu root; bạn tự gõ, mật khẩu không lưu trong repo.
- Phải cài app iDrive trước (`kit/install-app.bat`).

> ⚠️ Chỉ thử khi **xe đỗ**. Ứng dụng chỉ đọc dữ liệu xe và vẽ lên HUD, không ghi gì vào động cơ, hộp số, DSC hay hệ thống
> áp suất lốp.

---

### Giao diện HUD (12/12/2026)

Hai giao diện vòng tua: `m` (thanh M, mặc định) và `curve` (dải cong chữ S đi lên bên phải, số ở góc dưới phải; ảnh
mẫu `docs/hud-style-curve.png`). Chọn bằng `kit-f80/chon-giao-dien.bat`, hoặc trong iDrive (My Vehicle → Shift Light →
"Giao dien: M / Duong cong") sau khi chạy `kit-f80/cai-menu-giao-dien.bat` và khởi động lại iDrive. HUD đổi trong
khoảng 1 giây. Giao diện cong mới thử trên giả lập, dùng với tx 1.

### Màn nhiệt độ dầu và nước làm mát (12/12/2026)

Màn HUD thứ ba: **OIL** (50–150 °C) và **COOLANT** (50–130 °C), mỗi dòng có số nhiệt độ, thanh đỏ chạy tới giá trị kèm
vạch chỉ, đoạn cuối chuyển cam sang đỏ và thang đo bên dưới (ảnh mẫu `docs/hud-temps.png`). Số chuyển đỏ khi dầu từ
130 °C, nước từ 115 °C; hiện "--" và thanh trống khi xe không gửi dữ liệu.

- **Cách chọn:** iDrive → My Vehicle → Shift Light → "HUD: Nhiet do dau/nuoc" (sau khi chạy
  `kit-f80/cai-menu-giao-dien.bat` và khởi động lại iDrive), hoặc lựa chọn 3 trong `kit-f80/chon-giao-dien.bat`.
  Chọn "HUD: Vong tua" để quay lại vòng tua.
- **Nguồn dữ liệu:** thuộc tính CDS `engine.temperature` (`{"temperature":{"engine":94,"oil":111}}`), giống Gauge App
  của MGD4096 trên NBT Evo / EntryNav2. `engine` được hiểu là nhiệt độ nước. Dầu báo 0 khi nước đã nóng được coi là
  chưa có số (giá trị tạm lúc khởi động).
- **Tình trạng:** mới thử trên giả lập. Chưa xác nhận xe này có gửi `engine.temperature` cho plugin không, và
  `engine` có đúng là nước làm mát không: plugin ghi các giá trị thô đầu tiên vào log, so với số trong iDrive.


## Earlier version: vector HUD for the F30 (`kit/`)

Draws on the **factory head-up display** of a BMW F30 with an NBT Evo head unit (iDrive 6):

- **Rev screen:** a BMW-style rev curve (0 → 6, the last part orange) and a big gear digit in the middle.
- **Tyre screen:** pressure (big) and temperature of all four tyres; a low tyre turns orange.
- **Screen choice in iDrive:** My Vehicle → Shift Light → `HUD: Vong tua` (revs) or `HUD: Ap suat lop` (tyres).
  Without a choice the tyre screen shows by itself after the car has stood still for 5 s.
- **Cluster screen:** while the HUD shows BMW's own M View, the cluster moves the picture down to its own screen
  (176 × 126); the app notices within 3 s and redraws the screens to fit it (not yet confirmed in the car).

![HUD on the F30 (simulation; red outline = the part of the HUD that really shows)](docs/images/hud-f30.png)

A fork of [jdog-35/nbtevo-hud-shiftlight](https://github.com/jdog-35/nbtevo-hud-shiftlight), built on the research of
st1ng (nbtevo-carplay-advanced), NBT-AAD and ID6 Apps (see `NOTICE`). A personal, non-commercial project.

> ⚠️ Test while **parked**. Always keep SSH access and `uninstall-app.bat` at hand to remove it.

### How it works

The head unit does not send video to the HUD. The instrument cluster (KOMBI) draws the HUD picture and sends it to the
HUD over LVDS; the head unit tells the cluster what to draw over MOST, through the cluster's **HUDTerminal**
(FBlock 0x82, instance 0, at device 0x0101), the same way the BMW navigation draws its turn arrows. The app's worker
runs on the head unit (QNX), opens its own client of the head unit's MOST service (DSI) and draws with vector calls:
fill colour (0x21B), polygons (0x21D), text (0x210), clear (0x220), visibility (0x204) and double-buffer switching
(0x20E). It steps aside while the BMW navigation or a CarPlay route uses the HUD.

### Install (Windows, `kit/`)

You need: an ENET cable, SSH enabled on the head unit, and Windows with `ssh`.

1. Download the repository and open the **`kit/`** folder (the built files are already in `kit/files/`).
2. Run **`install.bat`**: copies the files to the car (`/var/opt/hudsport`).
3. Run **`install-app.bat`**: installs (or updates) the app in iDrive (My Vehicle → Shift Light), keeping your settings.
   Every update needs this step too: `install.bat` alone does not replace the running app.
4. **Restart iDrive** (hold the volume knob's power button for about 25 s).

Remove: `uninstall-app.bat`, then restart iDrive.

### Measured on the F30 (see `docs/F30-NOTES.md`)

- Only the **120 × 72 picture** (HUDTerminal 82/00, handles 5/6) shows on the windscreen, and the visible part is a
  **trapezoid** (about x 16..90 at the top, 2..100 at the bottom). There is no 82/02 instance on this car.
- The same picture measures **176 × 126** while the HUD shows M View: the cluster then shows it on its own screen.
- A second set of surfaces (frame 16, texts 17/18, pictures 19/20, 250 × 116) exists at times; where it shows is not
  known yet.
- Cluster text surfaces: 2 (big line above the km/h, ~15–20 characters), 3 (a few characters), 4 (2 characters);
  ASCII only.
- Research notes on the cluster, its coding and MOST: `docs/RESEARCH-KOMBI.md`.
- Tyres: `05.00 C02` and `05.00 C09` answer 4 × u16 (FL FR RL RR), `FFFE` = no value yet. C09 = temperature
  (raw − 40 °C, as on the A90). C02 is assumed to be pressure in bar × 100 – **still to be confirmed against the
  iDrive tyre screen right after a drive** (scale set with `sport.sh set tyrescale <div> <warn>`).
- Colours: at night the palette changes (white 6 → orange, "black" 7 may show light), so the app redraws the whole
  picture on a gear change instead of masking with black.

### Build from source (Linux/Mac)

```
./build.sh          # clang + ld.lld, no QNX SDK needed; also runs the tests on the computer
cp out/libshiftlight.so kit/files/hudsport-worker.so
cp out/plugin/* kit/files/ ; cp headunit/sport.sh kit/files/
```

### Licence

MIT, except `src/slplugin.cpp` (PolyForm Noncommercial 1.0.0) – details in `NOTICE`.

### Simulator (no car needed)

`sim/` runs the real worker on a computer against a model of the F30's cluster (sizes and answers as measured in the
car): the HUD picture (120 × 72), M View (the picture moves to the cluster's screen, 176 × 126), the cluster losing its
surfaces (Error 05), night, the BMW navigation taking the HUD, the HUD switched off, the second layout
(16/19/20) and a bigger HUD picture (208 × 149, `HUD_AUFLOESUNG` aufloesung_1: shown whole, cut or shrunk). With
`SIM_CAR=1` it also plays the car (revs, gear, mode) for `SL_MODE=service`, the app as it runs in iDrive.

```
sim/build.sh
SIM_ROOT=/tmp/simroot SIM_OUT=/tmp/sim.txt SIM_SCRIPT="0:hud,10:mview,20:gone,24:hud,32:big" \
  SL_MODE=sport SL_DEMO=1 SL_SECONDS=42 out/hudsim < /dev/null
python3 sim/render_sim.py /tmp/sim.txt sim.gif [photo-of-the-cluster.jpg]
```
