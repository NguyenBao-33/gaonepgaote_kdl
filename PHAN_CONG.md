# PHÂN CÔNG CÔNG VIỆC — NHÓM 36

## 1. Thông tin chung
- **Môn học:** MTH10605 — Python cho Khoa học Dữ liệu
- **Lớp:** 24KDL — HK1 2026–2027
- **Nhóm:** Nhóm 36
- **Đề tài:** Biến động giá lương thực toàn cầu 2018–2025 và gánh nặng chi trả theo nhóm thu nhập

---

## 2. Bảng phân công chi tiết

| STT | Họ và tên | MSSV | GitHub | Vai trò & Công việc phụ trách chính | Tệp / Mô-đun chính | Mức đóng góp |
| :-: | :--- | :---: | :--- | :--- | :--- | :-: |
| 1 | Nguyễn Nguyên Bảo | 24280050 | `@Baobanh` | Thiết lập cấu trúc dự án (`src-layout`), cấu hình tập trung, lớp cơ sở & ngoại lệ, nạp dữ liệu WFP & World Bank API, khung CLI điều phối | `cau_hinh.yaml`, `chay.py`, `src/gia_luong_thuc/cau_hinh.py`, `lop_co_so.py`, `nap.py`, `tests/test_nap.py` | 25% |
| 2 | Kiều Tuấn Đạt | 24280009 | `@ktdat06` | Xử lý dữ liệu khuyết tật, chuẩn hóa đơn vị về `usdprice_kg`, gom tên mặt hàng, khử trùng bản ghi, thống kê làm sạch và kiểm thử làm sạch | `src/gia_luong_thuc/lam_sach.py`, `tests/test_lam_sach.py` | 25% |
| 3 | Hồ Gia Bảo | 24280007 | `@hogiabaoacc` | Hợp nhất 2 nguồn dữ liệu, tính chỉ số ngày thu nhập vector hóa, xuất bảng CSV (`b1`–`b4`), trực quan hóa `H1`–`H4`, tổng hợp báo cáo | `src/gia_luong_thuc/phan_tich.py`, `bieu_do.py`, `tests/test_phan_tich.py`, `tests/test_bieu_do.py`, `tai_lieu/BAO_CAO.pdf` | 25% |
| 4 | Mai Thành Vinh **(Nhóm trưởng)** | 24280004 | `@pandaruss14` | Phân tích xu hướng & biện luận kết quả, rà soát kiểm thử tích hợp (78 ca `pytest`), tái lập môi trường chạy toàn pipeline và hoàn thiện slide/tài liệu | `tests/`, `README.md`, `requirements.txt`, `SLIDE.pdf` | 25% |

> **Tổng mức đóng góp:** 100%

---

## 3. Phân công hoàn thiện sản phẩm nộp & Thuyết trình

| Hạng mục | Người phụ trách chính | Người rà soát | Trạng thái |
| :--- | :--- | :--- | :---: |
| Mã nguồn & kiểm thử (`pytest`: 78/78 PASSED) | Cả nhóm | Nguyễn Nguyên Bảo, Mai Thành Vinh | Hoàn thành |
| Chạy tái lập toàn pipeline (`chay.py --giai-doan tat-ca`) | Hồ Gia Bảo, Mai Thành Vinh | Nguyễn Nguyên Bảo | Hoàn thành |
| Báo cáo cuối kỳ (`BAO_CAO.pdf`) | Hồ Gia Bảo | Cả nhóm | Hoàn thành |
| Slide bảo vệ (`SLIDE.pdf`) | Mai Thành Vinh | Cả nhóm | Hoàn thành |

---

## 4. Minh chứng đóng góp & Cam kết
- Toàn bộ lịch sử đóng góp mã nguồn của các thành viên được lưu công khai trên lịch sử commit của kho lưu trữ GitHub.
- Các thành viên đã thống nhất tỷ lệ đóng góp trên và cam kết chịu trách nhiệm về phần công việc được giao.