from __future__ import annotations
import logging
from pathlib import Path
from typing import Any
import pandas as pd
import numpy as np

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

    def _loc_ma_tong_hop(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Bo dong co ma quoc gia la nhom tong hop khu vuc."""
        cot = self.tham_so["cot"]["quoc_gia"]
        giu = ~bang[cot].isin(self.tham_so["ma_tong_hop"])
        nhat_ky.info("Loc ma tong hop: loai %d dong", int((~giu).sum()))
        return bang[giu]

    def _loc_ngoai_pham_vi(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Bo nhom hang khong phai luong thuc."""
        cot_nhom = self.tham_so["cot"]["nhom"]
        giu = ~bang[cot_nhom].str.lower().isin(self.tham_so["nhom_loai"])
        nhat_ky.info("Bo nhom hang ngoai pham vi: %d dong", int((~giu).sum()))
        return bang[giu]

    def _dem_o_thieu(self, bang: pd.DataFrame) -> int:
        """Dem o thieu o cac cot cau hinh chi dinh (truoc khi ep kieu)."""
        cot = [c for c in self.tham_so["cot_thieu"] if c in bang.columns]
        return int(bang[cot].isna().sum().sum())

    def _ep_kieu(self, bang: pd.DataFrame) -> tuple[pd.DataFrame, int]:
        """Ep cot ngay va cot so ve dung kieu; dem o khong ep duoc."""
        bang = bang.copy()
        tham_so = self.tham_so
        sai = 0
        cot_ngay = tham_so["cot"]["ngay"]
        goc = bang[cot_ngay]
        if pd.api.types.is_datetime64_any_dtype(goc):
            moi = goc
        else:
            moi = pd.to_datetime(goc, format=tham_so["dinh_dang_ngay"], errors="coerce")
        sai += int((goc.notna() & moi.isna()).sum())
        bang[cot_ngay] = moi
        for ten in tham_so["cot_so"]:
            if ten not in bang.columns:
                continue
            goc = bang[ten]
            if pd.api.types.is_numeric_dtype(goc):
                moi = goc.astype("float64")
            else:
                dang_obj = goc.astype("object").where(goc.notna(), np.nan)
                moi = pd.to_numeric(dang_obj, errors="coerce").astype("float64")
            sai += int((goc.notna() & moi.isna()).sum())
            bang[ten] = moi
        return bang, sai

    def _loai_dong_khong_dung_duoc(self, bang: pd.DataFrame) -> tuple[pd.DataFrame, int]:
        """Bo dong khong co ngay hoac gia USD hop le; dien nhan cho dia danh thieu."""
        cot = self.tham_so["cot"]
        gia = bang[cot["gia_usd"]]
        khong_duong = int((gia <= 0).sum())
        hop_le = bang[cot["ngay"]].notna() & gia.notna() & (gia > 0)
        nhat_ky.info("Bo dong thieu ngay hoac gia USD khong hop le: %d dong",
                     int((~hop_le).sum()))
        bang = bang[hop_le].copy()
        for ten in self.tham_so["cot_dia_danh"]:
            if ten in bang.columns:
                bang[ten] = bang[ten].fillna(self.tham_so["nhan_khong_ro"])
        return bang, khong_duong

    def _chay(self, df: pd.DataFrame) -> pd.DataFrame:
        """Chay chuoi buoc lam sach va tra ve bang sach."""
        self._kiem_tra_dau_vao(df)
        nhat_ky.info("Bat dau lam sach %r: %d dong vao", self, len(df))
        bang = self._chuan_bi(df)
        bang = self._loc_ma_tong_hop(bang)
        bang = self._loc_ngoai_pham_vi(bang)
        thieu = self._dem_o_thieu(bang)
        bang, kieu_sai = self._ep_kieu(bang)
        bang, gia_khong_duong = self._loai_dong_khong_dung_duoc(bang)
        if bang.empty:
            raise LoiDuLieuError("Khong con dong nao sau khi lam sach")
        nhat_ky.info("Lam sach xong: %d dong vao, %d dong ra", len(df), len(bang))
        return bang.reset_index(drop=True)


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
