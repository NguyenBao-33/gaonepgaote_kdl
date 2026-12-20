# Biến động giá lương thực toàn cầu 2018–2025 và gánh nặng chi trả theo nhóm thu nhập

Đồ án cuối kỳ môn MTH10605 – Python cho Khoa học dữ liệu (Khoa Toán–Tin học, ĐHKHTN – ĐHQG-HCM).
Lớp 24KDL, học kỳ 1 năm học 2026–2027. 
Nhóm **Gạo Nếp Gạo Tẻ** (nhóm 36): Nguyễn Nguyên Bảo (24280050), Kiều Tuấn Đạt (24280009), Hồ Gia Bảo (24280007), Mai Thành Vinh (24280004).

## Câu hỏi phân tích

**Câu hỏi chính:** từ 2018 đến 2025, giá lương thực thế giới biến động ra sao, và một người có thu nhập bình quân phải làm việc bao nhiêu ngày để mua 100 kg lương thực ở từng nhóm thu nhập quốc gia?

Câu hỏi được tách thành bốn ý nhỏ:

1. Giá trung vị (USD/kg) tăng bao nhiêu phần trăm trong giai đoạn cú sốc 2020–2023 so với đầu kỳ 2018–2019?
2. Số ngày thu nhập để mua 100 kg lương thực chênh nhau thế nào giữa bốn nhóm thu nhập của World Bank?
3. Mặt hàng nào và quốc gia nào chịu áp lực tăng mạnh nhất (so giai đoạn 2018–2019 với 2023–2025)?
4. Quốc gia có GNI bình quân đầu người cao hơn thì gánh nặng thấp hơn đến mức nào (hệ số tương quan)?

Chỉ số gánh nặng: `ngay_thu_nhap_100kg = (giá USD/kg × 100) ÷ (GNI bình quân đầu người ÷ 365)`.

## Nguồn dữ liệu

| Nguồn | Nội dung | Cách lấy | Thư mục đặt dữ liệu thô |
|---|---|---|---|
| WFP Global Food Prices (HDX) | Giá lương thực theo chợ, mặt hàng, tháng; 8 tệp CSV theo năm 2018–2025 (khoảng 3,27 triệu dòng, 413 MB) | Tập dữ liệu `global-wfp-food-prices` tại <https://data.humdata.org/dataset/global-wfp-food-prices> | `data/raw/WFP_CSV/wfp_food_prices_<năm>.csv` |
| World Bank API | GNI bình quân đầu người (`NY.GNP.PCAP.CD`), GDP bình quân đầu người (`NY.GDP.PCAP.CD`), danh mục quốc gia và nhóm thu nhập | `https://api.worldbank.org/v2/...` (địa chỉ khai báo trong `cau_hinh.yaml`) | `data/raw/API_WORLD_BANK/wb_gni.json`, `wb_gdp.json`, `wb_country.json` |

Dữ liệu thô không đưa lên Git. Chương trình dùng lại tệp đã có trong `data/raw/` và chỉ tải tệp còn thiếu (WFP từ HDX, World Bank từ API rồi lưu thành tệp JSON). Tải tay tám tệp CSV WFP, đặt đúng tên như bảng trên, cũng được.

## Cách chạy

Yêu cầu: Python 3.12 trở lên, Git, còn trống khoảng 2 GB đĩa.

**Windows (PowerShell):**

```powershell
git clone https://github.com/NguyenBao-33/gaonepgaote_kdl.git
cd gaonepgaote_kdl
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python chay.py --giai-doan tat-ca
```

**Linux / macOS:**

```bash
git clone https://github.com/NguyenBao-33/gaonepgaote_kdl.git
cd gaonepgaote_kdl
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python chay.py --giai-doan tat-ca
```

Hoặc chạy một lệnh duy nhất (Linux, macOS hoặc Git Bash trên Windows): `bash run.sh` (tự tạo `.venv`, cài thư viện rồi chạy toàn bộ quy trình).

Nếu muốn tự đặt dữ liệu thô: tải tám tệp CSV WFP 2018–2025 từ đường dẫn ở mục *Nguồn dữ liệu*, đổi tên thành `wfp_food_prices_<năm>.csv` và chép vào `data/raw/WFP_CSV/` trước khi chạy lệnh cuối.

Chạy từng giai đoạn (tùy chọn `--giai-doan`):

| Giá trị | Việc làm | Đầu ra |
|---|---|---|
| `nap` | Nạp WFP và World Bank | (chỉ nạp vào bộ nhớ, kiểm tra tệp thô) |
| `lam-sach` | Nạp rồi làm sạch hai nguồn | `data/processed/wfp_cleaned.csv`, `data/processed/worldbank_cleaned.csv` |
| `phan-tich` | Đọc dữ liệu sạch, ghép hai nguồn, xuất bảng | `ket_qua/bang/b1…b4*.csv` |
| `bieu-do` | Đọc dữ liệu sạch, vẽ biểu đồ | `ket_qua/hinh/h1…h4*.png` |
| `tat-ca` (mặc định) | Chạy cả bốn giai đoạn và ghi tóm tắt | thêm `ket_qua/tom_tat.json`, `ket_qua/nhat_ky.log` |

Hai giai đoạn `phan-tich` và `bieu-do` cần chạy `lam-sach` hoặc `tat-ca` ít nhất một lần trước đó. Tùy chọn `--cau-hinh <đường dẫn>` cho phép dùng tệp YAML khác (mặc định `cau_hinh.yaml`).

Chạy kiểm thử:

```bash
python -m pytest
```

Hiện có 78 ca kiểm thử, tất cả đều qua (`test_nap.py` 10 ca, `test_lam_sach.py` 49 ca, `test_phan_tich.py` 17 ca, `test_bieu_do.py` 2 ca), chạy hoàn toàn ngoại tuyến trong khoảng 5 giây.

Tái lập: lệnh `python chay.py --giai-doan tat-ca` dùng `seed = 42`, hoàn tất trong 193,44 giây (khoảng 3 phút 13 giây, dưới giới hạn 5 phút) trên Python 3.14.3; chạy hai lần cho kết quả giống hệt nhau. Nhật ký chi tiết nằm ở `ket_qua/nhat_ky.log`.

## Cấu trúc thư mục

```text
gaonepgaote_kdl/
├── README.md                # bản mô tả dự án
├── PHAN_CONG.md             # phân công từng thành viên
├── chay.py                  # điểm vào duy nhất (argparse, nhật ký)
├── cau_hinh.yaml            # toàn bộ tham số và quy tắc làm sạch
├── requirements.txt         # thư viện, ghim phiên bản
├── run.sh                   # tạo .venv, cài thư viện, chạy toàn bộ
├── pytest.ini
├── .gitignore
├── data/
│   ├── raw/                 # dữ liệu thô
│   │   ├── WFP_CSV/
│   │   └── API_WORLD_BANK/
│   └── processed/           # dữ liệu sạch do chương trình ghi (không đưa lên Git)
├── src/gia_luong_thuc/
│   ├── __init__.py          # xuất hàm công khai
│   ├── lop_co_so.py         # lớp trừu tượng và các lớp lỗi
│   ├── cau_hinh.py          # đọc cau_hinh.yaml
│   ├── nap.py               # nạp WFP và World Bank
│   ├── lam_sach.py          # làm sạch hai nguồn, ghi data/processed/
│   ├── phan_tich.py         # ghép hai nguồn, tính chỉ số, xuất b1–b4 và tom_tat.json
│   └── bieu_do.py           # bốn biểu đồ h1–h4
├── tests/                   # kiểm thử pytest và dữ liệu mẫu (tests/data/)
│   ├── data/                # tệp mẫu nhỏ dùng cho kiểm thử
│   ├── test_nap.py
│   ├── test_lam_sach.py
│   ├── test_phan_tich.py
│   └── test_bieu_do.py
├── tai_lieu/
│   ├── BAO_CAO.pdf
│   ├── SLIDE.pdf
│   └── tu_dien_du_lieu.md   # từ điển dữ liệu của hai bảng sạch
├── notebooks/
│   └── 1.0-khao-sat-ban-dau.ipynb   # khảo sát ban đầu
└── ket_qua/                 # sinh ra khi chạy (không đưa lên Git)
    ├── bang/                # b1_…, b2_…, b3_…, b4_….csv
    ├── hinh/                # h1_…, h2_…, h3_…, h4_….png
    ├── tom_tat.json
    └── nhat_ky.log
```

## Danh sách lớp

| Tên lớp | Tệp | Trách nhiệm |
|---|---|---|
| `LoiDuAnError` | `lop_co_so.py` | Lớp lỗi gốc của dự án; ba lớp lỗi dưới đây kế thừa từ nó. |
| `ThieuCotError` | `lop_co_so.py` | Báo lỗi khi bảng dữ liệu thiếu cột bắt buộc. |
| `LoiDuLieuError` | `lop_co_so.py` | Báo lỗi khi dữ liệu rỗng, sai định dạng hoặc cấu hình thiếu khối cần thiết. |
| `LoiApiError` | `lop_co_so.py` | Báo lỗi khi không kết nối được HDX hoặc World Bank, hay phản hồi sai cấu trúc. |
| `BoNapDuLieu` | `lop_co_so.py` | Lớp trừu tượng (ABC) quy định giao diện `nap()` cho mọi nguồn dữ liệu. |
| `CauHinhDuAn` | `cau_hinh.py` | Đọc `cau_hinh.yaml` và cung cấp đường dẫn, danh sách năm, địa chỉ nguồn cho các lớp khác. |
| `NapCsvWfp` | `nap.py` | Nạp tám tệp CSV WFP theo năm, tải từ HDX tệp nào còn thiếu rồi gộp thành một bảng. |
| `NapApiWorldBank` | `nap.py` | Gọi API World Bank (có phân trang), lưu và đọc lại bản JSON trong `data/raw/API_WORLD_BANK/`. |
| `BoLamSachGiaLuongThuc` | `lam_sach.py` | Đưa bảng giá WFP thô về bảng sạch có giá USD/kg theo quy tắc trong khối `lam_sach` của cấu hình, kèm thống kê số ô/dòng đã xử lý. |
| `BoLamSachWorldBank` | `lam_sach.py` | Ghép danh mục quốc gia, GNI và GDP của World Bank thành một bảng sạch theo (quốc gia, năm), bỏ mã tổng hợp khu vực. |
| `BoPhanTichChiTra` | `phan_tich.py` | Ghép giá WFP với GNI, tính số ngày thu nhập, tổng hợp thống kê và chỉ số trả lời câu hỏi. |
| `BoVeBieuDo` | `bieu_do.py` | Vẽ bốn biểu đồ h1–h4 và lưu thành tệp PNG. |

## Quyết định làm sạch dữ liệu

Bảng WFP thô có 3.266.967 dòng, sau làm sạch còn 2.619.248 dòng. Bảng World Bank sạch có 1.736 dòng (quốc gia × năm). Mọi ngưỡng và quy tắc nằm trong khối `lam_sach` của `cau_hinh.yaml`, sửa không cần mở tệp `.py`. Giải thích từng cột xem `tai_lieu/tu_dien_du_lieu.md`.

Giá và số ngày thu nhập đều lệch phải mạnh (vài quốc gia có giá hoặc gánh nặng rất cao), nên toàn bộ thống kê dùng trung vị, IQR và tỷ số P90/P10 thay cho trung bình cộng. Số ô sai kiểu bằng 0 vì tệp thô WFP 2018–2025 đã đúng định dạng ngày và số sau khi bỏ dòng tiêu đề HXL; mã nguồn vẫn kiểm tra và bắt lỗi kiểu sai, được kiểm thử trên tập mẫu `tests/data/wfp_mau.csv`.

| Khuyết tật gặp phải | Cách xử lý | Lý do chọn cách đó |
|---|---|---|
| Mã quốc gia thực ra là nhóm tổng hợp khu vực (ví dụ `WLD`, `HIC`, `LMY`) | Loại cả dòng (danh sách `ma_tong_hop`) | Không phải một nước, nếu giữ sẽ ghép sai GNI và đếm trùng |
| Nhóm hàng `non-food` (nhiên liệu, tiền công, tỷ giá…) | Loại cả dòng | Đề tài chỉ xét lương thực |
| Có cả giá bán lẻ và giá bán buôn | Chỉ giữ `Retail` | Gánh nặng chi trả là giá người tiêu dùng phải trả |
| Ngày sai định dạng, `usdprice` thiếu, bằng hoặc nhỏ hơn 0, hoặc sai kiểu | Bỏ dòng; tổng số ô thiếu ở các cột được kiểm là 37.233 | Dòng không có ngày hoặc giá USD hợp lệ thì không dùng được để tính |
| Tên tỉnh/huyện (`admin1`, `admin2`) thiếu | Điền nhãn `khong_ro`, giữ dòng | Địa danh không tham gia công thức gánh nặng nên không đáng đánh đổi dòng giá |
| Giá USD hỏng theo cặp (quốc gia, tiền tệ): ZWE–ZWL lệch khoảng 1000 lần; SOM–SOS quy theo tỷ giá cố định 575 SOS/USD nên ra 14–29 USD/kg; MWI–SOS có 54 dòng ghi nhầm tiền tệ | Loại các dòng thuộc những cặp này (`tien_te_loi`) | Giá phi thực tế làm méo trung vị và chỉ số gánh nặng của cả nhóm thu nhập |
| Cùng một mặt hàng có nhiều tên biến thể (`Rice (low quality)`, `Maize (white)`…) | Gộp bằng regex về `Rice`, `Maize`, `Beans`, `Sorghum`, `Wheat`, `Wheat flour`; không gộp thóc, bột, đậu tươi | Gộp để thống kê theo mặt hàng; giữ riêng loại khác bản chất vì giá khác hẳn. Có 624.506 ô được chuẩn hóa danh mục |
| Đơn vị đo lẫn lộn: `G`, `KG`, `MT`, `LB`, `50 KG`, `500 G`, `L`, `GAL`… | Tách hệ số bằng regex và quy đổi về USD/kg; lít đổi sang kg chỉ khi có khối lượng riêng khai báo (`Oil` 0,92, `Milk` 1,03); đơn vị không quy đổi được thì bỏ dòng | Chỉ so sánh được giá giữa các nước khi cùng đơn vị; không bịa khối lượng riêng cho hàng chưa khai báo |
| Bản ghi trùng theo khóa nghiệp vụ (`countryiso3, date, market_id, commodity_id, pricetype, unit`) | Giữ một dòng, ưu tiên `priceflag` theo thứ tự `actual`, `actual,aggregate`, `aggregate`; loại 187 dòng | Giá quan sát thực được ưu tiên hơn giá ước lượng gộp; mỗi khóa chỉ được tính một lần |
| World Bank: GNI hoặc GDP thiếu (138/1.736 ô GNI, 83/1.736 ô GDP) | Để trống, không điền thay giữa hai chỉ số | GDP và GNI là hai khái niệm khác nhau; điền thay sẽ làm sai chỉ số gánh nặng |
| World Bank: mã khu vực tổng hợp (`region.id = NA`) | Loại | Chỉ giữ quốc gia để khớp với bảng giá WFP |

## Kết quả chính

Các con số dưới đây trùng với khóa `ket_qua` trong `ket_qua/tom_tat.json`.

- **Giá tăng:** giá trung vị tăng từ 0,86 USD/kg (2018–2019) lên 1,16 USD/kg (2020–2023), tức **+34,88%**.
- **Gánh nặng theo nhóm thu nhập** (số ngày thu nhập để mua 100 kg, trung vị):

  | Nhóm thu nhập | Số ngày |
  |---|---|
  | Thu nhập thấp (Low income) | 49,54 |
  | Thu nhập trung bình thấp (Lower middle income) | 18,99 |
  | Thu nhập trung bình cao (Upper middle income) | 14,05 |
  | Thu nhập cao (High income) | 2,66 |

  Nhóm thu nhập thấp phải bỏ ra gấp **3,53 lần** số ngày của nhóm thu nhập trung bình cao, và gấp hơn 18 lần nhóm thu nhập cao. Lưu ý cỡ mẫu nhóm thu nhập cao rất nhỏ: trong WFP chỉ có 2 nước là Nhật Bản và Panama.
- **Giữ lại sau làm sạch:** 2.619.248 / 3.266.967 dòng (80,17%), phủ 83 quốc gia hợp lệ.
- **Bất bình đẳng trong toàn mẫu:** tỷ số P90/P10 của số ngày thu nhập là **14,68**.
- **Tương quan:** hệ số tương quan giữa GNI bình quân (trung vị theo quốc gia) và số ngày thu nhập là **−0,3612** trên 83 quốc gia có đủ số liệu: nước giàu hơn có xu hướng gánh nặng thấp hơn, nhưng mối liên hệ chỉ ở mức yếu đến vừa.
- **Áp lực lớn nhất** (chênh lệch trung vị số ngày thu nhập giữa 2018–2019 và 2023–2025): mặt hàng tăng mạnh nhất là `Fish (lates,dry,local)` (+1.303,05 ngày); quốc gia tăng mạnh nhất là Sudan (`SDN`, +187,33 ngày). Mười quốc gia dẫn đầu mức tăng gánh nặng (2018–2019 so với 2023–2025): Sudan (+187,3), Iran (+89,8), Malawi (+62,4), Haiti (+45,5), Burundi (+44,9), Afghanistan (+43,8), Lebanon (+26,4), Zambia (+23,2), Gambia (+19,3), Chad (+17,3 ngày).

Bảng kết quả: `ket_qua/bang/b1_xu_huong_gia_theo_quy.csv`, `b2_ganh_nang_theo_nhom_thu_nhap.csv`, `b3_bien_dong_theo_quoc_gia.csv`, `b4_chuoi_thang_va_mua_vu.csv`.
Biểu đồ trong `ket_qua/hinh/`: `h1_xu_huong_gia_luong_thuc_2018_2025.png` (xu hướng giá), `h2_ganh_nang_ngay_thu_nhap_theo_nhom.png` (gánh nặng theo nhóm), `h3_bien_dong_ganh_nang_theo_quoc_gia.png` (biến động theo quốc gia), `h4_tuong_quan_gni_va_ganh_nang.png` (tương quan GNI và gánh nặng).

## Môi trường

- Hệ điều hành: Windows (PowerShell); Python 3.14.3.
- Đã chạy kiểm thử thêm trên Ubuntu 24.04 với Python 3.12.3: 78 ca kiểm thử đều qua.
- Thư viện (ghim trong `requirements.txt`): pandas 3.1.2, numpy 2.5.5, matplotlib 3.11.2, PyYAML 6.0.4, requests 2.34.2, pytest 9.2.0, ipykernel 7.4.0.
- Bộ nhớ: nên có ít nhất 8 GB RAM (bảng sau ghép có hơn 2,6 triệu dòng).
