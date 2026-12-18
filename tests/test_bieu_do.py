from pathlib import Path
import pandas as pd
import pytest

from gia_luong_thuc.bieu_do import BoVeBieuDo
from gia_luong_thuc.lop_co_so import LoiDuLieuError
from gia_luong_thuc.phan_tich import BoPhanTichChiTra


def tao_bo_phan_tich_mau() -> BoPhanTichChiTra:
    """Tạo đối tượng BoPhanTichChiTra đã ghép sẵn bảng mẫu cho 2 giai đoạn."""
    bang_gia = pd.DataFrame(
        {
            "countryiso3": ["AAA", "AAA", "BBB", "BBB"],
            "date": ["2018-06-15", "2024-06-15", "2018-06-15", "2024-06-15"],
            "year": [2018, 2024, 2018, 2024],
            "nhom_hang": ["Gạo", "Gạo", "Ngô", "Ngô"],
            "mat_hang": ["Rice", "Rice", "Maize", "Maize"],
            "gia_usd_kg": [1.0, 1.5, 0.8, 1.0],
        }
    )
    bang_gni = pd.DataFrame(
        {
            "countryiso3": ["AAA", "AAA", "BBB", "BBB"],
            "year": [2018, 2024, 2018, 2024],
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

    bo_phan_tich = BoPhanTichChiTra(cau_hinh={})
    bo_phan_tich.ghep_hai_nguon(bang_gia, bang_gni, bang_quoc_gia)
    return bo_phan_tich


def test_ve_bieu_do_tao_du_bon_tep_png(tmp_path: Path) -> None:
    """Ca thường: truyền BoPhanTichChiTra, tạo đủ 4 tệp PNG không rỗng."""
    bo_phan_tich = tao_bo_phan_tich_mau()
    bo_ve = BoVeBieuDo(cau_hinh={"dpi_bieu_do": 150})

    danh_sach_tep = bo_ve.ve_bieu_do(bo_phan_tich, thu_muc_hinh=tmp_path)

    assert len(danh_sach_tep) == 4
    for duong_dan_tep in danh_sach_tep:
        assert duong_dan_tep.exists()
        assert duong_dan_tep.stat().st_size > 0


def test_ve_bieu_do_bang_rong_phat_loi(tmp_path: Path) -> None:
    """Ca biên: truyền bảng rỗng phải phát LoiDuLieuError."""
    bo_ve = BoVeBieuDo(cau_hinh={"dpi_bieu_do": 150})
    bang_rong = pd.DataFrame()

    with pytest.raises(LoiDuLieuError):
        bo_ve.ve_bieu_do(bang_rong, thu_muc_hinh=tmp_path)