# Từ điển dữ liệu — bảng giá lương thực WFP (khâu làm sạch)

Nguồn: WFP Global Food Prices Database. Mỗi dòng là giá của một mặt hàng, tại một chợ,
trong một tháng, theo một loại giá. Cột **"Miền giá trị"** ghi những giá trị đã thấy trong
dữ liệu WFP 2018–2025 và quy tắc kiểm tra của mã.

## 1. Cột đầu vào

| Cột | Ý nghĩa | Kiểu sau làm sạch | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| `date` | Ngày ghi nhận giá (thường là ngày 15 của tháng) | datetime | ngày | Định dạng `YYYY-MM-DD`; sai định dạng thì bỏ dòng |
| `countryiso3` | Mã quốc gia ISO 3 chữ cái | chuỗi | — | 3 chữ cái hoa theo WFP; mã tổng hợp khu vực (khai báo trong `ma_tong_hop`) bị loại |
| `admin1` | Đơn vị hành chính cấp 1 (tỉnh/vùng) | chuỗi | — | Tên địa danh; thiếu thì điền `khong_ro`, giữ dòng |
| `admin2` | Đơn vị hành chính cấp 2 (huyện) | chuỗi | — | Như `admin1` |
| `market` | Tên chợ | chuỗi | — | Văn bản tự do |
| `market_id` | Mã chợ của WFP | giữ nguyên kiểu lúc nạp (chuỗi hoặc số nguyên) | — | Mã định danh; thành phần của khóa nghiệp vụ |
| `latitude` | Vĩ độ của chợ | số thực | độ (WGS84) | −90 đến 90 theo WGS84 |
| `longitude` | Kinh độ của chợ | số thực | độ (WGS84) | −180 đến 180 |
| `category` | Nhóm thực phẩm của WFP | chuỗi | — | Ví dụ `cereals and tubers`, `pulses and nuts`, `oil and fats`; `non-food` bị loại |
| `commodity` | Tên mặt hàng, **đã gộp biến thể** (ví dụ `Rice (low quality)` → `Rice`) | chuỗi | — | Theo `chuan_hoa_mat_hang` trong cấu hình |
| `commodity_id` | Mã mặt hàng gốc của WFP, giữ nguyên, phân biệt biến thể | giữ nguyên kiểu lúc nạp (chuỗi hoặc số nguyên) | — | Mã định danh; thành phần của khóa nghiệp vụ |
| `unit` | Quy cách đo mà `price`/`usdprice` áp dụng, **đã viết hoa** | chuỗi | — | Ví dụ `KG`, `50 KG`, `500 G`, `L`; quy cách không quy đổi được thì bỏ dòng |
| `priceflag` | Cờ nguồn gốc giá, **đã viết thường** | chuỗi | — | `actual`, `actual,aggregate`, `aggregate`; khi trùng khóa giữ theo đúng thứ tự này |
| `pricetype` | Loại giá, **đã viết hoa chữ đầu** | chuỗi | — | `Retail` (giữ) hoặc `Wholesale` (loại theo cấu hình `loai_gia_giu`) |
| `currency` | Mã tiền tệ của `price` | chuỗi | ISO 4217 | Ví dụ `AFN`; các cặp trong `tien_te_loi` bị loại |
| `price` | Giá theo `unit`, bằng tiền địa phương | số thực | tiền địa phương/`unit` | Số; sai kiểu thì để trống (không dùng trong tính toán) |
| `usdprice` | Giá theo `unit`, đã quy ra USD | số thực | USD/`unit` | > 0; thiếu, ≤ 0 hoặc sai kiểu thì bỏ dòng |

## 2. Cột do khâu làm sạch thêm vào

| Cột | Ý nghĩa | Kiểu | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| `he_so_kg` | Số kg trong một `unit` (ví dụ `50 KG` → 50; `500 G` → 0,5; `L` → khối lượng riêng của mặt hàng) | số thực | kg/`unit` | > 0 |
| `usdprice_kg` | Giá quy về một kilogam = `usdprice / he_so_kg` | số thực | USD/kg | > 0 |
| `year` | Năm của `date` | số nguyên | năm | Năm của dữ liệu; là khóa ghép với bảng World Bank |

## 3. Quy ước

- Khóa nghiệp vụ phát hiện trùng: `countryiso3, date, market_id, commodity_id, pricetype, unit`.
- Mọi quy tắc trên nằm trong khối `lam_sach` của `cau_hinh.yaml`, sửa ngưỡng hay quy tắc không cần mở tệp `.py`.
- Chất lỏng (`L`, `ML`, `GAL`) chỉ đổi sang kg khi mặt hàng có khối lượng riêng khai báo ở `ty_trong`.

## Bảng World Bank sạch (`lam_sach_world_bank`)

Mỗi dòng là một quốc gia trong một năm. Khóa: `countryiso3`, `year`.

| Cột | Ý nghĩa (nguồn) | Kiểu | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| `countryiso3` | Mã quốc gia (`wb_country.id`) | chuỗi | — | 3 chữ cái hoa |
| `year` | Năm (`du_lieu.cac_nam`) | số nguyên | năm | 2018–2025 |
| `ten_quoc_gia` | Tên nước (`name`) | chuỗi | — | Văn bản |
| `khu_vuc` | Khu vực (`region.value`) | chuỗi | — | Tên khu vực của World Bank, không gồm `Aggregates` |
| `nhom_thu_nhap` | Phân loại tại lúc tải (`incomeLevel.id`) | chuỗi | — | `LIC`, `LMC`, `UMC`, `HIC`, `INX` (chưa phân loại) |
| `gni_per_capita` | GNI bình quân, phương pháp Atlas (`NY.GNP.PCAP.CD`) | số thực | USD hiện hành/người/năm | > 0 hoặc để trống |
| `gdp_per_capita` | GDP bình quân (`NY.GDP.PCAP.CD`) | số thực | USD hiện hành/người/năm | > 0 hoặc để trống; không điền thay GNI |