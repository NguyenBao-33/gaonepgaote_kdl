"""Điểm vào duy nhất (CLI) điều phối toàn bộ quy trình phân tích dự án."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path
import sys
import time
from typing import Any

import pandas as pd

# Thêm thư mục src vào sys.path (chay.py nằm ngay tại thư mục gốc)
THU_MUC_GOC = Path(__file__).resolve().parent
THU_MUC_SRC = THU_MUC_GOC / "src"
if str(THU_MUC_SRC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_SRC))

from gia_luong_thuc.bieu_do import BoVeBieuDo
from gia_luong_thuc.cau_hinh import CauHinhDuAn
from gia_luong_thuc.lam_sach import (
    BoLamSachGiaLuongThuc,
    lam_sach_world_bank,
    luu_du_lieu_sach,
)
from gia_luong_thuc.nap import NapApiWorldBank, NapCsvWfp
from gia_luong_thuc.phan_tich import (
    BoPhanTichChiTra,
    tra_loi_cau_hoi,
    xuat_day_du_bang,
    xuat_tom_tat_json,
)

THU_MUC_RAW = THU_MUC_GOC / "data" / "raw"
THU_MUC_PROCESSED = THU_MUC_GOC / "data" / "processed"
THU_MUC_KET_QUA = THU_MUC_GOC / "ket_qua"

TEN_TEP_WFP_SACH = "wfp_cleaned.csv"
TEN_TEP_WB_SACH = "worldbank_cleaned.csv"

COT_WFP_CAN_DUNG = [
    "countryiso3",
    "date",
    "category",
    "commodity",
    "priceflag",
    "usdprice_kg",
    "year",
]

# Cập nhật đúng tên nhóm và danh sách thành viên trước khi nộp bài
TEN_NHOM_MAC_DINH = "Gạo Nếp Gạo Tẻ"
THANH_VIEN_MAC_DINH: list[str] = [
    "Nguyễn Nguyên Bảo - 24280050",
    "Kiều Tuấn Đạt - 24280009",
    "Hồ Gia Bảo - 24280007",
    "Mai Thành Vinh - 24280004",
]


def cau_hinh_nhat_ky(thu_muc_ket_qua: Path) -> Path:
    """Cấu hình ghi nhật ký ra cả ket_qua/nhat_ky.log và màn hình."""
    thu_muc_ket_qua.mkdir(parents=True, exist_ok=True)
    tep_log = thu_muc_ket_qua / "nhat_ky.log"

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.FileHandler(tep_log, mode="w", encoding="utf-8"),
            logging.StreamHandler(),
        ],
        force=True,
    )
    return tep_log


def chuan_hoa_duong_dan(duong_dan: str | Path) -> str:
    """Chuyển đường dẫn về dạng tương đối có dấu '/' để lưu trong tom_tat.json."""
    return Path(duong_dan).resolve().relative_to(THU_MUC_GOC.resolve()).as_posix()


def chay_giai_doan_nap(cau_hinh: CauHinhDuAn) -> dict[str, pd.DataFrame]:
    """Giai đoạn 1: Nạp dữ liệu WFP và World Bank (gộp từ scripts/tai_du_lieu.py)."""
    THU_MUC_RAW.mkdir(parents=True, exist_ok=True)

    nap_wfp = NapCsvWfp(cau_hinh)
    nap_api = NapApiWorldBank(cau_hinh)

    logging.info("[1/4] Đang nạp dữ liệu WFP...")
    du_lieu_wfp = nap_wfp.nap()

    logging.info("[1/4] Đang nạp dữ liệu World Bank (GNI, GDP, Quốc gia)...")
    du_lieu_gni = nap_api.nap_gni()
    du_lieu_gdp = nap_api.nap_gdp()
    du_lieu_quoc_gia = nap_api.nap_quoc_gia()

    logging.info(
        "Nạp xong — WFP: %d | GNI: %d | GDP: %d | Quốc gia: %d bản ghi",
        len(du_lieu_wfp),
        len(du_lieu_gni),
        len(du_lieu_gdp),
        len(du_lieu_quoc_gia),
    )

    return {
        "wfp": du_lieu_wfp,
        "gni": du_lieu_gni,
        "gdp": du_lieu_gdp,
        "quoc_gia": du_lieu_quoc_gia,
    }


def chay_giai_doan_lam_sach(
    cau_hinh: CauHinhDuAn,
    du_lieu_tho: dict[str, pd.DataFrame],
) -> dict[str, Any]:
    """Giai đoạn 2: Làm sạch WFP & World Bank, lưu ra data/processed/."""
    logging.info("[2/4] Đang làm sạch dữ liệu WFP và World Bank...")
    bo_lam_sach = BoLamSachGiaLuongThuc(cau_hinh)

    wfp_tho = du_lieu_tho["wfp"]
    wfp_sach = bo_lam_sach.lam_sach(wfp_tho)
    thong_ke = bo_lam_sach.thong_ke(wfp_tho, wfp_sach)

    wb_sach = lam_sach_world_bank(
        du_lieu_tho["quoc_gia"],
        du_lieu_tho["gni"],
        du_lieu_tho["gdp"],
    )

    tep_wfp = luu_du_lieu_sach(wfp_sach, TEN_TEP_WFP_SACH, THU_MUC_PROCESSED)
    tep_wb = luu_du_lieu_sach(wb_sach, TEN_TEP_WB_SACH, THU_MUC_PROCESSED)

    logging.info(
        "Làm sạch xong — WFP: %d -> %d dòng (%s) | World Bank: %d dòng (%s)",
        len(wfp_tho),
        len(wfp_sach),
        tep_wfp,
        len(wb_sach),
        tep_wb,
    )
    logging.info("Thống kê làm sạch: %s", thong_ke)

    return {
        "wfp_sach": wfp_sach,
        "wb_sach": wb_sach,
        "so_dong_tho": len(wfp_tho),
        "thong_ke_lam_sach": thong_ke,
    }


def doc_du_lieu_da_lam_sach() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Đọc dữ liệu sạch từ data/processed/ khi chạy riêng bước phân tích/biểu đồ."""
    tep_wfp = THU_MUC_PROCESSED / TEN_TEP_WFP_SACH
    tep_wb = THU_MUC_PROCESSED / TEN_TEP_WB_SACH

    if not tep_wfp.exists() or not tep_wb.exists():
        raise FileNotFoundError(
            "Chưa có dữ liệu sạch trong data/processed/. "
            "Hãy chạy 'python chay.py --giai-doan tat-ca' trước."
        )

    logging.info("Đọc dữ liệu sạch từ %s và %s...", tep_wfp.name, tep_wb.name)
    wfp_sach = pd.read_csv(tep_wfp, usecols=COT_WFP_CAN_DUNG, low_memory=False)
    wb_sach = pd.read_csv(tep_wb, low_memory=False)
    return wfp_sach, wb_sach


def chay_giai_doan_phan_tich(
    cau_hinh: CauHinhDuAn,
    wfp_sach: pd.DataFrame,
    wb_sach: pd.DataFrame,
) -> tuple[BoPhanTichChiTra, pd.DataFrame, dict[str, str]]:
    """Giai đoạn 3: Ghép hai nguồn và xuất các bảng CSV b1-b4."""
    logging.info("[3/4] Đang ghép hai nguồn và xuất bảng phân tích...")
    bo_phan_tich = BoPhanTichChiTra(cau_hinh)
    bang_ghep = bo_phan_tich.ghep_hai_nguon(wfp_sach, wb_sach)
    cac_bang = xuat_day_du_bang(bang_ghep, THU_MUC_KET_QUA, cau_hinh=cau_hinh)
    logging.info("Đã xuất %d bảng vào ket_qua/bang/", len(cac_bang))
    return bo_phan_tich, bang_ghep, cac_bang


def chay_giai_doan_bieu_do(
    cau_hinh: CauHinhDuAn,
    bo_phan_tich: BoPhanTichChiTra,
) -> list[Path]:
    """Giai đoạn 4: Vẽ 4 biểu đồ PNG vào ket_qua/hinh/."""
    logging.info("[4/4] Đang vẽ 4 biểu đồ PNG...")
    bo_ve = BoVeBieuDo(cau_hinh)
    cac_hinh = bo_ve.ve_bieu_do(bo_phan_tich, THU_MUC_KET_QUA / "hinh")
    logging.info("Đã lưu %d biểu đồ vào ket_qua/hinh/", len(cac_hinh))
    return cac_hinh


def phan_tich_tham_so() -> argparse.Namespace:
    bo_doc = argparse.ArgumentParser(
        description="Chương trình phân tích biến động giá lương thực 2018-2025."
    )
    bo_doc.add_argument(
        "--giai-doan",
        choices=["nap", "lam-sach", "phan-tich", "bieu-do", "tat-ca"],
        default="tat-ca",
        help="Chọn giai đoạn cần chạy (mặc định: tat-ca).",
    )
    bo_doc.add_argument(
        "--cau-hinh",
        type=Path,
        default=THU_MUC_GOC / "cau_hinh.yaml",
        help="Đường dẫn tới tệp cấu hình YAML.",
    )
    return bo_doc.parse_args()


def main() -> None:
    bat_dau = time.perf_counter()
    tham_so = phan_tich_tham_so()
    cau_hinh_nhat_ky(THU_MUC_KET_QUA)

    try:
        cau_hinh = CauHinhDuAn.tu_tep(tham_so.cau_hinh)
        giai_doan = tham_so.giai_doan

        if giai_doan == "nap":
            chay_giai_doan_nap(cau_hinh)

        elif giai_doan == "lam-sach":
            du_lieu_tho = chay_giai_doan_nap(cau_hinh)
            chay_giai_doan_lam_sach(cau_hinh, du_lieu_tho)

        elif giai_doan == "phan-tich":
            wfp_sach, wb_sach = doc_du_lieu_da_lam_sach()
            chay_giai_doan_phan_tich(cau_hinh, wfp_sach, wb_sach)

        elif giai_doan == "bieu-do":
            wfp_sach, wb_sach = doc_du_lieu_da_lam_sach()
            bo_phan_tich = BoPhanTichChiTra(cau_hinh)
            bo_phan_tich.ghep_hai_nguon(wfp_sach, wb_sach)
            chay_giai_doan_bieu_do(cau_hinh, bo_phan_tich)

        else:  # tat-ca
            du_lieu_tho = chay_giai_doan_nap(cau_hinh)
            ket_qua_lam_sach = chay_giai_doan_lam_sach(cau_hinh, du_lieu_tho)

            bo_phan_tich, bang_ghep, cac_bang = chay_giai_doan_phan_tich(
                cau_hinh,
                ket_qua_lam_sach["wfp_sach"],
                ket_qua_lam_sach["wb_sach"],
            )
            cac_hinh = chay_giai_doan_bieu_do(cau_hinh, bo_phan_tich)

            ket_qua_tong = tra_loi_cau_hoi(bang_ghep)
            thoi_gian_chay = round(time.perf_counter() - bat_dau, 2)
            du_lieu_yaml = getattr(cau_hinh, "du_lieu", {}) or {}

            tep_json = xuat_tom_tat_json(
                ket_qua_tong,
                duong_dan_json=THU_MUC_KET_QUA / "tom_tat.json",
                thong_tin_bo_sung={
                    "nhom": du_lieu_yaml.get("nhom", TEN_NHOM_MAC_DINH),
                    "thanh_vien": du_lieu_yaml.get("thanh_vien", THANH_VIEN_MAC_DINH),
                    "so_dong_tho": ket_qua_lam_sach["so_dong_tho"],
                    "so_dong_sach": len(bang_ghep),
                    "thong_ke_lam_sach": ket_qua_lam_sach["thong_ke_lam_sach"],
                    "bang": [chuan_hoa_duong_dan(p) for p in cac_bang.values()],
                    "hinh": [chuan_hoa_duong_dan(p) for p in cac_hinh],
                    "thoi_gian_chay_giay": thoi_gian_chay,
                },
            )
            logging.info("Đã xuất tóm tắt tại: %s", tep_json)

        logging.info(
            "[xong] Hoàn tất giai đoạn '%s' trong %.2fs.",
            giai_doan,
            time.perf_counter() - bat_dau,
        )

    except Exception as exc:
        logging.exception("Lỗi trong quá trình thực thi giai đoạn '%s'", tham_so.giai_doan)
        print(f"[loi] {exc}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()