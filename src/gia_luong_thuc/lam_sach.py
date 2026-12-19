from __future__ import annotations
import logging
from pathlib import Path
from typing import Any
import pandas as pd

from .cau_hinh import CauHinhDuAn
from .lop_co_so import LoiDuLieuError, ThieuCotError

nhat_ky = logging.getLogger(__name__)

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

    def lam_sach(self, df: pd.DataFrame) -> pd.DataFrame:
        """Lam sach bang gia WFP tho, khong sua bang dau vao.

        Tham so:
            df: bang du lieu tho (cot theo luoc do WFP).

        Tra ve:
            Bang sach, them cot year, he so kg va gia USD/kg.

        Ngoai le:
            LoiDuLieuError: khi bang rong, mot cot bat buoc toan thieu, hoac khong con dong.
            ThieuCotError: khi thieu cot bat buoc.
        """
        return self._chay(df)

    def _chay(self, df: pd.DataFrame) -> pd.DataFrame:
        """Chay chuoi buoc lam sach va tra ve bang sach."""
        self._kiem_tra_dau_vao(df)
        nhat_ky.info("Bat dau lam sach %r: %d dong vao", self, len(df))
        bang = self._chuan_bi(df)
        nhat_ky.info("Lam sach xong: %d dong vao, %d dong ra", len(df), len(bang))
        return bang.reset_index(drop=True)

    def _kiem_tra_dau_vao(self, df: pd.DataFrame) -> None:
        """Bao loi khi bang rong hoac thieu cot bat buoc."""
        if not isinstance(df, pd.DataFrame) or len(df) == 0:
            raise LoiDuLieuError("Bang du lieu rong")
        thieu = [c for c in self.tham_so["cot_bat_buoc"] if c not in df.columns]
        if thieu:
            raise ThieuCotError("Thieu cot bat buoc: " + ", ".join(thieu))

    def _chuan_bi(self, df: pd.DataFrame) -> pd.DataFrame:
        """Sao chep bang, cat khoang trang, doi chuoi rong thanh thieu, bao cot toan thieu."""
        bang = df.reset_index(drop=True).copy()
        for ten in bang.columns:
            cot = bang[ten]
            if pd.api.types.is_numeric_dtype(cot) or pd.api.types.is_datetime64_any_dtype(cot):
                continue
            chuoi = cot.astype("string").str.strip()
            bang[ten] = chuoi.mask((chuoi == "").fillna(False))
        for ten in self.tham_so["cot_bat_buoc"]:
            if bang[ten].isna().all():
                raise LoiDuLieuError(f"Cot '{ten}' toan gia tri thieu")
        return bang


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

def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    """Thong ke so o hoac dong da xu ly trong khau lam sach.

    Tham so:
        truoc: bang tho truoc khi lam sach.
        sau: bang sau khi lam sach.

    Tra ve:
        Tu dien dung bon khoa gia_tri_thieu, ban_ghi_trung, kieu_sai,
        danh_muc_chuan_hoa, moi khoa la mot so nguyen.

    Ngoai le:
        LoiDuLieuError: khi bang truoc rong hoac mot cot bat buoc toan gia tri thieu.
        ThieuCotError: khi bang truoc thieu cot bat buoc.
    """
    return BoLamSachGiaLuongThuc(CauHinhDuAn.tu_tep(TEP_CAU_HINH)).thong_ke(truoc, sau)
