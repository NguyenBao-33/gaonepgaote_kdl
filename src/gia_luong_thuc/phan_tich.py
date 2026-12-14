import logging
from pathlib import Path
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


def _kiem_tra_bang_va_cot(
    bang: pd.DataFrame,
    danh_sach_cot: list[str],
    ten_bang: str,
) -> None:
    """Kiểm tra bảng không rỗng và chứa đủ các cột bắt buộc."""
    if bang is None or len(bang) == 0:
        raise LoiDuLieuError(f"Bảng dữ liệu '{ten_bang}' đang rỗng.")

    cot_thieu = []
    for ten_cot in danh_sach_cot:
        if ten_cot not in bang.columns:
            cot_thieu.append(ten_cot)

    if len(cot_thieu) > 0:
        raise ThieuCotError(f"Bảng '{ten_bang}' thiếu các cột bắt buộc: {cot_thieu}")


def _chuan_hoa_bang_gia(bang_gia: pd.DataFrame) -> pd.DataFrame:
    """Chuẩn hóa tên cột bảng giá WFP để tương thích dữ liệu sạch thực tế."""
    if bang_gia is None or len(bang_gia) == 0:
        raise LoiDuLieuError("Bảng dữ liệu 'bang_gia' đang rỗng.")

    bang = bang_gia.copy(deep=False)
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

    bang = bang_gni.copy(deep=False)
    if "gni_usd_nam" not in bang.columns and "gni_per_capita" in bang.columns:
        bang["gni_usd_nam"] = bang["gni_per_capita"]
    return bang


class BoPhanTichChiTra:
    """Hợp nhất dữ liệu WFP - World Bank và tính các chỉ số gánh nặng chi trả."""

    def __init__(self, cau_hinh: object) -> None:
        self.cau_hinh = cau_hinh
        self._bang_ghep = pd.DataFrame()

    @property
    def bang_ghep(self) -> pd.DataFrame:
        """Trả về bản sao bảng đã ghép để bảo toàn dữ liệu bên trong đối tượng."""
        return self._bang_ghep.copy()

    def __len__(self) -> int:
        """Trả về số quốc gia có đủ số liệu gánh nặng hợp lệ sau khi ghép."""
        if len(self._bang_ghep) == 0:
            return 0
        if "ngay_thu_nhap_100kg" not in self._bang_ghep.columns:
            return 0
        bang_hop_le = self._bang_ghep.dropna(subset=["ngay_thu_nhap_100kg"])
        return int(bang_hop_le["countryiso3"].nunique())

    def __getitem__(self, khoa: str) -> pd.DataFrame:
        """Lọc nhanh bảng đã ghép theo mã quốc gia ISO-3 hoặc nhóm thu nhập."""
        if len(self._bang_ghep) == 0:
            raise KeyError("Chưa có bảng dữ liệu sau khi ghép để truy vấn.")

        ket_qua_quoc_gia = self._bang_ghep[self._bang_ghep["countryiso3"] == khoa]
        if len(ket_qua_quoc_gia) > 0:
            return ket_qua_quoc_gia.copy()

        ket_qua_nhom = self._bang_ghep[self._bang_ghep["nhom_thu_nhap"] == khoa]
        if len(ket_qua_nhom) > 0:
            return ket_qua_nhom.copy()

        if khoa in BAN_DO_NHOM_THU_NHAP:
            ten_day_du = BAN_DO_NHOM_THU_NHAP[khoa]
            ket_qua_nhom = self._bang_ghep[
                self._bang_ghep["nhom_thu_nhap"] == ten_day_du
            ]
            if len(ket_qua_nhom) > 0:
                return ket_qua_nhom.copy()

        raise KeyError(f"Không tìm thấy mã quốc gia hoặc nhóm thu nhập: '{khoa}'")

    def ghep_hai_nguon(
        self,
        bang_gia: pd.DataFrame,
        bang_gni: pd.DataFrame,
        bang_quoc_gia: pd.DataFrame | None = None,
    ) -> pd.DataFrame:
        """Ghép bảng giá WFP với bảng World Bank (dạng gộp 1 bảng hoặc tách 2 bảng)."""
        bang_gia_chuan = _chuan_hoa_bang_gia(bang_gia)
        bang_gni_chuan = _chuan_hoa_bang_gni(bang_gni)
        bang_qg_nguon = bang_gni_chuan if bang_quoc_gia is None else bang_quoc_gia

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
        bang_gni_duy_nhat = bang_gni_chuan.drop_duplicates(
            subset=["countryiso3", "year"]
        )
        bang_qg_duy_nhat = (
            bang_qg_nguon[
                ["countryiso3", "ten_quoc_gia", "khu_vuc", "nhom_thu_nhap"]
            ]
            .drop_duplicates(subset=["countryiso3"])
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
                f"Số dòng bị lệch sau ghép: trước={so_dong_trai}, sau={len(bang_ghep)}"
            )

        so_khong_khop = int(bang_ghep["gni_usd_nam"].isna().sum())
        ty_le_khong_khop = (so_khong_khop / so_dong_trai) * 100.0
        nhat_ky.info(
            "Ghép bảng xong: trái=%d, phải_gni=%d, sau_ghép=%d, không_khớp=%d (%.2f%%)",
            so_dong_trai,
            len(bang_gni_duy_nhat),
            len(bang_ghep),
            so_khong_khop,
            ty_le_khong_khop,
        )

        mang_gia = pd.to_numeric(
            bang_ghep["gia_usd_kg"], errors="coerce"
        ).to_numpy(dtype=float)
        mang_gni = pd.to_numeric(
            bang_ghep["gni_usd_nam"], errors="coerce"
        ).to_numpy(dtype=float)
        dieu_kien_hop_le = (
            (mang_gia > 0)
            & (mang_gni > 0)
            & np.isfinite(mang_gni)
            & np.isfinite(mang_gia)
        )
        with np.errstate(divide="ignore", invalid="ignore"):
            mang_ngay_thu_nhap = np.where(
                dieu_kien_hop_le,
                (100.0 * mang_gia) / (mang_gni / 365.0),
                np.nan,
            )
        bang_ghep["ngay_thu_nhap_100kg"] = mang_ngay_thu_nhap

        self._bang_ghep = bang_ghep
        return bang_ghep.copy()

    def tong_hop(self, bang_du_lieu: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
        """Tổng hợp thống kê mô tả (trung vị, Q1, Q3, độ lệch chuẩn, số quan sát)."""
        cot_can_kiem_tra = ["gia_usd_kg", "ngay_thu_nhap_100kg"]
        for ten_cot in theo:
            cot_can_kiem_tra.append(ten_cot)
        _kiem_tra_bang_va_cot(bang_du_lieu, cot_can_kiem_tra, "bang_du_lieu")

        def tinh_q1(chuoi: pd.Series) -> float:
            return float(chuoi.quantile(0.25))

        def tinh_q3(chuoi: pd.Series) -> float:
            return float(chuoi.quantile(0.75))

        bang_ket_qua = (
            bang_du_lieu.groupby(theo, dropna=False)
            .agg(
                so_quan_sat=("gia_usd_kg", "count"),
                gia_trung_vi=("gia_usd_kg", "median"),
                ngay_thu_nhap_trung_vi=("ngay_thu_nhap_100kg", "median"),
                ngay_thu_nhap_q1=("ngay_thu_nhap_100kg", tinh_q1),
                ngay_thu_nhap_q3=("ngay_thu_nhap_100kg", tinh_q3),
                ngay_thu_nhap_do_lech=("ngay_thu_nhap_100kg", "std"),
            )
            .reset_index()
        )
        return bang_ket_qua

    def tinh_chi_so_cat_ngang(self, bang_ghep: pd.DataFrame) -> dict:
        """Tính chỉ số gánh nặng theo nhóm thu nhập và tương quan mô tả GNI."""
        _kiem_tra_bang_va_cot(
            bang_ghep,
            ["countryiso3", "gni_usd_nam", "nhom_thu_nhap", "ngay_thu_nhap_100kg"],
            "bang_ghep",
        )

        bang_hop_le = bang_ghep.dropna(subset=["ngay_thu_nhap_100kg", "nhom_thu_nhap"])
        if len(bang_hop_le) == 0:
            raise LoiDuLieuError("Không có bản ghi hợp lệ để tính chỉ số cắt ngang.")

        trung_vi_theo_nhom = bang_hop_le.groupby("nhom_thu_nhap")[
            "ngay_thu_nhap_100kg"
        ].median()

        chi_tiet_nhom = {}
        for ten_nhom, gia_tri in trung_vi_theo_nhom.items():
            chi_tiet_nhom[str(ten_nhom)] = round(float(gia_tri), 2)

        ngay_thap = float(
            trung_vi_theo_nhom.get(
                "Low income", trung_vi_theo_nhom.get("LIC", np.nan)
            )
        )
        ngay_tb_cao = float(
            trung_vi_theo_nhom.get(
                "Upper middle income", trung_vi_theo_nhom.get("UMC", np.nan)
            )
        )
        if np.isfinite(ngay_thap) and np.isfinite(ngay_tb_cao) and ngay_tb_cao > 0:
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
        if len(bang_cap_qg) >= 2:
            tuong_quan = round(
                float(bang_cap_qg["gni_trung_vi"].corr(bang_cap_qg["ngay_trung_vi"])),
                4,
            )
        else:
            tuong_quan = None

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

        thu_muc_bang = thu_muc_ket_qua / "bang"
        thu_muc_bang.mkdir(parents=True, exist_ok=True)
        duong_dan_luu = thu_muc_bang / "b2_ganh_nang_theo_nhom_thu_nhap.csv"
        bang_b2.to_csv(duong_dan_luu, index=False)
        return duong_dan_luu