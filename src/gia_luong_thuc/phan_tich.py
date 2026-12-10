import logging
from pathlib import Path
import numpy as np
import pandas as pd

from gia_luong_thuc.lop_co_so import LoiDuLieuError, ThieuCotError

nhat_ky = logging.getLogger(__name__)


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

        raise KeyError(f"Không tìm thấy mã quốc gia hoặc nhóm thu nhập: '{khoa}'")

    def ghep_hai_nguon(
        self,
        bang_gia: pd.DataFrame,
        bang_gni: pd.DataFrame,
        bang_quoc_gia: pd.DataFrame,
    ) -> pd.DataFrame:
        """Ghép bảng giá WFP với GNI và danh mục quốc gia World Bank."""
        _kiem_tra_bang_va_cot(
            bang_gia, ["countryiso3", "year", "gia_usd_kg"], "bang_gia"
        )
        _kiem_tra_bang_va_cot(
            bang_gni, ["countryiso3", "year", "gni_usd_nam"], "bang_gni"
        )
        _kiem_tra_bang_va_cot(
            bang_quoc_gia,
            ["countryiso3", "ten_quoc_gia", "khu_vuc", "nhom_thu_nhap"],
            "bang_quoc_gia",
        )

        so_dong_trai = len(bang_gia)
        bang_gni_duy_nhat = bang_gni.drop_duplicates(subset=["countryiso3", "year"])
        bang_qg_duy_nhat = bang_quoc_gia.drop_duplicates(subset=["countryiso3"])

        bang_tam = pd.merge(
            bang_gia,
            bang_gni_duy_nhat[["countryiso3", "year", "gni_usd_nam"]],
            on=["countryiso3", "year"],
            how="left",
            validate="many_to_one",
        )
        bang_ghep = pd.merge(
            bang_tam,
            bang_qg_duy_nhat[
                ["countryiso3", "ten_quoc_gia", "khu_vuc", "nhom_thu_nhap"]
            ],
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

        mang_gia = bang_ghep["gia_usd_kg"].to_numpy(dtype=float)
        mang_gni = bang_ghep["gni_usd_nam"].to_numpy(dtype=float)
        dieu_kien_hop_le = (
            (mang_gni > 0) & np.isfinite(mang_gni) & np.isfinite(mang_gia)
        )
        mang_ngay_thu_nhap = np.where(
            dieu_kien_hop_le,
            (100.0 * mang_gia) / (mang_gni / 365.0),
            np.nan,
        )
        bang_ghep["ngay_thu_nhap_100kg"] = mang_ngay_thu_nhap

        self._bang_ghep = bang_ghep
        return bang_ghep.copy()