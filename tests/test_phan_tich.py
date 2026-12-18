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


def test_tinh_chi_so_cat_ngang_va_xuat_b2(tmp_path: Path) -> None:
    """Kiểm tra tỷ số chênh lệch Low / Upper middle (62.5 / 10 = 6.25) và xuất b2."""
    bang_gia, bang_gni, bang_quoc_gia = tao_bo_du_lieu_mau()
    bo_phan_tich = BoPhanTichChiTra(cau_hinh={})
    bang_ghep = bo_phan_tich.ghep_hai_nguon(bang_gia, bang_gni, bang_quoc_gia)

    chi_so = bo_phan_tich.tinh_chi_so_cat_ngang(bang_ghep)
    assert chi_so["ty_so_chenh_lech_thap_tren_tb_cao"] == pytest.approx(6.25)
    assert chi_so["tuong_quan_gni_va_ngay_thu_nhap"] == pytest.approx(-1.0)

    tep_b2 = bo_phan_tich.xuat_bang_nhom_thu_nhap(bang_ghep, thu_muc_ket_qua=tmp_path)
    assert tep_b2.exists()
    assert tep_b2.stat().st_size > 0


def test_tong_hop_cot_khong_ton_tai_phat_thieu_cot_error() -> None:
    """Ca biên: truyền tên cột gom nhóm không tồn tại phải phát ThieuCotError."""
    bang_gia, bang_gni, bang_quoc_gia = tao_bo_du_lieu_mau()
    bo_phan_tich = BoPhanTichChiTra(cau_hinh={})
    bang_ghep = bo_phan_tich.ghep_hai_nguon(bang_gia, bang_gni, bang_quoc_gia)

    with pytest.raises(ThieuCotError):
        bo_phan_tich.tong_hop(bang_ghep, theo=["cot_khong_ton_tai"])

    with pytest.raises(KeyError):
        _ = bo_phan_tich["MA_KHONG_TON_TAI"]


def test_bang_rong_phat_loi_du_lieu_error() -> None:
    """Ca biên: truyền bảng rỗng phải phát LoiDuLieuError."""
    bo_phan_tich = BoPhanTichChiTra(cau_hinh={})
    bang_rong = pd.DataFrame()

    with pytest.raises(LoiDuLieuError):
        bo_phan_tich.tinh_chi_so_cat_ngang(bang_rong)