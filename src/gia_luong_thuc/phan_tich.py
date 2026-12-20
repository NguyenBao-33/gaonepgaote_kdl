import json
import logging
from pathlib import Path
import sys
from typing import Any

import numpy as np
import pandas as pd

from gia_luong_thuc.lop_co_so import LoiDuLieuError, ThieuCotError

nhat_ky = logging.getLogger(__name__)

BAN_DO_NHOM_THU_NHAP = {
    "LIC": "Low income",
    "LMC": "Lower middle income",
    "UMC": "Upper middle income",
    "HIC": "High income",
}

BAN_DO_NHOM_HANG = {
    "cereals and tubers": "Ngũ cốc & củ",
    "vegetables and fruits": "Rau & trái cây",
    "meat, fish and eggs": "Thịt, cá & trứng",
    "pulses and nuts": "Đậu & hạt",
    "miscellaneous food": "Thực phẩm khác",
    "oil and fats": "Dầu & chất béo",
    "milk and dairy": "Sữa & chế phẩm sữa",
}

CAU_HINH_MAC_DINH: dict[str, Any] = {
    "khoi_luong_gio_hang_kg": 100.0,
    "so_ngay_trong_nam": 365.0,
    "giai_doan_dau_ky": [2018, 2019],
    "giai_doan_cu_soc": [2020, 2021, 2022, 2023],
    "giai_doan_dinh_soc": [2022, 2023],
    "giai_doan_hau_soc": [2024, 2025],
    "giai_doan_cuoi_ky": [2023, 2024, 2025],
    "nhom_thu_nhap_thap": "Low income",
    "nhom_thu_nhap_trung_binh_cao": "Upper middle income",
    "trong_so_gio_100kg": {
        "Ngu_coc": (["Rice", "Wheat", "Wheat flour", "Maize", "Bread"], 60.0),
        "Dau": (["Beans"], 20.0),
        "Dau_an": (["Oil"], 10.0),
        "Duong": (["Sugar"], 10.0),
    },
}


def _kiem_tra_bang_va_cot(
    bang: pd.DataFrame,
    danh_sach_cot: list[str],
    ten_bang: str,
) -> None:
    """Kiểm tra bảng không rỗng và chứa đủ các cột bắt buộc."""
    if bang is None or len(bang) == 0:
        raise LoiDuLieuError(f"Bảng dữ liệu '{ten_bang}' đang rỗng.")
    cot_thieu = [cot for cot in danh_sach_cot if cot not in bang.columns]
    if cot_thieu:
        raise ThieuCotError(
            f"Bảng '{ten_bang}' thiếu các cột bắt buộc: {cot_thieu}"
        )


def _chuan_hoa_bang_gia(bang_gia: pd.DataFrame) -> pd.DataFrame:
    """Chuẩn hóa tên cột bảng giá WFP để tương thích dữ liệu sạch thực tế."""
    if bang_gia is None or len(bang_gia) == 0:
        raise LoiDuLieuError("Bảng dữ liệu 'bang_gia' đang rỗng.")
    bang = bang_gia.copy()
    if "gia_usd_kg" not in bang.columns and "usdprice_kg" in bang.columns:
        bang["gia_usd_kg"] = bang["usdprice_kg"]
    if "nhom_hang" not in bang.columns and "category" in bang.columns:
        bang["nhom_hang"] = bang["category"].replace(BAN_DO_NHOM_HANG)
    if "mat_hang" not in bang.columns and "commodity" in bang.columns:
        bang["mat_hang"] = bang["commodity"]
    return bang


def _chuan_hoa_bang_gni(bang_gni: pd.DataFrame) -> pd.DataFrame:
    """Chuẩn hóa tên cột bảng World Bank để tương thích dữ liệu sạch thực tế."""
    if bang_gni is None or len(bang_gni) == 0:
        raise LoiDuLieuError("Bảng dữ liệu 'bang_gni' đang rỗng.")
    bang = bang_gni.copy()
    if "gni_usd_nam" not in bang.columns and "gni_per_capita" in bang.columns:
        bang["gni_usd_nam"] = bang["gni_per_capita"]
    return bang


def _lay_cau_hinh(cau_hinh: object | None, khoa: str) -> Any:
    """Đọc tham số phân tích từ dict, CauHinhDuAn hoặc đối tượng cấu hình."""
    mac_dinh = CAU_HINH_MAC_DINH[khoa]
    if cau_hinh is None:
        return mac_dinh
    if isinstance(cau_hinh, dict):
        phan_tich = cau_hinh.get("phan_tich")
        if isinstance(phan_tich, dict) and khoa in phan_tich:
            return phan_tich[khoa]
        return cau_hinh.get(khoa, mac_dinh)
    phan_tich = getattr(cau_hinh, "phan_tich", None)
    if isinstance(phan_tich, dict) and khoa in phan_tich:
        return phan_tich[khoa]
    du_lieu = getattr(cau_hinh, "du_lieu", None)
    if isinstance(du_lieu, dict) and isinstance(du_lieu.get("phan_tich"), dict):
        return du_lieu["phan_tich"].get(khoa, mac_dinh)
    return mac_dinh


def _lam_tron_an_toan(gia_tri: float | int | None, chu_so: int = 2) -> float | None:
    """Làm tròn số thực an toàn cho JSON (trả về None nếu NaN hoặc vô cực)."""
    if gia_tri is None:
        return None
    so = float(gia_tri)
    if not np.isfinite(so):
        return None
    return round(so, chu_so)


class BoPhanTichChiTra:
    """Hợp nhất dữ liệu WFP - World Bank và tính các chỉ số gánh nặng chi trả."""

    def __init__(self, cau_hinh: object) -> None:
        self.cau_hinh = cau_hinh
        self._bang_ghep = pd.DataFrame()
        self._bao_cao_khop: dict[str, Any] = {}

    @property
    def bang_ghep(self) -> pd.DataFrame:
        """Trả về bản sao bảng đã ghép để bảo toàn dữ liệu bên trong đối tượng."""
        return self._bang_ghep.copy()

    @property
    def bao_cao_khop(self) -> dict[str, Any]:
        """Trả về bản sao thống kê kiểm toán khớp khóa gần nhất."""
        return dict(self._bao_cao_khop)

    @staticmethod
    def tinh_so_ngay_thu_nhap(
        gia_usd_kg: np.ndarray | pd.Series,
        gni_usd_nam: np.ndarray | pd.Series,
        khoi_luong_kg: float = 100.0,
        so_ngay_nam: float = 365.0,
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Tính vector hóa (gni_ngay, chi_phi_gio, so_ngay_thu_nhap) bằng NumPy."""
        mang_gia = np.asarray(gia_usd_kg, dtype=np.float64)
        mang_gni = np.asarray(gni_usd_nam, dtype=np.float64)
        gni_hop_le = (mang_gni > 0) & np.isfinite(mang_gni)
        gia_hop_le = (mang_gia > 0) & np.isfinite(mang_gia)

        gni_ngay = np.full(mang_gni.shape, np.nan, dtype=np.float64)
        np.divide(mang_gni, so_ngay_nam, out=gni_ngay, where=gni_hop_le)

        chi_phi_gio = np.where(gia_hop_le, mang_gia * khoi_luong_kg, np.nan)
        so_ngay = np.full(mang_gia.shape, np.nan, dtype=np.float64)
        dieu_kien = gia_hop_le & gni_hop_le & (gni_ngay > 0)
        np.divide(chi_phi_gio, gni_ngay, out=so_ngay, where=dieu_kien)
        return gni_ngay, chi_phi_gio, so_ngay

    def __len__(self) -> int:
        """Trả về số quốc gia có đủ số liệu gánh nặng hợp lệ sau khi ghép."""
        if len(self._bang_ghep) == 0:
            return 0
        if "ngay_thu_nhap_100kg" not in self._bang_ghep.columns:
            return 0
        bang_hop_le = self._bang_ghep.dropna(subset=["ngay_thu_nhap_100kg"])
        return int(bang_hop_le["countryiso3"].nunique())

    def __contains__(self, khoa: object) -> bool:
        """Kiểm tra mã ISO-3 hoặc nhóm thu nhập có tồn tại trong bảng đã ghép."""
        if not isinstance(khoa, str) or len(self._bang_ghep) == 0:
            return False
        if "countryiso3" in self._bang_ghep.columns:
            if (self._bang_ghep["countryiso3"] == khoa).any():
                return True
        if "nhom_thu_nhap" in self._bang_ghep.columns:
            if (self._bang_ghep["nhom_thu_nhap"] == khoa).any():
                return True
            if khoa in BAN_DO_NHOM_THU_NHAP:
                ten = BAN_DO_NHOM_THU_NHAP[khoa]
                return bool((self._bang_ghep["nhom_thu_nhap"] == ten).any())
        return False

    def __repr__(self) -> str:
        """Trả về biểu diễn ngắn gọn phục vụ gỡ lỗi và ghi nhật ký."""
        return (
            f"BoPhanTichChiTra(so_dong={len(self._bang_ghep)}, "
            f"so_quoc_gia={len(self)})"
        )

    def __getitem__(self, khoa: str) -> pd.DataFrame:
        """Lọc nhanh bảng đã ghép theo mã quốc gia ISO-3 hoặc nhóm thu nhập."""
        if len(self._bang_ghep) == 0:
            raise KeyError("Chưa có bảng dữ liệu sau khi ghép để truy vấn.")
        ket_qua = self._bang_ghep[self._bang_ghep["countryiso3"] == khoa]
        if len(ket_qua) > 0:
            return ket_qua.copy()
        ket_qua = self._bang_ghep[self._bang_ghep["nhom_thu_nhap"] == khoa]
        if len(ket_qua) > 0:
            return ket_qua.copy()
        if khoa in BAN_DO_NHOM_THU_NHAP:
            ten_day_du = BAN_DO_NHOM_THU_NHAP[khoa]
            ket_qua = self._bang_ghep[
                self._bang_ghep["nhom_thu_nhap"] == ten_day_du
            ]
            if len(ket_qua) > 0:
                return ket_qua.copy()
        raise KeyError(
            f"Không tìm thấy mã quốc gia hoặc nhóm thu nhập: '{khoa}'"
        )

    def ghep_hai_nguon(
        self,
        bang_gia: pd.DataFrame,
        bang_gni: pd.DataFrame,
        bang_quoc_gia: pd.DataFrame | None = None,
    ) -> pd.DataFrame:
        """Ghép bảng giá WFP với bảng World Bank (dạng gộp 1 bảng hoặc tách 2)."""
        bang_gia_chuan = _chuan_hoa_bang_gia(bang_gia)
        bang_gni_chuan = _chuan_hoa_bang_gni(bang_gni)
        bang_qg_nguon = (
            bang_gni_chuan if bang_quoc_gia is None else bang_quoc_gia
        )

        _kiem_tra_bang_va_cot(
            bang_gia_chuan, ["countryiso3", "year", "gia_usd_kg"], "bang_gia"
        )
        _kiem_tra_bang_va_cot(
            bang_gni_chuan, ["countryiso3", "year", "gni_usd_nam"], "bang_gni"
        )
        _kiem_tra_bang_va_cot(
            bang_qg_nguon,
            ["countryiso3", "ten_quoc_gia", "khu_vuc", "nhom_thu_nhap"],
            "bang_quoc_gia",
        )

        so_dong_trai = len(bang_gia_chuan)
        so_trung_gni = int(
            bang_gni_chuan.duplicated(subset=["countryiso3", "year"]).sum()
        )
        if so_trung_gni > 0:
            nhat_ky.warning(
                "Phát hiện %d dòng trùng khóa (countryiso3, year) trong bang_gni; "
                "giữ bản ghi đầu tiên để tránh nhân bản dòng.",
                so_trung_gni,
            )
        bang_gni_duy_nhat = bang_gni_chuan.drop_duplicates(
            subset=["countryiso3", "year"], keep="first"
        )

        so_trung_qg = int(
            bang_qg_nguon.duplicated(subset=["countryiso3"]).sum()
        )
        if so_trung_qg > 0:
            nhat_ky.warning(
                "Phát hiện %d dòng trùng mã countryiso3 trong bang_quoc_gia; "
                "giữ bản ghi đầu tiên.",
                so_trung_qg,
            )
        bang_qg_duy_nhat = (
            bang_qg_nguon[
                ["countryiso3", "ten_quoc_gia", "khu_vuc", "nhom_thu_nhap"]
            ]
            .drop_duplicates(subset=["countryiso3"], keep="first")
            .copy()
        )
        bang_qg_duy_nhat["nhom_thu_nhap"] = bang_qg_duy_nhat[
            "nhom_thu_nhap"
        ].replace(BAN_DO_NHOM_THU_NHAP)

        bang_tam = pd.merge(
            bang_gia_chuan,
            bang_gni_duy_nhat[["countryiso3", "year", "gni_usd_nam"]],
            on=["countryiso3", "year"],
            how="left",
            validate="many_to_one",
        )
        bang_ghep = pd.merge(
            bang_tam,
            bang_qg_duy_nhat,
            on="countryiso3",
            how="left",
            validate="many_to_one",
        )

        if len(bang_ghep) != so_dong_trai:
            raise LoiDuLieuError(
                f"Số dòng bị lệch sau ghép: trước={so_dong_trai}, "
                f"sau={len(bang_ghep)}"
            )

        so_khong_khop = int(bang_ghep["gni_usd_nam"].isna().sum())
        ty_le_khong_khop = (so_khong_khop / so_dong_trai) * 100.0
        ma_thieu_gni = sorted(
            bang_ghep.loc[bang_ghep["gni_usd_nam"].isna(), "countryiso3"]
            .dropna()
            .astype(str)
            .unique()
            .tolist()
        )
        self._bao_cao_khop = {
            "so_dong_trai": so_dong_trai,
            "so_dong_phai_gni": len(bang_gni_duy_nhat),
            "so_dong_sau_ghep": len(bang_ghep),
            "so_trung_gni_da_loc": so_trung_gni,
            "so_trung_qg_da_loc": so_trung_qg,
            "so_dong_khong_khop_gni": so_khong_khop,
            "ty_le_khong_khop_pct": round(ty_le_khong_khop, 2),
            "ma_iso3_thieu_gni": ma_thieu_gni,
        }
        nhat_ky.info(
            "Ghép bảng xong: trái=%d, phải_gni=%d, sau_ghép=%d, "
            "không_khớp=%d (%.2f%%)",
            so_dong_trai,
            len(bang_gni_duy_nhat),
            len(bang_ghep),
            so_khong_khop,
            ty_le_khong_khop,
        )

        mang_gia = pd.to_numeric(
            bang_ghep["gia_usd_kg"], errors="coerce"
        ).to_numpy(dtype=np.float64)
        mang_gni = pd.to_numeric(
            bang_ghep["gni_usd_nam"], errors="coerce"
        ).to_numpy(dtype=np.float64)
        khoi_luong = float(_lay_cau_hinh(self.cau_hinh, "khoi_luong_gio_hang_kg"))
        so_ngay_nam = float(_lay_cau_hinh(self.cau_hinh, "so_ngay_trong_nam"))

        gni_ngay, _, mang_ngay = self.tinh_so_ngay_thu_nhap(
            mang_gia,
            mang_gni,
            khoi_luong_kg=khoi_luong,
            so_ngay_nam=so_ngay_nam,
        )
        bang_ghep["gni_ngay_usd"] = gni_ngay
        bang_ghep["ngay_thu_nhap_100kg"] = mang_ngay

        self._bang_ghep = bang_ghep
        return bang_ghep.copy()

    def kiem_toan_khop_nguon(self) -> dict[str, Any]:
        """Trả về báo cáo kiểm toán mã ISO-3 và số dòng trùng đã xử lý."""
        return self.bao_cao_khop

    def tong_hop(
        self,
        bang_du_lieu: pd.DataFrame,
        theo: list[str],
    ) -> pd.DataFrame:
        """Tổng hợp thống kê mô tả vector hóa (trung vị, Q1, Q3, IQR, độ lệch)."""
        cot_kiem_tra = ["gia_usd_kg", "ngay_thu_nhap_100kg"] + list(theo)
        _kiem_tra_bang_va_cot(bang_du_lieu, cot_kiem_tra, "bang_du_lieu")

        nhom = bang_du_lieu.groupby(theo, dropna=False)
        bang_ket_qua = nhom.agg(
            so_quan_sat=("gia_usd_kg", "count"),
            gia_trung_vi=("gia_usd_kg", "median"),
            ngay_thu_nhap_trung_vi=("ngay_thu_nhap_100kg", "median"),
            ngay_thu_nhap_do_lech=("ngay_thu_nhap_100kg", "std"),
        )
        q1 = nhom["ngay_thu_nhap_100kg"].quantile(0.25)
        q3 = nhom["ngay_thu_nhap_100kg"].quantile(0.75)
        bang_ket_qua["ngay_thu_nhap_q1"] = q1
        bang_ket_qua["ngay_thu_nhap_q3"] = q3
        bang_ket_qua["ngay_thu_nhap_iqr"] = q3 - q1

        thu_tu_cot = [
            "so_quan_sat",
            "gia_trung_vi",
            "ngay_thu_nhap_trung_vi",
            "ngay_thu_nhap_q1",
            "ngay_thu_nhap_q3",
            "ngay_thu_nhap_do_lech",
            "ngay_thu_nhap_iqr",
        ]
        return bang_ket_qua[thu_tu_cot].reset_index()

    def tinh_chi_so_cat_ngang(self, bang_ghep: pd.DataFrame) -> dict[str, Any]:
        """Tính chỉ số gánh nặng theo nhóm thu nhập và tương quan mô tả GNI."""
        _kiem_tra_bang_va_cot(
            bang_ghep,
            ["countryiso3", "gni_usd_nam", "nhom_thu_nhap", "ngay_thu_nhap_100kg"],
            "bang_ghep",
        )
        bang_hop_le = bang_ghep.dropna(
            subset=["ngay_thu_nhap_100kg", "nhom_thu_nhap"]
        )
        if len(bang_hop_le) == 0:
            raise LoiDuLieuError(
                "Không có bản ghi hợp lệ để tính chỉ số cắt ngang."
            )

        trung_vi_theo_nhom = bang_hop_le.groupby("nhom_thu_nhap")[
            "ngay_thu_nhap_100kg"
        ].median()
        chi_tiet_nhom = {
            str(ten_nhom): _lam_tron_an_toan(gia_tri, 2)
            for ten_nhom, gia_tri in trung_vi_theo_nhom.items()
        }

        nhom_thap = str(_lay_cau_hinh(self.cau_hinh, "nhom_thu_nhap_thap"))
        nhom_cao = str(
            _lay_cau_hinh(self.cau_hinh, "nhom_thu_nhap_trung_binh_cao")
        )
        ngay_thap = float(
            trung_vi_theo_nhom.get(
                nhom_thap, trung_vi_theo_nhom.get("LIC", np.nan)
            )
        )
        ngay_tb_cao = float(
            trung_vi_theo_nhom.get(
                nhom_cao, trung_vi_theo_nhom.get("UMC", np.nan)
            )
        )
        if (
            np.isfinite(ngay_thap)
            and np.isfinite(ngay_tb_cao)
            and ngay_tb_cao > 0
        ):
            ty_so_chenh_lech = round(ngay_thap / ngay_tb_cao, 2)
        else:
            ty_so_chenh_lech = None

        bang_cap_qg = (
            bang_hop_le.groupby("countryiso3")
            .agg(
                gni_trung_vi=("gni_usd_nam", "median"),
                ngay_trung_vi=("ngay_thu_nhap_100kg", "median"),
            )
            .dropna()
        )
        tuong_quan = None
        if len(bang_cap_qg) >= 2:
            if (
                bang_cap_qg["gni_trung_vi"].nunique() >= 2
                and bang_cap_qg["ngay_trung_vi"].nunique() >= 2
            ):
                gia_tri_corr = bang_cap_qg["gni_trung_vi"].corr(
                    bang_cap_qg["ngay_trung_vi"]
                )
                tuong_quan = _lam_tron_an_toan(gia_tri_corr, 4)

        return {
            "so_quoc_gia_hop_le": int(bang_hop_le["countryiso3"].nunique()),
            "ngay_thu_nhap_theo_nhom": chi_tiet_nhom,
            "ty_so_chenh_lech_thap_tren_tb_cao": ty_so_chenh_lech,
            "tuong_quan_gni_va_ngay_thu_nhap": tuong_quan,
        }

    def xuat_bang_nhom_thu_nhap(
        self,
        bang_ghep: pd.DataFrame,
        thu_muc_ket_qua: Path,
    ) -> Path:
        """Xuất bảng b2_ganh_nang_theo_nhom_thu_nhap.csv vào ket_qua/bang/."""
        bang_hop_le = bang_ghep.dropna(subset=["nhom_thu_nhap"])
        bang_b2 = self.tong_hop(bang_hop_le, theo=["nhom_thu_nhap"])

        thu_muc_bang = Path(thu_muc_ket_qua) / "bang"
        thu_muc_bang.mkdir(parents=True, exist_ok=True)
        duong_dan_luu = thu_muc_bang / "b2_ganh_nang_theo_nhom_thu_nhap.csv"
        bang_b2.to_csv(duong_dan_luu, index=False, encoding="utf-8")
        return duong_dan_luu


def loc_theo_giai_doan(
    bang_ghep: pd.DataFrame,
    cac_nam: list[int],
) -> pd.DataFrame:
    """Lọc bản ghi theo danh sách năm (tự ép kiểu số để tránh lệch kiểu chuỗi)."""
    _kiem_tra_bang_va_cot(bang_ghep, ["year"], "bang_ghep")
    nam_so = pd.to_numeric(bang_ghep["year"], errors="coerce")
    return bang_ghep[nam_so.isin(cac_nam)].copy()


def phan_tich_xu_huong_thoi_gian(
    bang_ghep: pd.DataFrame,
    cau_hinh: object | None = None,
) -> dict[str, Any]:
    """Tính % tăng giá qua cú sốc, quốc gia/mặt hàng tăng gánh nặng mạnh nhất."""
    _kiem_tra_bang_va_cot(
        bang_ghep,
        ["countryiso3", "year", "gia_usd_kg", "ngay_thu_nhap_100kg"],
        "bang_ghep",
    )
    dau_ky = _lay_cau_hinh(cau_hinh, "giai_doan_dau_ky")
    cu_soc = _lay_cau_hinh(cau_hinh, "giai_doan_cu_soc")
    cuoi_ky = _lay_cau_hinh(cau_hinh, "giai_doan_cuoi_ky")

    bang_dau = loc_theo_giai_doan(bang_ghep, dau_ky)
    bang_soc = loc_theo_giai_doan(bang_ghep, cu_soc)
    bang_cuoi = loc_theo_giai_doan(bang_ghep, cuoi_ky)

    gia_dau = (
        float(bang_dau["gia_usd_kg"].dropna().median())
        if bang_dau["gia_usd_kg"].notna().any()
        else np.nan
    )
    gia_soc = (
        float(bang_soc["gia_usd_kg"].dropna().median())
        if bang_soc["gia_usd_kg"].notna().any()
        else np.nan
    )
    tang_gia_pct = (
        (gia_soc - gia_dau) / gia_dau * 100.0
        if np.isfinite(gia_dau) and gia_dau > 0 and np.isfinite(gia_soc)
        else np.nan
    )

    def _tim_tang_manh_nhat(cot_nhom: str) -> dict[str, Any] | None:
        if cot_nhom not in bang_ghep.columns:
            return None
        s_dau = bang_dau.groupby(cot_nhom)["ngay_thu_nhap_100kg"].median()
        s_cuoi = bang_cuoi.groupby(cot_nhom)["ngay_thu_nhap_100kg"].median()
        chenh = (s_cuoi - s_dau).dropna()
        if len(chenh) == 0:
            return None
        ten = str(chenh.idxmax())
        return {
            "ten": ten,
            "tang_ngay_thu_nhap": _lam_tron_an_toan(chenh.loc[ten], 2),
        }

    cot_hang = "mat_hang" if "mat_hang" in bang_ghep.columns else "nhom_hang"
    mang_ngay = bang_ghep["ngay_thu_nhap_100kg"].dropna().to_numpy(dtype=np.float64)
    p90_tren_p10 = None
    if mang_ngay.size >= 2:
        p10, p90 = np.percentile(mang_ngay, [10, 90])
        if p10 > 0:
            p90_tren_p10 = _lam_tron_an_toan(p90 / p10, 2)

    return {
        "gia_trung_vi_dau_ky_usd_kg": _lam_tron_an_toan(gia_dau, 3),
        "gia_trung_vi_cu_soc_usd_kg": _lam_tron_an_toan(gia_soc, 3),
        "ty_le_tang_gia_cu_soc_pct": _lam_tron_an_toan(tang_gia_pct, 2),
        "mat_hang_tang_manh_nhat": _tim_tang_manh_nhat(cot_hang),
        "quoc_gia_tang_manh_nhat": _tim_tang_manh_nhat("countryiso3"),
        "ty_so_bat_binh_dang_p90_p10": p90_tren_p10,
    }


def phan_tich_cung_nhac_gia(
    bang_ghep: pd.DataFrame,
    cau_hinh: object | None = None,
) -> pd.DataFrame:
    """Đo tỷ lệ hạ nhiệt giá sau đỉnh 2022-2023, IQR, CV% và P90/P10 theo nhóm."""
    _kiem_tra_bang_va_cot(
        bang_ghep,
        ["nhom_thu_nhap", "year", "gia_usd_kg", "ngay_thu_nhap_100kg"],
        "bang_ghep",
    )
    dinh_soc = _lay_cau_hinh(cau_hinh, "giai_doan_dinh_soc")
    hau_soc = _lay_cau_hinh(cau_hinh, "giai_doan_hau_soc")

    bang_loc = bang_ghep.dropna(subset=["nhom_thu_nhap"]).copy()
    bang_loc["_nam"] = pd.to_numeric(bang_loc["year"], errors="coerce")

    cac_dong: list[dict[str, Any]] = []
    for nhom, bang_n in bang_loc.groupby("nhom_thu_nhap"):
        m_dinh = (
            bang_n[bang_n["_nam"].isin(dinh_soc)]["gia_usd_kg"]
            .dropna()
            .to_numpy(dtype=np.float64)
        )
        m_hau = (
            bang_n[bang_n["_nam"].isin(hau_soc)]["gia_usd_kg"]
            .dropna()
            .to_numpy(dtype=np.float64)
        )
        m_ngay = bang_n["ngay_thu_nhap_100kg"].dropna().to_numpy(dtype=np.float64)

        gia_dinh = float(np.median(m_dinh)) if m_dinh.size > 0 else np.nan
        gia_hau = float(np.median(m_hau)) if m_hau.size > 0 else np.nan
        ha_nhiet = (
            (gia_dinh - gia_hau) / gia_dinh * 100.0
            if np.isfinite(gia_dinh) and gia_dinh > 0 and np.isfinite(gia_hau)
            else np.nan
        )

        if m_ngay.size > 0:
            p10, q25, q75, p90 = np.percentile(m_ngay, [10, 25, 75, 90])
            iqr = float(q75 - q25)
            tb = float(np.mean(m_ngay))
            lech = float(np.std(m_ngay, ddof=1)) if m_ngay.size >= 2 else 0.0
            cv = (lech / tb * 100.0) if tb > 0 else np.nan
            p90_p10 = (p90 / p10) if p10 > 0 else np.nan
        else:
            iqr, cv, p90_p10 = np.nan, np.nan, np.nan

        cac_dong.append(
            {
                "nhom_thu_nhap": str(nhom),
                "gia_dinh_usd_kg": _lam_tron_an_toan(gia_dinh, 3),
                "gia_hau_soc_usd_kg": _lam_tron_an_toan(gia_hau, 3),
                "ty_le_ha_nhiet_pct": _lam_tron_an_toan(ha_nhiet, 2),
                "iqr_so_ngay": _lam_tron_an_toan(iqr, 2),
                "he_so_bien_thien_cv_pct": _lam_tron_an_toan(cv, 2),
                "p90_tren_p10": _lam_tron_an_toan(p90_p10, 2),
            }
        )

    ket_qua = pd.DataFrame(cac_dong)
    if not ket_qua.empty:
        ket_qua = ket_qua.sort_values(
            "iqr_so_ngay", ascending=False, na_position="last"
        ).reset_index(drop=True)
    return ket_qua


def phan_ra_hieu_ung_kep(
    bang_ghep: pd.DataFrame,
    cau_hinh: object | None = None,
) -> pd.DataFrame:
    """Tách biến động giá và GNI theo từng quốc gia với 6 kịch bản kinh tế."""
    _kiem_tra_bang_va_cot(
        bang_ghep,
        ["countryiso3", "year", "gia_usd_kg", "gni_usd_nam", "ngay_thu_nhap_100kg"],
        "bang_ghep",
    )
    dau_ky = _lay_cau_hinh(cau_hinh, "giai_doan_dau_ky")
    cuoi_ky = _lay_cau_hinh(cau_hinh, "giai_doan_cuoi_ky")

    cot_nhom = ["countryiso3"]
    if "ten_quoc_gia" in bang_ghep.columns:
        cot_nhom.append("ten_quoc_gia")
    if "nhom_thu_nhap" in bang_ghep.columns:
        cot_nhom.append("nhom_thu_nhap")

    bang_loc = bang_ghep.copy()
    bang_loc["_nam"] = pd.to_numeric(bang_loc["year"], errors="coerce")

    cac_dong: list[dict[str, Any]] = []
    for khoa, bang_q in bang_loc.groupby(cot_nhom, dropna=False):
        dau = bang_q[bang_q["_nam"].isin(dau_ky)]
        cuoi = bang_q[bang_q["_nam"].isin(cuoi_ky)]
        if dau.empty or cuoi.empty:
            continue

        p0 = float(dau["gia_usd_kg"].median())
        p1 = float(cuoi["gia_usd_kg"].median())
        g0 = float(dau["gni_usd_nam"].median())
        g1 = float(cuoi["gni_usd_nam"].median())
        d0 = float(dau["ngay_thu_nhap_100kg"].median())
        d1 = float(cuoi["ngay_thu_nhap_100kg"].median())

        if not all(np.isfinite([p0, p1, g0, g1, d0, d1])) or p0 <= 0 or g0 <= 0:
            continue

        pct_gia = (p1 - p0) / p0 * 100.0
        pct_gni = (g1 - g0) / g0 * 100.0
        chenh_ngay = d1 - d0

        if pct_gia > 0 and pct_gni < 0:
            kich_ban = "Tác động kép (Giá tăng + GNI giảm)"
        elif chenh_ngay > 0 and pct_gia > 0 and pct_gni >= 0:
            kich_ban = "Lạm phát vượt thu nhập (Giá tăng nhanh hơn GNI)"
        elif chenh_ngay > 0 and pct_gia <= 0 and pct_gni < 0:
            kich_ban = "Suy giảm thu nhập (GNI giảm mạnh hơn giá)"
        elif chenh_ngay <= 0 and pct_gia > 0 and pct_gni > 0:
            kich_ban = "Thu nhập bù đắp tốt (GNI tăng nhanh hơn giá)"
        elif chenh_ngay <= 0 and pct_gia <= 0 and pct_gni >= 0:
            kich_ban = "Áp lực giảm rõ rệt (Giá giảm/ổn định & GNI không giảm)"
        elif chenh_ngay <= 0 and pct_gia <= 0 and pct_gni < 0:
            kich_ban = "Giảm giá mạnh hơn đà giảm GNI"
        else:
            kich_ban = "Biến động do thay đổi cơ cấu mặt hàng"

        if not isinstance(khoa, tuple):
            khoa = (khoa,)
        dong = dict(zip(cot_nhom, khoa))
        dong.update(
            {
                "bien_dong_gia_pct": round(pct_gia, 2),
                "bien_dong_gni_pct": round(pct_gni, 2),
                "chenh_lech_ngay": round(chenh_ngay, 2),
                "phan_loai_nguyen_nhan": kich_ban,
            }
        )
        cac_dong.append(dong)

    ket_qua = pd.DataFrame(cac_dong)
    if not ket_qua.empty:
        ket_qua = ket_qua.sort_values(
            "chenh_lech_ngay", ascending=False
        ).reset_index(drop=True)
    return ket_qua


def _dam_bao_gni_ngay(
    bang_ghep: pd.DataFrame,
    so_ngay_nam: float = 365.0,
) -> pd.DataFrame:
    """Bổ sung cột gni_ngay_usd nếu bảng đầu vào chưa có."""
    bang = bang_ghep.copy()
    if "gni_ngay_usd" not in bang.columns and "gni_usd_nam" in bang.columns:
        gni_arr = pd.to_numeric(bang["gni_usd_nam"], errors="coerce").to_numpy(
            dtype=np.float64
        )
        gni_ngay = np.full(gni_arr.shape, np.nan, dtype=np.float64)
        hop_le = (gni_arr > 0) & np.isfinite(gni_arr)
        np.divide(gni_arr, so_ngay_nam, out=gni_ngay, where=hop_le)
        bang["gni_ngay_usd"] = gni_ngay
    return bang


def _loc_mat_hang_theo_tu_khoa(
    cot_mat_hang: pd.Series,
    danh_sach_tu_khoa: list[str],
) -> pd.Series:
    """Khớp tên mặt hàng chuẩn hoặc dạng có phần mở ngoặc của WFP."""
    chuoi_chuan = cot_mat_hang.fillna("").astype(str).str.strip().str.lower()
    mat_na = pd.Series(False, index=cot_mat_hang.index)
    for tu_khoa in danh_sach_tu_khoa:
        tk = tu_khoa.strip().lower()
        khop_chinh_xac = chuoi_chuan == tk
        khop_mo_ngoac = chuoi_chuan.str.startswith(f"{tk} (")
        mat_na = mat_na | khop_chinh_xac | khop_mo_ngoac
    return mat_na


def tinh_gio_dinh_duong(
    bang_ghep: pd.DataFrame,
    cau_hinh: object | None = None,
    trong_so_gio: dict[str, tuple[list[str], float]] | None = None,
) -> pd.DataFrame:
    """Tính chi phí và số ngày thu nhập cho giỏ 100 kg có trọng số dinh dưỡng."""
    _kiem_tra_bang_va_cot(
        bang_ghep,
        ["nhom_thu_nhap", "mat_hang", "gia_usd_kg", "gni_usd_nam"],
        "bang_ghep",
    )
    so_ngay_nam = float(_lay_cau_hinh(cau_hinh, "so_ngay_trong_nam"))
    khoi_luong_chuan = float(_lay_cau_hinh(cau_hinh, "khoi_luong_gio_hang_kg"))
    bang_trong_so = (
        trong_so_gio
        if trong_so_gio is not None
        else _lay_cau_hinh(cau_hinh, "trong_so_gio_100kg")
    )
    bang = _dam_bao_gni_ngay(bang_ghep, so_ngay_nam=so_ngay_nam).dropna(
        subset=["nhom_thu_nhap"]
    )

    cac_dong: list[dict[str, Any]] = []
    for nhom, bang_n in bang.groupby("nhom_thu_nhap"):
        mang_gni = bang_n["gni_ngay_usd"].dropna().to_numpy(dtype=np.float64)
        gni_ngay_tv = float(np.median(mang_gni)) if mang_gni.size > 0 else np.nan
        tong_chi_phi = 0.0
        tong_kg = 0.0

        for _, (ds_hang, so_kg) in bang_trong_so.items():
            mat_na_hang = _loc_mat_hang_theo_tu_khoa(bang_n["mat_hang"], ds_hang)
            sub = bang_n.loc[mat_na_hang, "gia_usd_kg"].dropna()
            if not sub.empty:
                tong_chi_phi += float(sub.median()) * float(so_kg)
                tong_kg += float(so_kg)

        chi_phi_100kg = (
            (tong_chi_phi / tong_kg * khoi_luong_chuan) if tong_kg > 0 else np.nan
        )
        so_ngay = (
            chi_phi_100kg / gni_ngay_tv
            if np.isfinite(chi_phi_100kg)
            and np.isfinite(gni_ngay_tv)
            and gni_ngay_tv > 0
            else np.nan
        )
        cac_dong.append(
            {
                "nhom_thu_nhap": str(nhom),
                "chi_phi_gio_dinh_duong_usd": _lam_tron_an_toan(chi_phi_100kg, 2),
                "so_ngay_thu_nhap_gio_dinh_duong": _lam_tron_an_toan(so_ngay, 2),
                "do_phu_gio_kg": round(tong_kg, 1),
            }
        )

    ket_qua = pd.DataFrame(cac_dong)
    if not ket_qua.empty:
        ket_qua = ket_qua.sort_values(
            "so_ngay_thu_nhap_gio_dinh_duong", ascending=False, na_position="last"
        ).reset_index(drop=True)
    return ket_qua


def phan_tich_do_nhay(
    bang_ghep: pd.DataFrame,
    cau_hinh: object | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame | None]:
    """Kiểm chứng độ vững của tỷ số chênh lệch khi đổi giỏ 100 kg và priceflag."""
    _kiem_tra_bang_va_cot(
        bang_ghep,
        ["nhom_thu_nhap", "gia_usd_kg", "gni_usd_nam", "ngay_thu_nhap_100kg"],
        "bang_ghep",
    )
    nhom_thap = str(_lay_cau_hinh(cau_hinh, "nhom_thu_nhap_thap"))
    nhom_cao = str(_lay_cau_hinh(cau_hinh, "nhom_thu_nhap_trung_binh_cao"))
    bang = _dam_bao_gni_ngay(bang_ghep)

    kich_ban: dict[str, dict[str, tuple[list[str], float]] | None] = {
        "1. Giỏ chuẩn (Trung vị các mặt hàng)": None,
        "2. Giỏ cân bằng dinh dưỡng (60/20/10/10)": _lay_cau_hinh(
            cau_hinh, "trong_so_gio_100kg"
        ),
        "3. Giỏ sinh tồn thuần tinh bột (85/15)": {
            "Ngu_coc": (["Rice", "Wheat", "Wheat flour", "Maize", "Bread"], 85.0),
            "Dau_an": (["Oil"], 15.0),
        },
    }

    dong_gio: list[dict[str, Any]] = []
    for ten_kb, trong_so in kich_ban.items():
        if trong_so is None:
            tv = bang.groupby("nhom_thu_nhap")["ngay_thu_nhap_100kg"].median()
            thap = float(tv.get(nhom_thap, np.nan))
            cao = float(tv.get(nhom_cao, np.nan))
        elif "mat_hang" in bang.columns:
            bang_gio = tinh_gio_dinh_duong(
                bang, cau_hinh=cau_hinh, trong_so_gio=trong_so
            )
            tra_cuu = bang_gio.set_index("nhom_thu_nhap")[
                "so_ngay_thu_nhap_gio_dinh_duong"
            ]
            thap = float(tra_cuu.get(nhom_thap, np.nan))
            cao = float(tra_cuu.get(nhom_cao, np.nan))
        else:
            thap, cao = np.nan, np.nan

        ty_so = (
            thap / cao
            if np.isfinite(thap) and np.isfinite(cao) and cao > 0
            else np.nan
        )
        dong_gio.append(
            {
                "kich_ban": ten_kb,
                "thu_nhap_thap_ngay": _lam_tron_an_toan(thap, 2),
                "thu_nhap_tb_cao_ngay": _lam_tron_an_toan(cao, 2),
                "chenh_lech_lan": _lam_tron_an_toan(ty_so, 2),
            }
        )
    bang_kq_gio = pd.DataFrame(dong_gio)

    bang_kq_flag: pd.DataFrame | None = None
    if "priceflag" in bang.columns:
        dong_flag: list[dict[str, Any]] = []
        for nhan, tap in [
            ("Toàn bộ bản ghi", bang),
            ("Chỉ dữ liệu thực đo (actual)", bang[bang["priceflag"] == "actual"]),
        ]:
            m_t = (
                tap[tap["nhom_thu_nhap"] == nhom_thap]["ngay_thu_nhap_100kg"]
                .dropna()
                .to_numpy(dtype=np.float64)
            )
            m_c = (
                tap[tap["nhom_thu_nhap"] == nhom_cao]["ngay_thu_nhap_100kg"]
                .dropna()
                .to_numpy(dtype=np.float64)
            )
            thap = float(np.median(m_t)) if m_t.size > 0 else np.nan
            cao = float(np.median(m_c)) if m_c.size > 0 else np.nan
            ty_so = (
                thap / cao
                if np.isfinite(thap) and np.isfinite(cao) and cao > 0
                else np.nan
            )
            dong_flag.append(
                {
                    "tap_du_lieu": nhan,
                    "so_dong": len(tap),
                    "thu_nhap_thap_ngay": _lam_tron_an_toan(thap, 2),
                    "thu_nhap_tb_cao_ngay": _lam_tron_an_toan(cao, 2),
                    "chenh_lech_lan": _lam_tron_an_toan(ty_so, 2),
                }
            )
        bang_kq_flag = pd.DataFrame(dong_flag)

    return bang_kq_gio, bang_kq_flag


def phan_tich_mua_vu_va_do_tre_thang(
    bang_ghep: pd.DataFrame,
    cau_hinh: object | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Khử lạm phát năm tính mùa vụ 12 tháng, trượt 3 tháng và độ trễ đỉnh."""
    _kiem_tra_bang_va_cot(
        bang_ghep, ["date", "year", "gia_usd_kg", "nhom_thu_nhap"], "bang_ghep"
    )
    cu_soc = _lay_cau_hinh(cau_hinh, "giai_doan_cu_soc")
    bang = pd.DataFrame(
        {
            "date": pd.to_datetime(bang_ghep["date"], errors="coerce"),
            "_nam": pd.to_numeric(bang_ghep["year"], errors="coerce"),
            "gia_usd_kg": pd.to_numeric(bang_ghep["gia_usd_kg"], errors="coerce"),
            "nhom_thu_nhap": bang_ghep["nhom_thu_nhap"],
        }
    )
    bang = bang.loc[bang["date"].notna() & (bang["gia_usd_kg"] > 0)].copy()

    if bang.empty:
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()

    bang["thang"] = bang["date"].dt.month.astype(int)
    bang["nam_thang"] = bang["date"].dt.to_period("M").astype(str)

    gia_nam = (
        bang.groupby("_nam")["gia_usd_kg"]
        .transform("median")
        .to_numpy(dtype=np.float64)
    )
    gia_arr = bang["gia_usd_kg"].to_numpy(dtype=np.float64)
    chi_so = np.full(gia_arr.shape, np.nan, dtype=np.float64)
    np.divide(
        gia_arr * 100.0,
        gia_nam,
        out=chi_so,
        where=(gia_nam > 0) & np.isfinite(gia_nam),
    )
    bang["chi_so_mua_vu_dong"] = chi_so

    bang_mua_vu = (
        bang.groupby("thang", as_index=False)["chi_so_mua_vu_dong"]
        .median()
        .rename(columns={"chi_so_mua_vu_dong": "chi_so_mua_vu"})
        .sort_values("thang")
        .reset_index(drop=True)
    )
    bang_mua_vu["chi_so_mua_vu"] = bang_mua_vu["chi_so_mua_vu"].round(2)

    chuoi_thang = (
        bang.groupby(["nhom_thu_nhap", "nam_thang"], dropna=False, as_index=False)
        .agg(gia_trung_vi=("gia_usd_kg", "median"))
        .sort_values(["nhom_thu_nhap", "nam_thang"])
        .reset_index(drop=True)
    )
    chuoi_thang["gia_truot_3_thang"] = chuoi_thang.groupby(
        "nhom_thu_nhap", dropna=False
    )["gia_trung_vi"].transform(lambda s: s.rolling(3, min_periods=1).median())

    bang_soc = bang[bang["_nam"].isin(cu_soc)]
    dong_tre: list[dict[str, Any]] = []
    if not bang_soc.empty:
        theo_thang_tc = bang_soc.groupby("nam_thang")["gia_usd_kg"].median()
        thang_dinh_tc = str(theo_thang_tc.idxmax())
        nam_tc, m_tc = (int(x) for x in thang_dinh_tc.split("-"))

        for nhom, grp in bang_soc.dropna(subset=["nhom_thu_nhap"]).groupby(
            "nhom_thu_nhap"
        ):
            theo_thang = grp.groupby("nam_thang")["gia_usd_kg"].median()
            thang_dinh = str(theo_thang.idxmax())
            nam_n, m_n = (int(x) for x in thang_dinh.split("-"))
            do_tre = (nam_n - nam_tc) * 12 + (m_n - m_tc)
            dong_tre.append(
                {
                    "nhom_thu_nhap": str(nhom),
                    "thang_dinh_toan_cau": thang_dinh_tc,
                    "thang_dinh_nhom": thang_dinh,
                    "gia_dinh_usd_kg": round(float(theo_thang.max()), 3),
                    "do_tre_thang": int(do_tre),
                }
            )
    return bang_mua_vu, chuoi_thang, pd.DataFrame(dong_tre)


def xuat_day_du_bang(
    bang_ghep: pd.DataFrame,
    thu_muc_ket_qua: Path | str = "ket_qua",
    cau_hinh: object | None = None,
) -> dict[str, str]:
    """Xuất các bảng CSV chuẩn b1-b3 (và b4 nếu có cột date) mã hóa UTF-8."""
    bo_pt = BoPhanTichChiTra(cau_hinh=cau_hinh)
    thu_muc_bang = Path(thu_muc_ket_qua) / "bang"
    thu_muc_bang.mkdir(parents=True, exist_ok=True)
    duong_dan: dict[str, str] = {}

    cot_hang = "mat_hang" if "mat_hang" in bang_ghep.columns else "nhom_hang"
    if "date" in bang_ghep.columns:
        ngay = pd.to_datetime(bang_ghep["date"], errors="coerce")
        if ngay.notna().any():
            cot_b1 = [
                c
                for c in [cot_hang, "gia_usd_kg", "ngay_thu_nhap_100kg"]
                if c in bang_ghep.columns
            ]
            bang_tam = bang_ghep[cot_b1].copy()
            bang_tam["year_quarter"] = ngay.dt.to_period("Q").astype(str)
            b1 = bo_pt.tong_hop(bang_tam, theo=["year_quarter", cot_hang])
            del bang_tam
        else:
            b1 = bo_pt.tong_hop(bang_ghep, theo=["year", cot_hang])
    else:
        b1 = bo_pt.tong_hop(bang_ghep, theo=["year", cot_hang])
    p1 = thu_muc_bang / "b1_xu_huong_gia_theo_quy.csv"
    b1.to_csv(p1, index=False, encoding="utf-8")
    duong_dan["b1"] = str(p1)

    p2 = bo_pt.xuat_bang_nhom_thu_nhap(bang_ghep, Path(thu_muc_ket_qua))
    duong_dan["b2"] = str(p2)

    cot_b3 = [
        c
        for c in ["countryiso3", "ten_quoc_gia", "nhom_thu_nhap", "year"]
        if c in bang_ghep.columns
    ]
    b3 = bo_pt.tong_hop(bang_ghep, theo=cot_b3)
    p3 = thu_muc_bang / "b3_bien_dong_theo_quoc_gia.csv"
    b3.to_csv(p3, index=False, encoding="utf-8")
    duong_dan["b3"] = str(p3)

    if "date" in bang_ghep.columns and "year" in bang_ghep.columns:
        _, chuoi_thang, _ = phan_tich_mua_vu_va_do_tre_thang(
            bang_ghep, cau_hinh=cau_hinh
        )
        if not chuoi_thang.empty:
            p4 = thu_muc_bang / "b4_chuoi_thang_va_mua_vu.csv"
            chuoi_thang.to_csv(p4, index=False, encoding="utf-8")
            duong_dan["b4"] = str(p4)

    return duong_dan


def xuat_tom_tat_json(
    ket_qua: dict[str, Any],
    duong_dan_json: Path | str = "ket_qua/tom_tat.json",
    thong_tin_bo_sung: dict[str, Any] | None = None,
) -> Path:
    """Xuất tệp tom_tat.json mã hóa UTF-8 với đầy đủ 13 khóa bắt buộc."""
    bo_sung = thong_tin_bo_sung or {}
    noi_dung: dict[str, Any] = {
        "nhom": bo_sung.get("nhom", ""),
        "thanh_vien": bo_sung.get("thanh_vien", []),
        "cau_hoi": bo_sung.get(
            "cau_hoi",
            "Biến động giá lương thực 2018-2025 và gánh nặng chi trả theo thu nhập",
        ),
        "nguon_du_lieu": bo_sung.get(
            "nguon_du_lieu", ["WFP Global Food Prices", "World Bank API"]
        ),
        "so_dong_tho": bo_sung.get("so_dong_tho", 0),
        "so_dong_sach": bo_sung.get("so_dong_sach", 0),
        "thong_ke_lam_sach": bo_sung.get("thong_ke_lam_sach", {}),
        "ket_qua": ket_qua,
        "hinh": bo_sung.get("hinh", []),
        "bang": bo_sung.get("bang", []),
        "seed": bo_sung.get("seed", 42),
        "phien_ban_python": sys.version.split()[0],
        "thoi_gian_chay_giay": bo_sung.get("thoi_gian_chay_giay", 0.0),
    }
    duong_dan = Path(duong_dan_json)
    duong_dan.parent.mkdir(parents=True, exist_ok=True)
    with open(duong_dan, "w", encoding="utf-8") as tep:
        json.dump(noi_dung, tep, ensure_ascii=False, indent=2, default=str)
    return duong_dan


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Hàm công khai vỏ mỏng gom nhóm thống kê mô tả qua BoPhanTichChiTra."""
    return BoPhanTichChiTra(cau_hinh={}).tong_hop(df, theo=theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Hàm công khai vỏ mỏng trả về đầy đủ bộ chỉ số trả lời câu hỏi đề tài."""
    bo_pt = BoPhanTichChiTra(cau_hinh={})
    ket_qua: dict[str, object] = dict(bo_pt.tinh_chi_so_cat_ngang(df))
    if "year" in df.columns:
        ket_qua.update(phan_tich_xu_huong_thoi_gian(df, cau_hinh={}))
    return ket_qua