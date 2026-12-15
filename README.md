# Auto Thổi Kèn - Delta Force

*Siêu Nhân Hồng Luôn Giúp Đỡ Bạn.*

Tool tự thổi kèn harmonica trong game Delta Force: chọn bài, vào game mở kèn, bấm **F9**.
Có sẵn 35 bài (nhạc Việt và quốc tế), thêm bài mới chỉ cần chép file vào thư mục.

![Màn hình chính](docs/man-hinh-chinh.png)

---

## ⚠️ ĐỌC TRƯỚC KHI DÙNG: CÓ THỂ BỊ KHÓA TÀI KHOẢN

- Tool hoạt động bằng cách **gửi phím và chuột giả lập** vào game. Đây là macro.
- Delta Force dùng anti-cheat ACE và điều khoản của game **cấm macro**. Tài khoản của bạn
  **vẫn có thể bị cảnh cáo, khóa tạm thời hoặc khóa vĩnh viễn** khi dùng tool này.
- Tool **không có** và **sẽ không có** bất kỳ cơ chế nào để né anti-cheat.
- **Dùng tool đồng nghĩa với việc bạn chấp nhận rủi ro này.**
- **Tác giả không chịu trách nhiệm** cho bất kỳ vấn đề nào xảy ra với tài khoản, máy tính hay dữ liệu
  của bạn khi sử dụng tool. Bạn tự chịu hoàn toàn trách nhiệm.

Nếu không chấp nhận các điều trên, đừng dùng tool.

---

## Mục lục

- [Tải và cài đặt](#tải-và-cài-đặt)
- [Cách sử dụng](#cách-sử-dụng)
- [Các nút điều khiển](#các-nút-điều-khiển)
- [Đổi phím tắt](#đổi-phím-tắt)
- [Thêm nhạc](#thêm-nhạc)
- [Xóa nhạc](#xóa-nhạc)
- [Đổi tên, sắp xếp và chia nhóm bài](#đổi-tên-sắp-xếp-và-chia-nhóm-bài)
- [Nguồn tải nhạc](#nguồn-tải-nhạc)
- [Xử lý trục trặc](#xử-lý-trục-trặc)
- [Bảng phím của kèn](#bảng-phím-của-kèn)
- [Nguồn các bài có sẵn](#nguồn-các-bài-có-sẵn)
- [Dành cho người muốn sửa code](#dành-cho-người-muốn-sửa-code)

## Tải và cài đặt

Yêu cầu: Windows 10/11. Không cần cài Python.

1. Vào trang [**Releases**](https://github.com/gentapham/harmonica_deltaforce/releases/latest), tải file
   `AutoThoiKen-DeltaForce.zip` của bản mới nhất.
2. Giải nén ra một thư mục bất kỳ.
3. Mở file `AutoThoiKen-DeltaForce.exe`.

File zip gồm file `.exe` và thư mục `songs` với các bài có sẵn. File `.exe` do GitHub tự build từ
mã nguồn trong repo này. Nút **Code → Download ZIP** chỉ tải mã nguồn, không có file `.exe`.

Lưu ý:

- File `.exe` **phải nằm cùng chỗ với thư mục `songs`**. Đừng kéo riêng file `.exe` ra Desktop;
  nếu muốn mở nhanh thì tạo shortcut.
- Lần đầu mở, Windows SmartScreen có thể hiện cảnh báo vì file không có chữ ký số. Nếu bạn không
  yên tâm, hãy tự đóng gói từ mã nguồn (xem [cuối trang](#dành-cho-người-muốn-sửa-code)).

## Cách sử dụng

1. Mở `AutoThoiKen-DeltaForce.exe`.
2. Bấm chọn một bài trong danh sách **BÀI HÁT**. Khi mở tool, bài đầu tiên đã được chọn sẵn.
3. Vào game, lấy kèn harmonica ra (mở giao diện thổi kèn), đứng yên.
4. Bấm **F9** để thổi. Bấm **F10** để dừng.

Dòng thông báo ngay dưới tiêu đề luôn cho biết tool đang làm gì và bạn cần làm gì tiếp.

![Đang thổi](docs/dang-thoi.png)

Những điều nên biết:

- **Phải bấm F9 khi đang ở trong cửa sổ game.** Nếu bạn bấm F9 lúc đang đứng ở cửa sổ tool, tool sẽ
  không thổi và nhắc bạn chuyển sang game.
- Nút tròn **THỔI** và nút **F9 · Thổi** trong tool cũng dùng được bằng chuột: tool đếm ngược 3 giây
  để bạn kịp bấm sang cửa sổ game.
- Tool **tự dừng và nhả hết phím** khi hết bài, hoặc khi bạn Alt+Tab ra khỏi game.
- Có tiếng bíp cao khi bắt đầu thổi và bíp trầm khi dừng.
- Không giữ W A S D hay bấm chuột trong lúc tool đang thổi.
- Nên thử ở phòng tập hoặc phòng tùy chỉnh trước.

## Các nút điều khiển

| Nút | Tác dụng |
|---|---|
| Nút tròn **THỔI / DỪNG** | Thổi bài đang chọn (đếm ngược 3 giây), bấm lần nữa để dừng. Vòng hồng quanh nút là tiến độ bài. |
| **Tốc độ** | Kéo để thổi chậm hơn hoặc nhanh hơn, từ x0.50 đến x1.50. Bài nhanh quá bị hụt nốt thì kéo xuống. |
| **Trễ chuột** | Số mili giây tool giữ chuột trước khi bấm phím nốt (mặc định 30). Nốt cao, nốt trầm hay nốt thăng bị sai thì tăng lên 50–80. |
| **Lặp lại bài** | Bật thì hết bài tool thổi lại từ đầu cho tới khi bạn bấm dừng. |
| **Track ‹ ›** | Chỉ hiện với file MIDI có nhiều track. Dùng để chọn track chứa giai điệu. |
| **F9 · Thổi**, **F10 · Dừng** | Hiện phím tắt đang dùng, bấm bằng chuột cũng được. |
| **⚙** | Đổi phím tắt. |
| **Mở thư mục** | Mở thư mục `songs` chứa các bài hát. |
| **Làm mới** | Đọc lại thư mục `songs` sau khi bạn thêm, xóa hay sắp xếp bài. |

## Đổi phím tắt

Không thích F9 / F10 thì đổi sang phím khác:

1. Bấm nút **⚙** ở góc dưới bên phải.
2. Bấm phím bạn muốn dùng để **Thổi**.
3. Bấm phím bạn muốn dùng để **Dừng**.

![Đổi phím](docs/doi-phim.png)

- Bấm **Esc** để hủy giữa chừng.
- Không chọn được các phím `Z X C V B N M ,` vì game dùng chúng để thổi nốt.
- Phím Thổi và phím Dừng phải khác nhau.
- Chỉ nhận phím đơn, không nhận tổ hợp như Ctrl+F9.
- Phím đã chọn được lưu vào file `settings.json` cạnh file `.exe`. Xóa file này để quay về F9 / F10.

## Thêm nhạc

1. Bấm **Mở thư mục** trong tool (hoặc tự mở thư mục `songs`).
2. Chép file bài hát vào đó. Đặt tên file tùy ý, có dấu tiếng Việt cũng được; tên file chính là
   tên hiện trong tool.
3. Bấm **Làm mới**. Bài mới hiện ở cuối danh sách, trong nhóm **Bài mới thêm**.

Tool đọc được các loại file sau:

| Đuôi file | Là gì | Ghi chú |
|---|---|---|
| `.mid`, `.midi` | File MIDI | Kèn chỉ thổi được một nốt một lúc, nên MIDI chỉ có một bè giai điệu là tốt nhất. File nhiều track thì chọn track bằng nút **Track ‹ ›**. |
| `.harm` | Bài của trang [df-harmonica-tiles](https://df-harmonica-tiles.vercel.app) | Chính xác nhất vì được soạn riêng cho kèn Delta Force. |
| `.txt`, `.json`, `.skysheet` | Sheet nhạc của game Sky | Sheet Sky thường có hợp âm và bè đệm. Tool lấy nốt cao nhất mỗi thời điểm làm giai điệu, nên có bài sẽ lẫn vài nốt đệm. |

Tool tự dời cả bài lên hoặc xuống quãng tám sao cho vừa âm vực của kèn và ít phải giữ chuột nhất.

**Bài nghe không hay thì làm gì?** Thử bản khác của cùng bài đó (mỗi bài thường có nhiều người soạn),
ưu tiên bản chỉ có giai điệu, ít hợp âm. Với MIDI nhiều track, thử đổi track.

## Xóa nhạc

1. Bấm **Mở thư mục**.
2. Xóa file của bài bạn không muốn nữa.
3. Bấm **Làm mới**.

Không cần sửa gì thêm: tên bài còn sót trong file thứ tự sẽ được tool tự bỏ qua.

## Đổi tên, sắp xếp và chia nhóm bài

**Đổi tên bài:** đổi tên file trong thư mục `songs`, rồi sửa đúng tên đó trong file thứ tự (nếu không
sửa, bài sẽ nhảy xuống nhóm **Bài mới thêm**).

**Sắp xếp và chia nhóm:** mở file `songs/_Thứ tự bài hát.ini` bằng Notepad. File trông như sau:

```ini
[Ưu tiên]
Quốc Ca Việt Nam
TAKEDISKRUSH (Bản Nhanh)

[Sơn Tùng M-TP]
Lạc Trôi - Sơn Tùng M-TP
Nơi Này Có Anh - Sơn Tùng M-TP
```

- Dòng `[Tên nhóm]` mở đầu một nhóm. Thêm, xóa, đổi tên nhóm tùy ý.
- Mỗi dòng dưới đó là tên một bài, **giống tên file nhưng không có đuôi** (`.txt`, `.mid`…).
- Thứ tự các dòng trong file là thứ tự hiện trong tool.
- Bài có trong thư mục nhưng chưa ghi trong file sẽ hiện ở cuối, trong nhóm **Bài mới thêm**.
- Dòng bắt đầu bằng `;` là ghi chú, tool bỏ qua.
- Lưu file bằng mã **UTF-8** (Notepad mặc định đã là UTF-8), rồi bấm **Làm mới** trong tool.

## Nguồn tải nhạc

| Nguồn | Loại file | Cách lấy |
|---|---|---|
| [df-harmonica-tiles](https://df-harmonica-tiles.vercel.app) | `.harm` | Trang web dành riêng cho kèn Delta Force. Có thư viện bài mẫu, và có thể tạo bài mới từ file MIDI hoặc tự gõ nốt rồi xuất ra `.harm`. |
| [Sky1984-Sheets-Collection](https://github.com/Ai-Vonie/Sky1984-Sheets-Collection) | `.txt` | Kho hơn 16.000 sheet nhạc của game Sky, có nhiều bài Việt, Âu Mỹ, Hàn, Trung, nhạc phim, nhạc game. Vào thư mục `Songs`, tìm theo chữ cái đầu của tên bài, mở file rồi bấm nút **Download raw file**. |
| Sky Music Nightly, Sky Studio | `.json`, `.txt`, `.skysheet` | Các app soạn nhạc cho game Sky. Bài bạn tự soạn hoặc được chia sẻ trong cộng đồng Sky đều dùng được. |
| Các trang chia sẻ MIDI (BitMidi, MuseScore, Online Sequencer…) | `.mid` | Tìm tên bài kèm chữ "midi". Chọn bản chỉ có giai điệu (melody) hoặc bản piano đơn giản; bản phối đầy đủ nhiều nhạc cụ thường nghe không ra bài. |
| Tự soạn | `.mid` | Dùng MuseScore, FL Studio, Online Sequencer… gõ lại giai điệu một bè rồi xuất MIDI. |

Mẹo chọn bài cho kèn nghe hay:

- Chọn bài có giai điệu rõ, tiết tấu vừa phải. Bài rap hoặc bài quá nhanh thường hụt nốt.
- Chọn bản ít hợp âm. Kèn chỉ thổi được một nốt một lúc.
- Bài ít nốt thăng/giáng sẽ ổn định hơn, vì nốt thăng phải giữ thêm chuột giữa.

Chỉ tải file từ nguồn bạn tin tưởng. File nhạc là file dữ liệu (không phải chương trình), nhưng
đừng tải các file `.exe` "auto thổi kèn" không rõ nguồn gốc.

## Xử lý trục trặc

| Hiện tượng | Cách xử lý |
|---|---|
| Bấm F9 mà game không thổi | Bấm dòng **"Game không nhận phím? Mở bằng quyền Admin"** ở góc dưới tool. Để game ở chế độ cửa sổ hoặc cửa sổ không viền. Tắt Unikey / EVKey hoặc chuyển sang gõ tiếng Anh. |
| Không biết game có nhận phím không | Thử bài ngắn trước, ví dụ `Twinkle Twinkle Little Star`. |
| Hụt nốt, sai nốt cao / trầm / thăng | Tăng **Trễ chuột** lên 50–80. |
| Bài quá nhanh, nốt dính vào nhau | Kéo **Tốc độ** xuống. |
| Thổi được một lúc rồi tự dừng | Tool tự dừng khi cửa sổ game không còn ở phía trước (có thông báo, cửa sổ khác bật lên, bạn Alt+Tab). Bấm F9 để thổi lại. |
| Tool báo "Không đọc được bài này" | File hỏng hoặc không đúng định dạng. Thử bản khác của bài đó. |
| Bài mới chép vào không hiện | Bấm **Làm mới**. Kiểm tra đuôi file có nằm trong bảng ở mục [Thêm nhạc](#thêm-nhạc) không. |
| Nghe lẫn nốt lạ | Bản đó có nhiều hợp âm / bè đệm. Thử bản khác, hoặc đổi track với file MIDI. |

## Bảng phím của kèn

Tool bấm đúng các phím mà game quy định cho kèn:

| Nốt | Phím |
|---|---|
| đô rê mi fa sol la si đô' | `Z X C V B N M ,` |
| Xuống một quãng tám (Cúi xuống) | giữ chuột trái |
| Thăng nửa cung (Nửa cung) | giữ chuột giữa |
| Lên một quãng tám (Ngẩng lên) | giữ chuột phải |

Âm vực của kèn: C3 đến C#6. Nốt nằm ngoài âm vực được gấp quãng tám vào trong.

## Nguồn các bài có sẵn

Các bài có sẵn là bản ký âm giai điệu do cộng đồng soạn và chia sẻ công khai. **Bản quyền tác phẩm
thuộc về tác giả và đơn vị sở hữu; quyền với từng bản soạn thuộc về người soạn.** Nếu bạn là chủ sở hữu
và muốn gỡ bài nào, hãy mở một issue.

- `TAKEDISKRUSH (Bản Nhanh)`, `Quốc Ca Việt Nam`, `Sao Mình Chưa Nắm Tay Nhau`,
  `Bài Ca Đau Khổ Của Kẻ Cô Đơn`: bài mẫu của
  [nienlequang/df-harmonica-tiles](https://github.com/nienlequang/df-harmonica-tiles).
- `TAKEDISKRUSH (Bản Chậm, Đầy Đủ)`, `Chuột Xin Ăn (Bản Ngắn)`: chuyển từ dữ liệu của
  [huuhoa43/Delta-Force-Harmonica-Auto-Player](https://github.com/huuhoa43/Delta-Force-Harmonica-Auto-Player).
- Các bài đuôi `.txt`: sheet Sky từ
  [Ai-Vonie/Sky1984-Sheets-Collection](https://github.com/Ai-Vonie/Sky1984-Sheets-Collection), giữ nguyên file gốc.
- `Twinkle Twinkle Little Star (Thiếu Nhi)`: tự tạo.

## Dành cho người muốn sửa code

Cần Python 3.10 trở lên trên Windows.

| File | Nội dung |
|---|---|
| `harmonica.py` | Phần lõi: đọc MIDI / `.harm` / sheet Sky, chọn giai điệu, lập lịch bấm, gửi phím bằng `SendInput`. Chỉ dùng thư viện chuẩn. |
| `app.py` | Giao diện (tkinter + Pillow). |
| `build.py` | Đóng gói thành file `.exe`. |
| `assets/` | Logo và icon. |
| `songs/` | Bài hát và file thứ tự. |
| `docs/` | Ảnh dùng trong hướng dẫn này. |

Chạy từ mã nguồn:

```powershell
pip install pillow
```

```powershell
python app.py
```

Đóng gói lại file `.exe`:

```powershell
pip install pyinstaller pillow
```

```powershell
python build.py
```

Phát hành phiên bản mới: đẩy code lên `main`, rồi tạo và đẩy một tag dạng `v1.2.3`. GitHub Actions
(`.github/workflows/release.yml`) sẽ tự build file `.exe`, đóng gói cùng thư mục `songs` và đăng lên
Releases.

```powershell
git tag v1.2.3
```

```powershell
git push origin v1.2.3
```

Phần lõi cũng chạy riêng được bằng dòng lệnh:

- `python harmonica.py`: chọn bài bằng phím mũi tên rồi thổi.
- `python harmonica.py "songs/Quốc Ca Việt Nam.harm" --dry-run`: chỉ in ra các phím sẽ bấm, không gửi phím.
- `python harmonica.py --help`: xem mọi tùy chọn.
