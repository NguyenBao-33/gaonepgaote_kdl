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
import pytest
import pandas as pd
import numpy as np
import json

from src.gia_luong_thuc.cau_hinh import CauHinhDuAn
from src.gia_luong_thuc.lam_sach import (TEP_CAU_HINH, BoLamSachGiaLuongThuc, lam_sach,
                                         lam_sach_world_bank, luu_du_lieu_sach,
                                         thong_ke_lam_sach)
from src.gia_luong_thuc.lop_co_so import LoiDuLieuError, ThieuCotError

TEP_MAU = Path(__file__).parent / "data" / "wfp_mau.csv"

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

def test_lam_sach_bang_rong():
    mau = doc_mau_chuoi()
    with pytest.raises(LoiDuLieuError):
        lam_sach(mau.iloc[0:0])


def test_lam_sach_thieu_cot_bat_buoc():
    mau = doc_mau_chuoi().drop(columns=["usdprice"])
    with pytest.raises(ThieuCotError):
        lam_sach(mau)


def test_lam_sach_cot_toan_thieu():
    mau = doc_mau_chuoi()
    mau["usdprice"] = ""
    with pytest.raises(LoiDuLieuError):
        lam_sach(mau)


def test_lam_sach_khong_sua_df_goc():
    truoc = doc_mau_chuoi()
    ban_sao = truoc.copy(deep=True)
    lam_sach(truoc)
    pd.testing.assert_frame_equal(truoc, ban_sao)


def lam_bang(**thay_doi) -> pd.DataFrame:
    """Lap lai dong dau cua tep mau, moi tham so la mot danh sach gia tri cho mot cot."""
    so_dong = len(next(iter(thay_doi.values())))
    bang = doc_mau_chuoi().iloc[[0] * so_dong].reset_index(drop=True)
    for cot, gia_tri in thay_doi.items():
        bang[cot] = gia_tri
    return bang


def bo_lam_sach() -> BoLamSachGiaLuongThuc:
    return BoLamSachGiaLuongThuc(CauHinhDuAn.tu_tep(TEP_CAU_HINH))

def test_lam_sach_cau_hinh_thieu_khoi(tmp_path):
    tep = tmp_path / "cau_hinh.yaml"
    tep.write_text("du_lieu: {}\nworld_bank: {}\n", encoding="utf-8")
    with pytest.raises(LoiDuLieuError):
        BoLamSachGiaLuongThuc(CauHinhDuAn.tu_tep(tep)).lam_sach(doc_mau_chuoi())

def test_lam_sach_bo_nhom_khong_phai_luong_thuc():
    bang = lam_bang(category=["non-food", "cereals and tubers"], commodity_id=["1", "2"])
    assert list(bo_lam_sach().lam_sach(bang)["commodity_id"]) == ["2"]


def test_lam_sach_giu_dong_thieu_dia_danh():
    sau = lam_sach(doc_mau_chuoi())
    herat = sau[sau["market"] == "Herat"]
    assert len(herat) == 1
    assert herat["admin1"].iloc[0] == "khong_ro"
    assert herat["admin2"].iloc[0] == "khong_ro"

@pytest.mark.parametrize("chuoi, ky_vong", [
    ("500 G", (500.0 * 0.001, "kg")),
    ("50 KG", (50.0, "kg")),
    ("100 KG", (100.0, "kg")),
    ("KG", (1.0, "kg")),
    ("L", (1.0, "l")),
    ("1.5 kg", (1.5, "kg")),
    ("Dozen", None),
    ("", None),
])
def test_tach_he_so_don_vi_cac_dinh_dang(chuoi, ky_vong):
    quy_tac = CauHinhDuAn.tu_tep(TEP_CAU_HINH).du_lieu["lam_sach"]["don_vi"]
    ket_qua = BoLamSachGiaLuongThuc.tach_he_so_don_vi(chuoi, quy_tac)
    if ky_vong is None:
        assert ket_qua is None
    else:
        assert ket_qua[1] == ky_vong[1]
        assert ket_qua[0] == pytest.approx(ky_vong[0])


def test_lam_sach_doi_lit_va_pound_sang_kg():
    bang = lam_bang(commodity=["Oil (palm)", "Milk", "Sugar"], commodity_id=["1", "2", "3"],
                    unit=["5 L", "L", "100 Pounds"], usdprice=["4.6", "1.03", "45.359237"])
    sau = bo_lam_sach().lam_sach(bang)
    np.testing.assert_allclose(sau["usdprice_kg"].to_numpy(), [1.0, 1.0, 1.0])

@pytest.mark.parametrize("ten, ky_vong", [
    ("Rice (imported)", "Rice"),
    ("Rice (paddy)", "Rice (paddy)"),
    ("Rice (ordinary, unmilled)", "Rice (ordinary, unmilled)"),
    ("Maize (white)", "Maize"),
    ("Maize flour", "Maize flour"),
    ("Maize meal (local)", "Maize meal (local)"),
    ("Beans (niebe, white)", "Beans"),
    ("Beans (green, fresh)", "Beans (green, fresh)"),
    ("Beans leaves", "Beans leaves"),
    ("Sorghum flour", "Sorghum flour"),
    ("Wheat flour (local)", "Wheat flour"),
    ("Wheat (white)", "Wheat"),
])
def test_lam_sach_gop_ten_mat_hang(ten, ky_vong):
    sau = bo_lam_sach().lam_sach(lam_bang(commodity=[ten]))
    assert sau["commodity"].iloc[0] == ky_vong

def test_lam_sach_uu_tien_actual_hon_aggregate():
    sau = lam_sach(doc_mau_chuoi())
    lua = sau[(sau["commodity"] == "Rice") & (sau["market"] == "Kabul")
              & (sau["date"] == pd.Timestamp("2020-02-15"))]
    assert len(lua) == 1
    assert lua["priceflag"].iloc[0] == "actual"
    assert lua["usdprice"].iloc[0] == pytest.approx(0.82)


def test_lam_sach_uu_tien_co_gia_kep():
    bang = lam_bang(priceflag=["aggregate", "actual,aggregate"], usdprice=["1", "2"])
    assert list(bo_lam_sach().lam_sach(bang)["usdprice"]) == [2.0]

def test_lam_sach_bo_gia_usd_hong():
    bang = lam_bang(countryiso3=["ZWE", "ZWE"], currency=["ZWL", "USD"],
                    commodity_id=["1", "2"])
    assert list(bo_lam_sach().lam_sach(bang)["currency"]) == ["USD"]


def test_thong_ke_lam_sach_khop_so_tinh_tay():
    truoc = doc_mau_chuoi()
    sau = lam_sach(truoc)
    assert thong_ke_lam_sach(truoc, sau) == THONG_KE_TINH_TAY


def test_thong_ke_lam_sach_bon_khoa_so_nguyen():
    truoc = doc_mau_chuoi()
    ket_qua = thong_ke_lam_sach(truoc, lam_sach(truoc))
    assert list(ket_qua) == ["gia_tri_thieu", "ban_ghi_trung", "kieu_sai",
                             "danh_muc_chuan_hoa"]
    assert all(type(v) is int for v in ket_qua.values())


def test_thong_ke_lam_sach_bang_rong():
    mau = doc_mau_chuoi()
    with pytest.raises(LoiDuLieuError):
        thong_ke_lam_sach(mau.iloc[0:0], mau.iloc[0:0])


def test_lam_sach_so_dong_va_gia_kg():
    sau = lam_sach(doc_mau_chuoi())
    assert len(sau) == 13
    np.testing.assert_allclose(sau["usdprice_kg"].to_numpy(), GIA_KG_TINH_TAY, rtol=1e-9)
    assert sau["year"].eq(2020).all()
    assert "WLD" not in set(sau["countryiso3"])
    assert set(sau["pricetype"]) == {"Retail"}


def test_lam_sach_goi_hai_lan_bang_nhau():
    truoc = doc_mau_chuoi()
    pd.testing.assert_frame_equal(lam_sach(truoc), lam_sach(truoc))


def test_lam_sach_doc_chuoi_va_doc_mac_dinh_giong_nhau():
    a, b = doc_mau_chuoi(), doc_mau_mac_dinh()
    np.testing.assert_allclose(lam_sach(a)["usdprice_kg"].to_numpy(),
                               lam_sach(b)["usdprice_kg"].to_numpy(), rtol=1e-9)
    assert thong_ke_lam_sach(a, lam_sach(a)) == thong_ke_lam_sach(b, lam_sach(b))


@pytest.mark.parametrize("co_usd, co_zwl", [("actual", "aggregate"), ("aggregate", "actual")])
def test_thong_ke_lam_sach_dem_trung_hai_tien_te(co_usd, co_zwl):
    bang = lam_bang(countryiso3=["ZWE", "ZWE"], currency=["USD", "ZWL"],
                    priceflag=[co_usd, co_zwl], usdprice=["1", "0.001"])
    sau = bo_lam_sach().lam_sach(bang)
    assert list(sau["currency"]) == ["USD"]
    assert bo_lam_sach().thong_ke(bang, sau)["ban_ghi_trung"] == 1

# ----- Du lieu World Bank va ghi tep -----

def doc_wb(ten: str) -> pd.DataFrame:
    tep = TEP_MAU.parent / f"wb_{ten}.json"
    return pd.json_normalize(json.loads(tep.read_text(encoding="utf-8")))


@pytest.fixture
def ba_bang():
    return doc_wb("country"), doc_wb("gni"), doc_wb("gdp")


def gia_tri_wb(bang, nuoc, nam, cot):
    return bang.set_index(["countryiso3", "year"]).loc[(nuoc, nam), cot]


def test_lam_sach_world_bank_bo_dong_tong_hop(ba_bang):
    assert set(lam_sach_world_bank(*ba_bang)["countryiso3"]) == {"VNM", "YEM"}


def test_lam_sach_world_bank_khoa_khong_trung(ba_bang):
    sau = lam_sach_world_bank(*ba_bang)
    assert len(sau) == 2 * 8
    assert not sau.duplicated(["countryiso3", "year"]).any()
    assert sau["year"].dtype == "int64"
    assert sau["year"].between(2018, 2025).all()


def test_lam_sach_world_bank_giu_o_thieu(ba_bang):
    sau = lam_sach_world_bank(*ba_bang)
    assert gia_tri_wb(sau, "VNM", 2023, "gni_per_capita") == 4000
    assert pd.isna(gia_tri_wb(sau, "YEM", 2020, "gni_per_capita"))
    # khong tu lay GDP dien thay GNI
    assert gia_tri_wb(sau, "YEM", 2023, "gdp_per_capita") == 500
    assert pd.isna(gia_tri_wb(sau, "YEM", 2023, "gni_per_capita"))


def test_lam_sach_world_bank_cat_khoang_trang(ba_bang):
    sau = lam_sach_world_bank(*ba_bang)
    assert gia_tri_wb(sau, "VNM", 2020, "khu_vuc") == "East Asia & Pacific"
    assert gia_tri_wb(sau, "VNM", 2020, "nhom_thu_nhap") == "LMC"


def test_lam_sach_world_bank_khong_sua_dau_vao(ba_bang):
    ban_sao = [b.copy() for b in ba_bang]
    lam_sach_world_bank(*ba_bang)
    for truoc, sau in zip(ban_sao, ba_bang):
        pd.testing.assert_frame_equal(truoc, sau)


def test_lam_sach_world_bank_khoa_trung(ba_bang):
    quoc_gia, gni, gdp = ba_bang
    with pytest.raises(LoiDuLieuError):
        lam_sach_world_bank(quoc_gia, pd.concat([gni, gni.iloc[[0]]]), gdp)


def test_lam_sach_world_bank_thieu_cot(ba_bang):
    quoc_gia, gni, gdp = ba_bang
    with pytest.raises(ThieuCotError):
        lam_sach_world_bank(quoc_gia.drop(columns="region.id"), gni, gdp)


def test_lam_sach_world_bank_bang_rong(ba_bang):
    quoc_gia, gni, gdp = ba_bang
    with pytest.raises(LoiDuLieuError):
        lam_sach_world_bank(quoc_gia, gni.iloc[0:0], gdp)

def test_luu_du_lieu_sach_ghi_du_dong(ba_bang, tmp_path):
    sau = lam_sach_world_bank(*ba_bang)
    duong_dan = luu_du_lieu_sach(sau, "wb.csv", tmp_path / "processed")
    assert duong_dan.exists()
    assert len(pd.read_csv(duong_dan)) == len(sau)


def test_luu_du_lieu_sach_bang_rong(tmp_path):
    with pytest.raises(LoiDuLieuError):
        luu_du_lieu_sach(pd.DataFrame(), "rong.csv", tmp_path)