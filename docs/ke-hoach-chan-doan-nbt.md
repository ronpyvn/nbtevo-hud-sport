# Kế hoạch: công cụ chẩn đoán và dịch vụ chạy trên đầu NBT EVO (F30 N20)

Ngày lập: 15/12/2026. Mục tiêu: đọc/xoá lỗi và làm các dịch vụ chẩn đoán ngay trong iDrive, không cần ENET, OBD
hay ISTA khi dùng. ENET + ISTA/Tool32 chỉ dùng **một lần** trên máy tính để lấy đúng byte lệnh của từng dịch vụ.

## 1. Học được gì từ app iD7 (cauliflowermossgrape/idrive7-apps) và các app NBT

| Bài học | Nguồn | Áp dụng cho mình |
| --- | --- | --- |
| Đầu xe là cổng chẩn đoán: gửi UDS tới mọi hộp, đọc lỗi `19 02`, xoá `14 FF FF FF`, đọc dữ liệu `22 <DID>` | iD7 README 4.5 | NBT EVO cũng vậy: HSFZ 6801 tới gateway FEM 0x10 (nbtevo-diag), hoặc đường MOST tunnel (CalgonDD, repo này đã dùng cho DME) |
| Reset CBS = **chép đúng từng byte** lệnh của máy xưởng (họ bắt lệnh từ một lần reset thật trên G20): `22 10 02` hỏi mục nào được reset và lý do chặn, `2E 10 01 01 <id> 64 1F 80 00 0F FF 0F 3F FF 00` reset, `22 10 01` đọc lại | iD7 `apps/service/main.js` | Lấy byte cho từng dịch vụ bằng cách **bắt gói tin** khi chạy ISTA/Tool32 một lần trên chính xe này |
| Chỉ cho reset mục mà cụm đồng hồ tự báo "không bị chặn"; mặc định **tắt** chức năng reset trong cài đặt | iD7 | Mỗi dịch vụ có công tắc bật riêng, mặc định tắt |
| Hai đường kết nối: **đường chỉ đọc** (chỉ cho `22`, `19`, OBD `01/09`; mọi lệnh khác bị chặn trước khi gửi) và đường ghi chỉ mở khi bấm thực hiện | iD7 `kit/runtime/readonly-diag.js` | Bộ lọc tương tự trong worker; đường ghi chỉ gửi được **danh sách byte cố định** của từng dịch vụ |
| "Stop all": một nút dừng mọi việc đang làm với xe trong 200 ms | iD7 `kit/runtime/panic.js` | Nút dừng trong menu, worker kiểm tra trước mỗi lệnh |
| Bấm hai lần trong 5 giây để xác nhận; chỉ báo "Xong" khi đọc lại thấy đúng | iD7, CalgonDD MService | Giống vậy, cho mọi lệnh ghi |
| Mọi lệnh tới xe chạy trong **process riêng**, không bao giờ trong iDrive (iDrive từng bị treo) | CalgonDD (spec 12/12) | Đúng kiến trúc repo này: plugin chỉ là menu, worker làm việc với xe |
| Dùng chung đường chẩn đoán với app khác bằng "lease" (khoá UDP 127.0.0.1:42861) | iDriveDeck, CalgonDD | Bạn đang cài ID6 apps (Bootmod3 Suite): phải xin lease trước mỗi phiên |
| Phiên bản CBS (5/6) đọc từ chính hộp (`22 F1 50`), không đoán theo đời xe | CalgonDD | Áp dụng cho mọi dịch vụ: nhận diện hộp bằng chỉ số SGBD trước khi gửi |

## 2. Hộp điều khiển liên quan trên F30 N20

| Hộp | Địa chỉ | Dùng cho |
| --- | --- | --- |
| FEM (gateway + thân xe, gồm phần FRM đèn) | 0x40 (gateway 0x10) | Lỗi thân xe, gạt mưa, kính, đèn/đoản mạch |
| KOMBI (cụm 6WA của F80 đang lắp) | 0x60 | CBS (bảo dưỡng) |
| DME N20 (MEVD17.2.x) | 0x12 | Lỗi động cơ, đăng ký ắc quy (IBS), reset học lại DME |
| EGS (nếu hộp số tự động ZF 8HP) | 0x18 | Reset học lại hộp số |
| DSC | 0x29 | Lỗi phanh/cân bằng |
| EPS | 0x30 | Thước lái (hiệu chỉnh góc lái) |
| ACSM | 0x01 | Túi khí (chỉ đọc lỗi) |
| KAFAS / camera, radar (nếu có) | khác | Hiệu chỉnh: cần quy trình vật lý |

Địa chỉ chính xác của xe bạn sẽ do Giai đoạn 1 đọc ra (`22 F1 50` tới mọi hộp), không lấy từ bảng này.

## 3. Các giai đoạn

### Giai đoạn 0: nền tảng, chỉ đọc (1 lần thử trên xe)
- Worker mới `nbtdiag-worker` (C, cùng cách build QNX như repo này) với **bộ lọc chỉ đọc** ở tầng gửi.
- Thử cả hai đường: HSFZ nội bộ (gateway 0x10) và MOST tunnel; ghi đường nào trả lời, mất bao lâu.
- Xin lease chẩn đoán trước mỗi phiên để không đụng ID6 apps / Bootmod3.
- Bat `doc-thong-tin-xe.bat`: đọc VIN (`22 F1 90`), danh sách hộp và chỉ số SGBD (`22 F1 50`), điện áp ắc quy.
  Ghi log, không ghi gì vào xe.
- Giả lập: gateway giả trong `sim/` trả lời như xe, để thử mọi luồng trước.
- **Xong khi:** log xe có danh sách hộp thật của F30.

### Giai đoạn 1: đọc lỗi mọi hộp (chỉ đọc)
- Menu iDrive "Chẩn đoán" → danh sách hộp → lỗi của từng hộp: mã, trạng thái (đang có / đã lưu), số lần, km.
- Mô tả lỗi: tạo bảng từ dữ liệu ISTA/PSdZData trên máy bạn (chỉ đọc file, file sinh ra chỉ nằm trên máy/xe bạn,
  **không đưa lên GitHub** vì là dữ liệu của BMW).
- Thêm: trạng thái CBS (`22 10 01`, `22 10 02` từ KOMBI), điện áp ắc quy, trạng thái IBS.
- **Xong khi:** danh sách lỗi trên iDrive khớp với ISTA đọc cùng lúc.

### Giai đoạn 2: xoá lỗi
- `14 FF FF FF` cho **một hộp mỗi lần**, xác nhận hai lần, chỉ khi xe đứng yên; đọc lại và báo lỗi còn lại.
- Không xoá "tất cả hộp một lúc" (iD7 ghi nhận có thể làm hộp khởi động lại, đầu xe reboot).

### Giai đoạn 3: reset bảo dưỡng CBS
- Dùng đúng chuỗi lệnh đã có người chạy thành công (iD7 trên G20, CalgonDD trên F22): đọc phiên bản CBS của hộp,
  hỏi `22 10 02`, reset `2E 10 01 ...`, đọc lại `22 10 01`.
- Trước khi bật trên xe bạn: bắt gói tin một lần reset bằng ISTA trên chính F30 này (Mục 4) và so byte.
- Chỉ các mục KOMBI cho phép; mục bị chặn hiện lý do.

### Giai đoạn 4: từng dịch vụ, mỗi dịch vụ một bản phát hành riêng
Thứ tự theo rủi ro (thấp trước). Mỗi dịch vụ đi đủ các bước của Mục 4.

| # | Dịch vụ | Hộp | Rủi ro | Điều kiện trước khi gửi |
| --- | --- | --- | --- | --- |
| 4a | Vị trí thay gạt mưa | FEM | Thấp | Đứng yên, nắp capo đóng, ignition bật, gạt mưa tắt |
| 4b | Reset bộ đếm đoản mạch / kích hoạt lại nguồn đèn (FRM) | FEM | Thấp | Đứng yên, đèn tắt, đã sửa chỗ chập |
| 4c | Khởi tạo lại lên/xuống kính | FEM | Thấp | Cửa đóng; nhiều xe làm tay được (giữ công tắc), làm tay trước |
| 4d | Đăng ký ắc quy mới (IBS) | DME | Vừa | Đứng yên, tắt máy, ignition bật, điện áp > 12,5 V, nhập đúng loại/dung lượng ắc quy |
| 4e | Reset học lại DME | DME | Vừa | Tắt máy, ignition bật, đứng yên |
| 4f | Reset học lại hộp số (nếu là số tự động) | EGS | Vừa–cao | Đứng yên, P, máy theo yêu cầu quy trình, dầu hộp số nóng đủ |
| 4g | Hiệu chỉnh ghế (nếu ghế điện có nhớ) | ghế | Vừa | Ghế trống |
| 4h | Hiệu chỉnh góc lái / thước lái | EPS/DSC | **Cao** | Xe thẳng, mặt phẳng; làm sai ảnh hưởng an toàn |
| 4i | Hiệu chỉnh camera / radar | KAFAS/radar | **Cao, không làm** | Cần bảng chuẩn và căn chỉnh vật lý: để xưởng |

## 4. Cách lấy và kiểm chứng lệnh cho mỗi dịch vụ (bắt buộc)
1. **Đọc định nghĩa job** trong file SGBD (.prg) của ISTA/EDIABAS trên máy bạn (chỉ đọc; công cụ đọc .prg có trong
   nbtevo-diag). Ghi lại: lệnh UDS, phiên làm việc, có cần SecurityAccess (`27`) không, điều kiện.
2. **Bắt gói tin**: chạy dịch vụ đó **một lần** bằng ISTA hoặc Tool32 qua ENET, laptop ghi lưu lượng HSFZ cổng 6801
   (Wireshark). Lấy đúng chuỗi byte gửi và trả lời.
3. So 1 và 2. Không khớp thì dừng.
4. Đưa chuỗi byte vào **danh sách trắng** của worker (cố định theo chỉ số SGBD của hộp), cùng chuỗi đọc trước/đọc lại.
5. Thử trên giả lập (gateway giả): đủ trường hợp trả lời được, từ chối, im lặng, mất kết nối giữa chừng.
6. Thử trên xe ở chế độ **chạy thử** (dry-run: hiện chính xác byte sẽ gửi, không gửi).
7. Bật thật một lần, xe đứng yên, có sạc ắc quy nếu dịch vụ dài; đọc lại và so với ISTA.

Dịch vụ cần SecurityAccess (`27`) mà không có cách hợp lệ để mở thì **bỏ**, không tìm cách vượt.

## 5. Quy tắc an toàn trong code (cho mọi lệnh ghi)
- Worker riêng; plugin iDrive không bao giờ tự gửi lệnh tới xe.
- Đường chỉ đọc chặn mọi lệnh không phải đọc; đường ghi chỉ gửi được chuỗi có trong danh sách trắng.
- Kiểm tra điều kiện bằng dữ liệu đọc ngay trước khi gửi: tốc độ = 0, số P (nếu có), trạng thái máy, điện áp.
- Gắn với VIN xe bạn (đọc `22 F1 90` khớp mới cho ghi).
- Mỗi dịch vụ có công tắc bật riêng, mặc định tắt; xác nhận hai lần trong 5 giây; nút "Dừng tất cả".
- Gửi một lần, không tự thử lại khi bị từ chối; hiện lý do từ chối (NRC) bằng chữ.
- Chỉ báo "Xong" khi đọc lại xác nhận; mọi lệnh và trả lời ghi vào log để "kiem tra log".
- Xin lease chẩn đoán dùng chung; ID6 apps đang giữ thì chờ, không tranh.

## 6. Việc cần từ bạn
- Hộp số là số sàn hay tự động (ZF 8HP)? Xe có ghế điện nhớ, camera, radar không?
- ISTA và Tool32 trên laptop: dùng để bắt gói tin ở Mục 4 (mỗi dịch vụ một lần).
- Đồng ý để mình đọc file SGBD trong `C:\Data\psdzdata` / thư mục EDIABAS (chỉ đọc, kết quả không lên GitHub).

## 7. Thứ tự làm và dấu mốc
1. Giai đoạn 0 (bat đọc thông tin xe) → bạn chạy, "kiem tra log".
2. Giai đoạn 1 (đọc lỗi trong iDrive) → so với ISTA.
3. Giai đoạn 2 (xoá lỗi từng hộp).
4. Giai đoạn 3 (CBS) sau khi bắt gói tin một lần reset ISTA.
5. Giai đoạn 4: 4a → 4b → 4c → 4d → 4e → 4f…, mỗi mục là một lần phát hành và một lần thử trên xe.
