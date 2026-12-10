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