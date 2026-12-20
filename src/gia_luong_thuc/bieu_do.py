from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gia_luong_thuc.lop_co_so import LoiDuLieuError
from gia_luong_thuc.phan_tich import BoPhanTichChiTra


CHU_THICH_NGUON = "Nguồn: WFP & World Bank (2018–2025)"


def _lay_dpi_tu_cau_hinh(cau_hinh: object) -> int:
    """Đọc độ phân giải DPI từ đối tượng CauHinhDuAn hoặc từ điển."""
    if isinstance(cau_hinh, dict):
        return int(cau_hinh.get("dpi_bieu_do", 150))
    return int(getattr(cau_hinh, "dpi_bieu_do", 150))


class BoVeBieuDo:
    """Dựng và xuất đồng bộ 4 biểu đồ PNG cho báo cáo."""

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

        hinh, truc = plt.subplots(figsize=(11.5, 5.8))
        danh_sach_nhom = sorted(bang_quy["nhom_hang"].unique())
        for ten_nhom in danh_sach_nhom:
            du_lieu_nhom = bang_quy[bang_quy["nhom_hang"] == ten_nhom]
            truc.plot(
                du_lieu_nhom["moc_quy"],
                du_lieu_nhom["gia_usd_kg"],
                marker="o",
                markersize=3.2,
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
            "Xu hướng giá bán lẻ trung vị các nhóm lương thực (2018–2025)",
            fontsize=12,
            fontweight="bold",
            pad=12,
        )
        truc.set_xlabel("Thời gian (Theo quý)")
        truc.set_ylabel("Giá bán lẻ trung vị (USD/kg)")
        truc.grid(True, linestyle="--", alpha=0.4)
        truc.legend(
            title="Nhóm lương thực",
            loc="upper left",
            bbox_to_anchor=(1.02, 1.0),
            frameon=True,
            fontsize=9,
        )
        hinh.text(0.01, -0.02, CHU_THICH_NGUON, fontsize=8.5, color="#555555")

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

        danh_sach_mau = []
        for ten_nhom in bang_nhom["nhom_thu_nhap"]:
            if ten_nhom in ("Low income", "LIC"):
                danh_sach_mau.append("#e76f51")
            else:
                danh_sach_mau.append("#2a9d8f")

        hinh, truc = plt.subplots(figsize=(10, 5.0))
        cac_cot = truc.barh(
            bang_nhom["nhom_thu_nhap"],
            bang_nhom["ngay_thu_nhap_trung_vi"],
            color=danh_sach_mau,
            height=0.55,
        )

        gia_tri_lon_nhat = float(bang_nhom["ngay_thu_nhap_trung_vi"].max())
        gioi_han_phai = max(gia_tri_lon_nhat * 1.18, 1.0)
        truc.set_xlim(0, gioi_han_phai)

        khoang_cach_nhan = gioi_han_phai * 0.015
        for cot in cac_cot:
            chieu_rong = cot.get_width()
            vi_tri_y = cot.get_y() + cot.get_height() / 2.0
            truc.text(
                chieu_rong + khoang_cach_nhan,
                vi_tri_y,
                f"{chieu_rong:.1f} ngày",
                va="center",
                fontsize=9.5,
                fontweight="bold",
                color="#264653",
            )

        truc.set_title(
            "Số ngày thu nhập trung vị cần để mua 100 kg lương thực theo nhóm thu nhập",
            fontsize=11.5,
            fontweight="bold",
            pad=12,
        )
        truc.set_xlabel("Số ngày thu nhập bình quân đầu người (Ngày)")
        truc.set_ylabel("Nhóm thu nhập World Bank")
        truc.grid(axis="x", linestyle="--", alpha=0.4)
        hinh.text(0.01, -0.02, CHU_THICH_NGUON, fontsize=8.5, color="#555555")

        duong_dan_luu.parent.mkdir(parents=True, exist_ok=True)
        hinh.savefig(duong_dan_luu, dpi=self.do_phan_giai, bbox_inches="tight")
        plt.close(hinh)
        return duong_dan_luu

    def ve_h3_bien_dong_quoc_gia(
        self,
        du_lieu: pd.DataFrame | BoPhanTichChiTra,
        duong_dan_luu: Path,
    ) -> Path:
        """H3: Biểu đồ Dumbbell so sánh đầu kỳ (2018–2019) và cuối kỳ (2023–2025)."""
        bang_ghep = self._tach_bang_du_lieu(du_lieu, "h3_bien_dong_quoc_gia")
        bang_hop_le = bang_ghep.dropna(
            subset=["countryiso3", "year", "ngay_thu_nhap_100kg"]
        )

        dau_ky = (
            bang_hop_le[bang_hop_le["year"].isin([2018, 2019])]
            .groupby("countryiso3")["ngay_thu_nhap_100kg"]
            .median()
        )
        cuoi_ky = (
            bang_hop_le[bang_hop_le["year"].isin([2023, 2024, 2025])]
            .groupby("countryiso3")["ngay_thu_nhap_100kg"]
            .median()
        )

        bang_so_sanh = pd.DataFrame({"dau_ky": dau_ky, "cuoi_ky": cuoi_ky}).dropna()
        if len(bang_so_sanh) == 0:
            raise LoiDuLieuError(
                "Không có quốc gia nào đủ số liệu cả hai giai đoạn để vẽ H3."
            )

        bang_so_sanh["muc_tang"] = bang_so_sanh["cuoi_ky"] - bang_so_sanh["dau_ky"]
        top_10 = bang_so_sanh.sort_values("muc_tang", ascending=False).head(10)
        top_10 = top_10.sort_values("muc_tang", ascending=True)

        ban_do_ten = {}
        if "ten_quoc_gia" in bang_hop_le.columns:
            bang_ten = (
                bang_hop_le[["countryiso3", "ten_quoc_gia"]]
                .dropna()
                .drop_duplicates(subset=["countryiso3"])
            )
            for _, dong_ten in bang_ten.iterrows():
                ma_qg = str(dong_ten["countryiso3"])
                ten_qg = str(dong_ten["ten_quoc_gia"])
                ban_do_ten[ma_qg] = f"{ten_qg} ({ma_qg})"

        nhan_truc_y = []
        for ma_qg in top_10.index:
            ma_chuoi = str(ma_qg)
            nhan_truc_y.append(ban_do_ten.get(ma_chuoi, ma_chuoi))

        hinh, truc = plt.subplots(figsize=(10.8, 5.8))
        vi_tri_y = np.arange(len(top_10))

        truc.hlines(
            y=vi_tri_y,
            xmin=top_10["dau_ky"],
            xmax=top_10["cuoi_ky"],
            color="#8d99ae",
            linewidth=2.2,
            zorder=2,
        )
        truc.scatter(
            top_10["dau_ky"],
            vi_tri_y,
            color="#457b9d",
            s=75,
            label="Đầu kỳ (2018–2019)",
            zorder=3,
        )
        truc.scatter(
            top_10["cuoi_ky"],
            vi_tri_y,
            color="#e63946",
            s=75,
            label="Hậu cú sốc (2023–2025)",
            zorder=3,
        )

        gia_tri_max = float(max(top_10["dau_ky"].max(), top_10["cuoi_ky"].max()))
        gioi_han_phai = max(gia_tri_max * 1.18, 1.0)
        truc.set_xlim(0, gioi_han_phai)

        khoang_cach_nhan = gioi_han_phai * 0.015
        for chi_so, (_, dong) in enumerate(top_10.iterrows()):
            vi_tri_x = max(float(dong["dau_ky"]), float(dong["cuoi_ky"]))
            muc_tang = float(dong["muc_tang"])
            dau = "+" if muc_tang >= 0 else ""
            truc.text(
                vi_tri_x + khoang_cach_nhan,
                chi_so,
                f"{dau}{muc_tang:.1f} ngày",
                va="center",
                fontsize=8.5,
                color="#333333",
            )

        truc.set_yticks(vi_tri_y)
        truc.set_yticklabels(nhan_truc_y, fontsize=9)
        truc.set_title(
            "Top 10 quốc gia tăng gánh nặng chi trả lương thực mạnh nhất",
            fontsize=12,
            fontweight="bold",
            pad=12,
        )
        truc.set_xlabel("Số ngày thu nhập trung vị cho 100 kg lương thực (Ngày)")
        truc.set_ylabel("Quốc gia")
        truc.grid(axis="x", linestyle="--", alpha=0.4)
        truc.legend(loc="lower right", frameon=True)
        hinh.text(0.01, -0.02, CHU_THICH_NGUON, fontsize=8.5, color="#555555")

        duong_dan_luu.parent.mkdir(parents=True, exist_ok=True)
        hinh.savefig(duong_dan_luu, dpi=self.do_phan_giai, bbox_inches="tight")
        plt.close(hinh)
        return duong_dan_luu

    def ve_h4_tuong_quan_gni(
        self,
        du_lieu: pd.DataFrame | BoPhanTichChiTra,
        duong_dan_luu: Path,
    ) -> Path:
        """H4: Biểu đồ phân tán giữa GNI bình quân đầu người và số ngày thu nhập."""
        bang_ghep = self._tach_bang_du_lieu(du_lieu, "h4_tuong_quan_gni")
        bang_hop_le = bang_ghep.dropna(
            subset=["gni_usd_nam", "ngay_thu_nhap_100kg", "khu_vuc"]
        )

        bang_qg = (
            bang_hop_le.groupby(["countryiso3", "khu_vuc"])
            .agg(
                gni_trung_vi=("gni_usd_nam", "median"),
                ngay_trung_vi=("ngay_thu_nhap_100kg", "median"),
            )
            .reset_index()
        )

        hinh, truc = plt.subplots(figsize=(11.5, 5.8))
        danh_sach_kv = sorted(bang_qg["khu_vuc"].unique())
        for ten_kv in danh_sach_kv:
            nhom_kv = bang_qg[bang_qg["khu_vuc"] == ten_kv]
            truc.scatter(
                nhom_kv["gni_trung_vi"],
                nhom_kv["ngay_trung_vi"],
                s=60,
                alpha=0.82,
                edgecolors="white",
                linewidth=0.5,
                label=ten_kv,
            )

        top_ganh_nang = bang_qg.sort_values("ngay_trung_vi", ascending=False).head(5)
        for _, dong in top_ganh_nang.iterrows():
            truc.annotate(
                str(dong["countryiso3"]),
                (float(dong["gni_trung_vi"]), float(dong["ngay_trung_vi"])),
                xytext=(5, 4),
                textcoords="offset points",
                fontsize=8.5,
                color="#333333",
            )

        truc.set_xlim(left=0)
        truc.set_ylim(bottom=0)
        truc.set_title(
            "Tương quan giữa thu nhập GNI và gánh nặng chi trả lương thực theo khu vực",
            fontsize=12,
            fontweight="bold",
            pad=12,
        )
        truc.set_xlabel("GNI bình quân đầu người trung vị (USD/năm)")
        truc.set_ylabel("Số ngày thu nhập trung vị cho 100 kg (Ngày)")
        truc.grid(True, linestyle="--", alpha=0.4)
        truc.legend(
            title="Khu vực World Bank",
            loc="upper left",
            bbox_to_anchor=(1.02, 1.0),
            frameon=True,
            fontsize=8.5,
        )
        hinh.text(0.01, -0.02, CHU_THICH_NGUON, fontsize=8.5, color="#555555")

        duong_dan_luu.parent.mkdir(parents=True, exist_ok=True)
        hinh.savefig(duong_dan_luu, dpi=self.do_phan_giai, bbox_inches="tight")
        plt.close(hinh)
        return duong_dan_luu

    def ve_bieu_do(
        self,
        du_lieu: pd.DataFrame | BoPhanTichChiTra,
        thu_muc_hinh: Path,
    ) -> list[Path]:
        """Xuất đồng loạt 4 biểu đồ PNG vào ket_qua/hinh/."""
        self._tach_bang_du_lieu(du_lieu, "ve_bieu_do")
        danh_sach_tep = [
            self.ve_h1_xu_huong_gia(
                du_lieu,
                thu_muc_hinh / "h1_xu_huong_gia_luong_thuc_2018_2025.png",
            ),
            self.ve_h2_ganh_nang_theo_nhom(
                du_lieu,
                thu_muc_hinh / "h2_ganh_nang_ngay_thu_nhap_theo_nhom.png",
            ),
            self.ve_h3_bien_dong_quoc_gia(
                du_lieu,
                thu_muc_hinh / "h3_bien_dong_ganh_nang_theo_quoc_gia.png",
            ),
            self.ve_h4_tuong_quan_gni(
                du_lieu,
                thu_muc_hinh / "h4_tuong_quan_gni_va_ganh_nang.png",
            ),
        ]
        return danh_sach_tep

def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    """Xuất đồng loạt 4 biểu đồ PNG vào thu_muc_ra và trả về danh sách Path."""
    thu_muc = Path(thu_muc_ra)
    thu_muc.mkdir(parents=True, exist_ok=True)
    return BoVeBieuDo(None).ve_bieu_do(df, thu_muc)