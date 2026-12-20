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


def test_contains_repr_va_kiem_toan_khop_nguon() -> None:
    """Kiểm tra __contains__, __repr__ và báo cáo trùng khóa khi ghép."""
    bang_gia, bang_gni, bang_quoc_gia = tao_bo_du_lieu_mau()
    bang_gni_trung = pd.concat([bang_gni, bang_gni.iloc[[0]]], ignore_index=True)
    bo_pt = BoPhanTichChiTra(cau_hinh={})
    bo_pt.ghep_hai_nguon(bang_gia, bang_gni_trung, bang_quoc_gia)

    assert "AAA" in bo_pt
    assert "LIC" in bo_pt
    assert "Low income" in bo_pt
    assert "ZZZ" not in bo_pt
    assert "so_quoc_gia=2" in repr(bo_pt)
    bao_cao = bo_pt.kiem_toan_khop_nguon()
    assert bao_cao["so_trung_gni_da_loc"] == 1
    assert bao_cao["so_dong_khong_khop_gni"] == 0


def test_corr_du_lieu_khong_doi_tra_ve_none() -> None:
    """Ca biên: GNI hằng số khiến corr không xác định -> trả về None (an toàn JSON)."""
    bang_gia, bang_gni, bang_quoc_gia = tao_bo_du_lieu_mau()
    bang_gni["gni_usd_nam"] = 1000.0
    bo_pt = BoPhanTichChiTra(cau_hinh={})
    bang_ghep = bo_pt.ghep_hai_nguon(bang_gia, bang_gni, bang_quoc_gia)
    chi_so = bo_pt.tinh_chi_so_cat_ngang(bang_ghep)
    assert chi_so["tuong_quan_gni_va_ngay_thu_nhap"] is None


def test_phan_tich_xu_huong_thoi_gian_khop_tinh_tay() -> None:
    """Đối chiếu % tăng giá (25%), quốc gia AAA (+25 ngày) và mặt hàng Rice."""
    from gia_luong_thuc.phan_tich import phan_tich_xu_huong_thoi_gian

    bang_gia, bang_gni, bang_quoc_gia = tao_bo_du_lieu_mau()
    bo_pt = BoPhanTichChiTra(cau_hinh={})
    bang_ghep = bo_pt.ghep_hai_nguon(bang_gia, bang_gni, bang_quoc_gia)

    kq = phan_tich_xu_huong_thoi_gian(bang_ghep)
    assert kq["ty_le_tang_gia_cu_soc_pct"] == pytest.approx(25.0)
    assert kq["quoc_gia_tang_manh_nhat"] == {
        "ten": "AAA",
        "tang_ngay_thu_nhap": 25.0,
    }
    assert kq["mat_hang_tang_manh_nhat"] == {
        "ten": "Rice",
        "tang_ngay_thu_nhap": 12.5,
    }


def test_phan_tich_cung_nhac_gia_khop_nhom() -> None:
    """Kiểm tra tính cứng nhắc giá trả về đủ cột cho từng nhóm thu nhập."""
    from gia_luong_thuc.phan_tich import phan_tich_cung_nhac_gia

    bang_gia, bang_gni, bang_quoc_gia = tao_bo_du_lieu_mau()
    bang_gia["year"] = [2022, 2024, 2022, 2024]
    bang_gia["gia_usd_kg"] = [2.0, 1.5, 1.0, 1.2]
    bang_gni["year"] = [2022, 2024, 2022, 2024]
    bo_pt = BoPhanTichChiTra(cau_hinh={})
    bang_ghep = bo_pt.ghep_hai_nguon(bang_gia, bang_gni, bang_quoc_gia)

    kq = phan_tich_cung_nhac_gia(bang_ghep).set_index("nhom_thu_nhap")
    assert kq.loc["Low income", "ty_le_ha_nhiet_pct"] == pytest.approx(25.0)
    assert kq.loc["Upper middle income", "ty_le_ha_nhiet_pct"] == pytest.approx(-20.0)


def test_phan_ra_hieu_ung_kep_ba_kich_ban() -> None:
    """Kiểm tra phân loại Tác động kép, Thu nhập bù đắp và Suy giảm thu nhập."""
    from gia_luong_thuc.phan_tich import phan_ra_hieu_ung_kep

    bang = pd.DataFrame(
        {
            "countryiso3": ["AAA", "AAA", "BBB", "BBB", "CCC", "CCC"],
            "year": [2018, 2024, 2018, 2024, 2018, 2024],
            "gia_usd_kg": [1.0, 1.5, 1.0, 1.2, 1.0, 0.9],
            "gni_usd_nam": [1000.0, 800.0, 1000.0, 1500.0, 1000.0, 500.0],
        }
    )
    _, _, bang["ngay_thu_nhap_100kg"] = BoPhanTichChiTra.tinh_so_ngay_thu_nhap(
        bang["gia_usd_kg"], bang["gni_usd_nam"]
    )
    kq = phan_ra_hieu_ung_kep(bang).set_index("countryiso3")
    assert "Tác động kép" in kq.loc["AAA", "phan_loai_nguyen_nhan"]
    assert "Thu nhập bù đắp tốt" in kq.loc["BBB", "phan_loai_nguyen_nhan"]
    assert "Suy giảm thu nhập" in kq.loc["CCC", "phan_loai_nguyen_nhan"]


def test_tinh_gio_dinh_duong_va_do_nhay() -> None:
    """Kiểm tra chuẩn hóa giỏ thiếu mặt hàng (70 kg -> 100 kg) và bảng priceflag."""
    from gia_luong_thuc.phan_tich import phan_tich_do_nhay, tinh_gio_dinh_duong

    bang = pd.DataFrame(
        {
            "nhom_thu_nhap": ["Low income", "Low income", "Upper middle income"],
            "mat_hang": ["Rice", "Oil", "Rice"],
            "gia_usd_kg": [1.0, 2.0, 1.0],
            "gni_usd_nam": [730.0, 730.0, 3650.0],
            "priceflag": ["actual", "actual", "aggregate"],
        }
    )
    _, _, bang["ngay_thu_nhap_100kg"] = BoPhanTichChiTra.tinh_so_ngay_thu_nhap(
        bang["gia_usd_kg"], bang["gni_usd_nam"]
    )
    gio = tinh_gio_dinh_duong(bang).set_index("nhom_thu_nhap")
    assert gio.loc["Low income", "do_phu_gio_kg"] == pytest.approx(70.0)
    assert gio.loc["Low income", "so_ngay_thu_nhap_gio_dinh_duong"] == pytest.approx(
        57.14
    )

    df_gio, df_flag = phan_tich_do_nhay(bang)
    assert len(df_gio) == 3
    assert df_flag is not None and len(df_flag) == 2


def test_phan_tich_mua_vu_va_do_tre_thang() -> None:
    """Kiểm tra độ trễ tháng đỉnh cú sốc giữa các nhóm thu nhập."""
    from gia_luong_thuc.phan_tich import phan_tich_mua_vu_va_do_tre_thang

    bang = pd.DataFrame(
        {
            "date": ["2022-06-15", "2022-07-15", "2022-08-15", "2022-06-15"],
            "year": [2022, 2022, 2022, 2022],
            "gia_usd_kg": [1.0, 1.5, 2.0, 1.0],
            "nhom_thu_nhap": [
                "Low income",
                "Low income",
                "Low income",
                "Upper middle income",
            ],
        }
    )
    mua_vu, chuoi_thang, do_tre = phan_tich_mua_vu_va_do_tre_thang(bang)
    assert not mua_vu.empty
    assert "gia_truot_3_thang" in chuoi_thang.columns
    assert not do_tre.empty
    assert int(do_tre.loc[do_tre["nhom_thu_nhap"] == "Low income", "do_tre_thang"].iloc[0]) == 0


def test_xuat_day_du_bang_tom_tat_json_va_vo_mong(tmp_path: Path) -> None:
    """Kiểm tra xuất b1-b4, đủ 13 khóa tom_tat.json và 2 hàm vỏ mỏng ở __init__."""
    import json
    from gia_luong_thuc import tong_hop, tra_loi_cau_hoi
    from gia_luong_thuc.phan_tich import xuat_day_du_bang, xuat_tom_tat_json

    bang_gia, bang_gni, bang_quoc_gia = tao_bo_du_lieu_mau()
    bo_pt = BoPhanTichChiTra(cau_hinh={})
    bang_ghep = bo_pt.ghep_hai_nguon(bang_gia, bang_gni, bang_quoc_gia)

    duong_dan = xuat_day_du_bang(bang_ghep, thu_muc_ket_qua=tmp_path)
    assert set(["b1", "b2", "b3", "b4"]).issubset(duong_dan.keys())
    for p in duong_dan.values():
        assert Path(p).exists()

    df_th = tong_hop(bang_ghep, theo=["nhom_thu_nhap"])
    assert "ngay_thu_nhap_iqr" in df_th.columns

    kq = tra_loi_cau_hoi(bang_ghep)
    assert "ty_so_chenh_lech_thap_tren_tb_cao" in kq
    assert "ty_le_tang_gia_cu_soc_pct" in kq

    tep_json = xuat_tom_tat_json(kq, duong_dan_json=tmp_path / "tom_tat.json")
    data = json.loads(tep_json.read_text(encoding="utf-8"))
    khoa_bat_buoc = {
        "nhom", "thanh_vien", "cau_hoi", "nguon_du_lieu",
        "so_dong_tho", "so_dong_sach", "thong_ke_lam_sach",
        "ket_qua", "hinh", "bang", "seed",
        "phien_ban_python", "thoi_gian_chay_giay",
    }
    assert khoa_bat_buoc.issubset(data.keys())


def test_bat_bien_ty_le_scale_invariance() -> None:
    """Nhân đồng thời giá và GNI cùng hệ số -> số ngày thu nhập không đổi."""
    import numpy as np

    gia = np.array([0.8, 1.5, 2.4])
    gni = np.array([500.0, 3500.0, 9200.0])
    _, _, kq_goc = BoPhanTichChiTra.tinh_so_ngay_thu_nhap(gia, gni)
    _, _, kq_nhan = BoPhanTichChiTra.tinh_so_ngay_thu_nhap(gia * 2.5, gni * 2.5)
    assert np.allclose(kq_goc, kq_nhan)


def test_don_dieu_tuyen_tinh_theo_gia() -> None:
    """Tăng giá k lần khi GNI cố định -> số ngày thu nhập tăng đúng k lần."""
    import numpy as np

    gia = np.array([0.5, 1.2, 2.0])
    gni = np.array([600.0, 4000.0, 8000.0])
    _, _, kq_goc = BoPhanTichChiTra.tinh_so_ngay_thu_nhap(gia, gni)
    _, _, kq_tang = BoPhanTichChiTra.tinh_so_ngay_thu_nhap(gia * 3.0, gni)
    assert np.allclose(kq_tang, kq_goc * 3.0)


def test_bien_gia_hoac_gni_khong_duong_hoac_nan() -> None:
    """GNI <= 0, giá <= 0 hoặc NaN phải trả về NaN, không chia cho 0."""
    import numpy as np

    gia = np.array([1.0, 1.0, 1.0, -0.5, 0.0])
    gni = np.array([0.0, -365.0, np.nan, 1000.0, 1000.0])
    _, _, kq = BoPhanTichChiTra.tinh_so_ngay_thu_nhap(gia, gni)
    assert np.isnan(kq).all()


def test_tuong_duong_iqr_vector_hoa() -> None:
    """IQR vector hóa của tong_hop phải khớp tuyệt đối np.nanpercentile."""
    import numpy as np

    bang_gia, bang_gni, bang_quoc_gia = tao_bo_du_lieu_mau()
    bo_pt = BoPhanTichChiTra(cau_hinh={})
    bang_ghep = bo_pt.ghep_hai_nguon(bang_gia, bang_gni, bang_quoc_gia)

    kq_moi = bo_pt.tong_hop(bang_ghep, theo=["nhom_thu_nhap"]).sort_values(
        "nhom_thu_nhap"
    )
    iqr_cu = (
        bang_ghep.groupby("nhom_thu_nhap")["ngay_thu_nhap_100kg"]
        .agg(lambda s: float(np.nanpercentile(s, 75) - np.nanpercentile(s, 25)))
        .sort_index()
    )
    assert np.allclose(kq_moi["ngay_thu_nhap_iqr"].to_numpy(), iqr_cu.to_numpy())