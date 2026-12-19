from __future__ import annotations

from pathlib import Path
from typing import Any

from .cau_hinh import CauHinhDuAn
from .lop_co_so import LoiDuLieuError

TEP_CAU_HINH = Path(__file__).resolve().parents[2] / "cau_hinh.yaml"


class BoLamSachGiaLuongThuc:
    """Dua bang gia WFP tho ve bang sach co gia USD/kg, theo quy tac trong cau hinh."""

    def __init__(self, cau_hinh: CauHinhDuAn) -> None:
        """Nhan cau hinh du an (quan he chua) va dung no o moi buoc.

        Tham so:
            cau_hinh: doi tuong CauHinhDuAn chua khoi 'lam_sach'.
        """
        self._cau_hinh = cau_hinh

    def __repr__(self) -> str:
        """Mo ta ngan gon bo lam sach cung khoa nghiep vu dang dung."""
        khoa = ", ".join(self.tham_so["khoa_nghiep_vu"])
        return f"BoLamSachGiaLuongThuc(khoa_nghiep_vu=[{khoa}])"

    @property
    def tham_so(self) -> dict[str, Any]:
        """Khoi tham so 'lam_sach' lay tu cau hinh.

        Tra ve:
            Tu dien tham so lam sach.

        Ngoai le:
            LoiDuLieuError: khi cau hinh khong co khoi 'lam_sach'.
        """
        khoi = self._cau_hinh.du_lieu.get("lam_sach")
        if not isinstance(khoi, dict):
            raise LoiDuLieuError("Cau hinh thieu khoi 'lam_sach'")
        return khoi

def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Lam sach bang gia luong thuc tho.

    Tham so:
        df: bang du lieu tho, khong bi sua.

    Tra ve:
        Bang sach moi, them cot year, he_so_kg va usdprice_kg.

    Ngoai le:
        LoiDuLieuError: khi bang rong hoac mot cot bat buoc toan gia tri thieu.
        ThieuCotError: khi thieu cot bat buoc.
    """
    return BoLamSachGiaLuongThuc(CauHinhDuAn.tu_tep(TEP_CAU_HINH)).lam_sach(df)    