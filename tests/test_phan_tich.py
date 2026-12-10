from pathlib import Path
import pandas as pd
import pytest

from gia_luong_thuc.lop_co_so import LoiDuLieuError, ThieuCotError
from gia_luong_thuc.phan_tich import BoPhanTichChiTra


def tao_bo_du_lieu_mau() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Tạo 3 bảng mẫu tính tay: AAA (50 & 75 ngày -> trung vị 62.5), BBB (10 ngày)."""
    bang_gia = pd.DataFrame(
        {
            "countryiso3": ["AAA", "AAA", "BBB", "BBB"],
            "date": ["2018-06-15", "2023-06-15", "2018-06-15", "2023-06-15"],
            "year": [2018, 2023, 2018, 2023],
            "nhom_hang": ["Gạo", "Gạo", "Gạo", "Gạo"],
            "mat_hang": ["Rice", "Rice", "Rice", "Rice"],
            "gia_usd_kg": [1.0, 1.5, 1.0, 1.0],
        }
    )

    bang_gni = pd.DataFrame(
        {
            "countryiso3": ["AAA", "AAA", "BBB", "BBB"],
            "year": [2018, 2023, 2018, 2023],
            "gni_usd_nam": [730.0, 730.0, 3650.0, 3650.0],
        }
    )

    bang_quoc_gia = pd.DataFrame(
        {
            "countryiso3": ["AAA", "BBB"],
            "ten_quoc_gia": ["Nước A", "Nước B"],
            "khu_vuc": ["Châu Phi", "Châu Á"],
            "nhom_thu_nhap": ["Low income", "Upper middle income"],
        }
    )
    return bang_gia, bang_gni, bang_quoc_gia


def test_ghep_hai_nguon_va_cong_thuc_tinh_tay() -> None:
    """Ca thường: khớp số ngày thu nhập tính tay, __len__ và __getitem__."""
    bang_gia, bang_gni, bang_quoc_gia = tao_bo_du_lieu_mau()
    bo_phan_tich = BoPhanTichChiTra(cau_hinh={})

    bang_ghep = bo_phan_tich.ghep_hai_nguon(bang_gia, bang_gni, bang_quoc_gia)

    assert len(bang_ghep) == len(bang_gia)
    assert len(bo_phan_tich) == 2

    dong_aaa_2018 = bang_ghep[
        (bang_ghep["countryiso3"] == "AAA") & (bang_ghep["year"] == 2018)
    ]
    assert float(dong_aaa_2018["ngay_thu_nhap_100kg"].iloc[0]) == pytest.approx(50.0)

    assert len(bo_phan_tich["AAA"]) == 2
    assert len(bo_phan_tich["Low income"]) == 2


def test_ghep_khong_nhan_ban_dong_khi_bang_gni_bi_trung() -> None:
    """Bất biến: bảng GNI có dòng trùng khóa nhưng sau ghép không nhân bản dòng."""
    bang_gia, bang_gni, bang_quoc_gia = tao_bo_du_lieu_mau()
    bang_gni_bi_trung = pd.concat([bang_gni, bang_gni.iloc[[0]]], ignore_index=True)

    bo_phan_tich = BoPhanTichChiTra(cau_hinh={})
    bang_ghep = bo_phan_tich.ghep_hai_nguon(bang_gia, bang_gni_bi_trung, bang_quoc_gia)

    assert len(bang_ghep) == len(bang_gia)