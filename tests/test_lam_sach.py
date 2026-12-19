"""Kiem thu khau lam sach: ca bien, tinh bat bien dau vao va so lieu tinh tay.

Dap so tinh tay cua tests/du_lieu_mau/wfp_mau.csv (24 dong du lieu):
  - bo ma tong hop (WLD): 1 dong                      -> con 23
  - bo nhom non-food (Fuel): 1 dong                   -> con 22
  - gia tri thieu: admin1+admin2 (2), usdprice rong (1), lat+lon rong (2),
    usdprice = -1 (1)                                 -> 6 o
  - kieu sai: ngay 15/03/2020, price "1.5k", usdprice "abc", latitude "unknown" -> 4 o
  - bo dong khong co ngay hoac usdprice hop le: 4 dong -> con 18
  - danh muc chuan hoa (tren 18 dong): ten mat hang 13 o (Rice high 7, Rice low 2,
    Maize 1, Beans 1, Sorghum 2), don vi 2 o (" kg ", "Dozen"), pricetype 1 o,
    priceflag 1 o                                     -> 17 o
  - bo Wholesale: 1 dong                              -> con 17
  - ban ghi trung theo khoa nghiep vu: 3 dong         -> con 14
  - bo don vi khong quy doi duoc (Dozen): 1 dong      -> con 13
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.gia_luong_thuc.cau_hinh import CauHinhDuAn
from src.gia_luong_thuc.lam_sach import TEP_CAU_HINH, BoLamSachGiaLuongThuc

TEP_MAU = Path(__file__).parent / "du_lieu_mau" / "wfp_mau.csv"

THONG_KE_TINH_TAY = {
    "gia_tri_thieu": 6,
    "ban_ghi_trung": 3,
    "kieu_sai": 4,
    "danh_muc_chuan_hoa": 17,
}

# gia USD/kg tinh tay cua 13 dong con lai, theo thu tu trong tep
GIA_KG_TINH_TAY = [
    0.80, 0.60, 0.52, 1.30 / 0.92, 0.50, 1.04, 0.82, 0.54, 0.86, 0.40, 0.83, 0.41, 0.61,
]


def doc_mau_chuoi() -> pd.DataFrame:
    """Doc tep mau, moi o la chuoi (truong hop xau nhat: HXL lam moi cot thanh object)."""
    return pd.read_csv(TEP_MAU, dtype=str, keep_default_na=False)


def doc_mau_mac_dinh() -> pd.DataFrame:
    """Doc tep mau bang pandas mac dinh (cot so lan chuoi kieu hon hop)."""
    return pd.read_csv(TEP_MAU)


def lam_bang(**thay_doi) -> pd.DataFrame:
    """Lap lai dong dau cua tep mau, moi tham so la mot danh sach gia tri cho mot cot."""
    so_dong = len(next(iter(thay_doi.values())))
    bang = doc_mau_chuoi().iloc[[0] * so_dong].reset_index(drop=True)
    for cot, gia_tri in thay_doi.items():
        bang[cot] = gia_tri
    return bang


def bo_lam_sach() -> BoLamSachGiaLuongThuc:
    return BoLamSachGiaLuongThuc(CauHinhDuAn.tu_tep(TEP_CAU_HINH))