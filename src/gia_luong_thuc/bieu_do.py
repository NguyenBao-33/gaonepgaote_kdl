from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gia_luong_thuc.lop_co_so import LoiDuLieuError
from gia_luong_thuc.phan_tich import BoPhanTichChiTra


def _lay_dpi_tu_cau_hinh(cau_hinh: object) -> int:
    """Đọc độ phân giải DPI từ đối tượng CauHinhDuAn hoặc từ điển."""
    if isinstance(cau_hinh, dict):
        return int(cau_hinh.get("dpi_bieu_do", 150))
    return int(getattr(cau_hinh, "dpi_bieu_do", 150))


class BoVeBieuDo:
    """Dựng và xuất đồng bộ 4 biểu đồ PNG đạt chuẩn báo cáo."""

    def __init__(self, cau_hinh: object) -> None:
        self.cau_hinh = cau_hinh
        self.do_phan_giai = _lay_dpi_tu_cau_hinh(cau_hinh)

    def _tach_bang_du_lieu(
        self,
        du_lieu: pd.DataFrame | BoPhanTichChiTra,
        ten_bieu_do: str,
    ) -> pd.DataFrame:
        """Lấy DataFrame từ đầu vào và kiểm tra không rỗng."""
        if isinstance(du_lieu, BoPhanTichChiTra):
            bang = du_lieu.bang_ghep
        else:
            bang = du_lieu

        if bang is None or len(bang) == 0:
            raise LoiDuLieuError(
                f"Không thể vẽ '{ten_bieu_do}' vì bảng dữ liệu đang rỗng."
            )
        return bang

    def ve_h1_xu_huong_gia(
        self,
        du_lieu: pd.DataFrame | BoPhanTichChiTra,
        duong_dan_luu: Path,
    ) -> Path:
        """H1: Biểu đồ đường giá bán lẻ trung vị (USD/kg) theo quý (2018–2025)."""
        bang_ghep = self._tach_bang_du_lieu(du_lieu, "h1_xu_huong_gia")

        bang_tam = bang_ghep.dropna(subset=["date", "gia_usd_kg", "nhom_hang"]).copy()
        bang_tam["moc_quy"] = (
            pd.to_datetime(bang_tam["date"]).dt.to_period("Q").dt.to_timestamp()
        )
        bang_quy = (
            bang_tam.groupby(["moc_quy", "nhom_hang"])["gia_usd_kg"]
            .median()
            .reset_index()
        )

        hinh, truc = plt.subplots(figsize=(10, 5.5))
        danh_sach_nhom = sorted(bang_quy["nhom_hang"].unique())
        for ten_nhom in danh_sach_nhom:
            du_lieu_nhom = bang_quy[bang_quy["nhom_hang"] == ten_nhom]
            truc.plot(
                du_lieu_nhom["moc_quy"],
                du_lieu_nhom["gia_usd_kg"],
                marker="o",
                markersize=3.5,
                linewidth=1.8,
                label=ten_nhom,
            )

        truc.axvspan(
            pd.Timestamp("2020-01-01"),
            pd.Timestamp("2023-12-31"),
            color="#f4a261",
            alpha=0.16,
            label="Giai đoạn cú sốc (2020–2023)",
        )
        truc.set_ylim(bottom=0)
        truc.set_title(
            "Xu hướng giá bán lẻ trung vị các nhóm lương thực thiết yếu (2018–2025)"
        )
        truc.set_xlabel("Thời gian (Theo quý)")
        truc.set_ylabel("Giá bán lẻ trung vị (USD/kg)")
        truc.grid(True, linestyle="--", alpha=0.4)
        truc.legend(loc="upper left", frameon=True)

        duong_dan_luu.parent.mkdir(parents=True, exist_ok=True)
        hinh.savefig(duong_dan_luu, dpi=self.do_phan_giai, bbox_inches="tight")
        plt.close(hinh)
        return duong_dan_luu

    def ve_h2_ganh_nang_theo_nhom(
        self,
        du_lieu: pd.DataFrame | BoPhanTichChiTra,
        duong_dan_luu: Path,
    ) -> Path:
        """H2: Biểu đồ thanh ngang so sánh số ngày thu nhập cho 100 kg theo nhóm."""
        bang_ghep = self._tach_bang_du_lieu(du_lieu, "h2_ganh_nang_theo_nhom")
        bang_hop_le = bang_ghep.dropna(subset=["nhom_thu_nhap", "ngay_thu_nhap_100kg"])

        danh_sach_nhom = sorted(bang_hop_le["nhom_thu_nhap"].unique())
        ket_qua_nhom = []
        for ten_nhom in danh_sach_nhom:
            if isinstance(du_lieu, BoPhanTichChiTra):
                bang_con = du_lieu[ten_nhom]
            else:
                bang_con = bang_hop_le[bang_hop_le["nhom_thu_nhap"] == ten_nhom]
            gia_tri_trung_vi = float(bang_con["ngay_thu_nhap_100kg"].median())
            ket_qua_nhom.append((ten_nhom, gia_tri_trung_vi))

        bang_nhom = pd.DataFrame(
            ket_qua_nhom, columns=["nhom_thu_nhap", "ngay_thu_nhap_trung_vi"]
        ).sort_values("ngay_thu_nhap_trung_vi", ascending=True)

        hinh, truc = plt.subplots(figsize=(9, 4.8))
        cac_cot = truc.barh(
            bang_nhom["nhom_thu_nhap"],
            bang_nhom["ngay_thu_nhap_trung_vi"],
            color="#2a9d8f",
            height=0.55,
        )
        truc.set_xlim(left=0)

        for cot in cac_cot:
            chieu_rong = cot.get_width()
            vi_tri_y = cot.get_y() + cot.get_height() / 2.0
            truc.text(chieu_rong + 0.4, vi_tri_y, f"{chieu_rong:.1f} ngày", va="center")

        truc.set_title(
            "Số ngày thu nhập trung vị cần để mua 100 kg lương thực theo nhóm thu nhập"
        )
        truc.set_xlabel("Số ngày thu nhập bình quân đầu người (Ngày)")
        truc.set_ylabel("Nhóm thu nhập World Bank")
        truc.grid(axis="x", linestyle="--", alpha=0.4)

        duong_dan_luu.parent.mkdir(parents=True, exist_ok=True)
        hinh.savefig(duong_dan_luu, dpi=self.do_phan_giai, bbox_inches="tight")
        plt.close(hinh)
        return duong_dan_luu