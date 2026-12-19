from __future__ import annotations
import logging
from pathlib import Path
from typing import Any
import pandas as pd
import numpy as np
import re
from typing import Any, Mapping, Callable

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

    @staticmethod
    def tach_he_so_don_vi(
        chuoi_don_vi: str, quy_tac: Mapping[str, Any]
    ) -> tuple[float, str] | None:
        """Tach chuoi don vi thanh he so quy doi bang regex.

        Tham so:
            chuoi_don_vi: chuoi don vi goc, vi du '500 G', '50 KG', 'L'.
            quy_tac: khoi 'don_vi' cua cau hinh (khoa 'mau' la regex, 'bang' la
                tu dien ky hieu -> [he so, don vi chuan]).

        Tra ve:
            Cap (he so, don vi chuan 'kg' hoac 'l'), hoac None neu khong quy doi duoc.
        """
        if not isinstance(chuoi_don_vi, str):
            return None
        khop = re.fullmatch(quy_tac["mau"], " ".join(chuoi_don_vi.upper().split()))
        if khop is None:
            return None
        quy_doi = quy_tac["bang"].get(khop.group("dv"))
        if quy_doi is None:
            return None
        so_luong = float(khop.group("so")) if khop.group("so") else 1.0
        return so_luong * float(quy_doi[0]), str(quy_doi[1])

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
        return self._chay(df)[0]

    def thong_ke(self, truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
        """Dem so o/dong da xu ly bang cach tinh lai tu bang truoc khi lam sach.

        Tham so:
            truoc: bang tho truoc khi lam sach.
            sau: bang sau khi lam sach; chi dung de doi chieu so dong va ghi canh bao.

        Tra ve:
            Tu dien bon khoa so nguyen: gia_tri_thieu, ban_ghi_trung, kieu_sai,
            danh_muc_chuan_hoa.

        Ngoai le:
            LoiDuLieuError, ThieuCotError: nhu lam_sach.
        """
        bang_tinh_lai, so_lieu = self._chay(truoc)
        if len(bang_tinh_lai) != len(sau):
            nhat_ky.warning("Bang 'sau' co %d dong, tinh lai duoc %d dong",
                            len(sau), len(bang_tinh_lai))
        return so_lieu

    def _chay(self, df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
        """Chay tron chuoi buoc lam sach va tra ve bang sach cung bon so lieu."""
        self._kiem_tra_dau_vao(df)
        nhat_ky.info("Bat dau lam sach %r: %d dong vao", self, len(df))
        bang = self._chuan_bi(df)
        bang = self._loc_ma_tong_hop(bang)
        bang = self._loc_ngoai_pham_vi(bang)
        thieu = self._dem_o_thieu(bang)
        bang, kieu_sai = self._ep_kieu(bang)
        bang, gia_khong_duong = self._loai_dong_khong_dung_duoc(bang)
        bang, chuan_hoa = self._chuan_hoa_danh_muc(bang)
        bang = self._loc_loai_gia(bang)
        bang, trung = self._loai_trung(bang)
        bang = self._loc_tien_te_loi(bang)
        bang = self._quy_doi_don_vi(bang)
        if bang.empty:
            raise LoiDuLieuError("Khong con dong nao sau khi lam sach")
        so_lieu = {
            "gia_tri_thieu": thieu + gia_khong_duong,
            "ban_ghi_trung": trung,
            "kieu_sai": kieu_sai,
            "danh_muc_chuan_hoa": chuan_hoa,
        }
        nhat_ky.info("Lam sach xong: %d dong vao, %d dong ra, %s", len(df), len(bang), so_lieu)
        return bang.reset_index(drop=True), so_lieu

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

    def _mat_na_tien_te_loi(self, bang: pd.DataFrame) -> pd.Series:
        """Danh dau dong thuoc cap (quoc gia, tien te) co gia USD hong."""
        cot = self.tham_so["cot"]
        mat_na = pd.Series(False, index=bang.index)
        for quoc_gia, tien_te in self.tham_so["tien_te_loi"]:
            loi = bang[cot["quoc_gia"]].eq(quoc_gia) & bang[cot["tien_te"]].eq(tien_te)
            mat_na |= loi.fillna(False).astype(bool)
        return mat_na

    def _loc_tien_te_loi(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Bo dong co gia USD hong; chay sau khi loai trung de dem du ban ghi trung."""
        loi = self._mat_na_tien_te_loi(bang)
        nhat_ky.info("Bo dong co gia USD hong theo tien te: %d dong", int(loi.sum()))
        return bang[~loi]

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

    def _chuan_hoa_danh_muc(self, bang: pd.DataFrame) -> tuple[pd.DataFrame, int]:
        """Chuan hoa ten mat hang, don vi, loai gia, co gia; dem o bi doi."""
        bang = bang.copy()
        cot = self.tham_so["cot"]
        luat = self.tham_so["chuan_hoa_mat_hang"]

        def gop_ten(chuoi: pd.Series) -> pd.Series:
            """Doi ten mat hang theo cac quy tac regex, quy tac dung truoc thang.

            Tham so:
                chuoi: cot ten mat hang goc.

            Tra ve:
                Cot ten da gop.
            """
            moi = chuoi.str.replace(r"\s+", " ", regex=True).str.strip()
            for mau, ten in reversed(luat):
                khop = chuoi.str.match(mau, case=False).fillna(False).astype(bool)
                moi = moi.mask(khop, ten)
            return moi

        bien_doi: dict[str, Callable[[pd.Series], pd.Series]] = {
            cot["mat_hang"]: gop_ten,
            cot["don_vi"]: lambda s: s.str.replace(r"\s+", " ", regex=True).str.upper(),
            cot["loai_gia"]: lambda s: s.str.capitalize(),
            cot["co_gia"]: lambda s: s.str.lower(),
        }
        so_o = 0
        for ten, ham in bien_doi.items():
            goc = bang[ten]
            moi = ham(goc)
            so_o += int((moi != goc).fillna(False).sum())
            bang[ten] = moi
        return bang, so_o

    def _loc_loai_gia(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Chi giu loai gia can phan tich (vi du Retail)."""
        giu = bang[self.tham_so["cot"]["loai_gia"]].isin(self.tham_so["loai_gia_giu"])
        nhat_ky.info("Loc loai gia: loai %d dong", int((~giu).sum()))
        return bang[giu]

    def _loai_trung(self, bang: pd.DataFrame) -> tuple[pd.DataFrame, int]:
        """Loai ban ghi trung khoa nghiep vu, uu tien dong co priceflag dung truoc."""
        thu_tu = {c: i for i, c in enumerate(self.tham_so["thu_tu_priceflag"])}
        uu_tien = (bang[self.tham_so["cot"]["co_gia"]].map(thu_tu)
                   .astype("float64").fillna(len(thu_tu)).to_numpy())
        # dong co gia USD hong xep cuoi, de ban ghi duoc giu la ban co gia dung
        uu_tien = uu_tien + self._mat_na_tien_te_loi(bang).to_numpy() * (len(thu_tu) + 1)
        da_sap = bang.iloc[np.argsort(uu_tien, kind="stable")]
        trung = da_sap.duplicated(subset=self.tham_so["khoa_nghiep_vu"], keep="first")
        nhat_ky.info("Loai ban ghi trung: %d dong", int(trung.sum()))
        return da_sap[~trung].sort_index(), int(trung.sum())

    def _quy_doi_don_vi(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Tinh he so kg tung dong, bo dong khong quy doi duoc, them gia USD/kg va year."""
        tham_so = self.tham_so
        cot, cot_ra = tham_so["cot"], tham_so["cot_dau_ra"]
        don_vi = bang[cot["don_vi"]]
        tra_cuu = {u: self.tach_he_so_don_vi(u, tham_so["don_vi"])
                   for u in don_vi.dropna().unique()}
        so_luong = don_vi.map({u: (r[0] if r else np.nan) for u, r in tra_cuu.items()})
        loai = don_vi.map({u: (r[1] if r else "") for u, r in tra_cuu.items()})
        mat_hang = bang[cot["mat_hang"]]
        ty_trong_theo_ten = {
            ten: next((float(gia_tri) for mau, gia_tri in tham_so["ty_trong"]
                       if re.match(mau, ten, re.IGNORECASE)), np.nan)
            for ten in mat_hang.dropna().unique()
        }
        ty_trong = mat_hang.map(ty_trong_theo_ten).astype("float64")
        so_luong = so_luong.astype("float64")
        he_so = np.where(loai.eq("l"), so_luong * ty_trong, so_luong)
        hop_le = pd.Series(he_so > 0, index=bang.index)
        nhat_ky.info("Bo dong khong quy doi duoc sang kg: %d dong", int((~hop_le).sum()))
        bang = bang[hop_le].copy()
        bang[cot_ra["he_so_kg"]] = he_so[hop_le.to_numpy()]
        bang[cot_ra["gia_kg"]] = bang[cot["gia_usd"]] / bang[cot_ra["he_so_kg"]]
        bang[cot_ra["nam"]] = bang[cot["ngay"]].dt.year.astype("int64")
        return bang

class BoLamSachWorldBank:
    """Gop ba bang World Bank thanh mot bang: moi dong la mot quoc gia trong mot nam."""

    def __init__(self, cau_hinh: CauHinhDuAn) -> None:
        """Nhan cau hinh du an.

        Tham so:
            cau_hinh: doi tuong CauHinhDuAn chua khoi 'lam_sach.world_bank'.
        """
        self._cau_hinh = cau_hinh

    @property
    def tham_so(self) -> Mapping[str, Any]:
        """Khoi 'lam_sach.world_bank' lay tu cau hinh.

        Tra ve:
            Tu dien tham so cua khau lam sach World Bank.

        Ngoai le:
            LoiDuLieuError: khi cau hinh khong co khoi nay.
        """
        khoi = (self._cau_hinh.du_lieu.get("lam_sach") or {}).get("world_bank")
        if not isinstance(khoi, dict):
            raise LoiDuLieuError("Cau hinh thieu khoi 'lam_sach.world_bank'")
        return khoi

    def lam_sach(self, quoc_gia: pd.DataFrame, gni: pd.DataFrame,
                 gdp: pd.DataFrame) -> pd.DataFrame:
        """Gop ba bang World Bank, khong sua bang dau vao.

        Tham so:
            quoc_gia: danh muc quoc gia.
            gni: bang GNI binh quan dau nguoi.
            gdp: bang GDP binh quan dau nguoi.

        Tra ve:
            Bang co khoa (ma quoc gia, nam).

        Ngoai le:
            LoiDuLieuError, ThieuCotError: khi bang rong, trung khoa hoac thieu cot.
        """
        nhat_ky.info("Bat dau lam sach World Bank: %d/%d/%d dong vao",
                     len(quoc_gia), len(gni), len(gdp))
        khoa = list(self._ten_khoa())
        nuoc = self._bang_quoc_gia(quoc_gia)
        cac_nam = pd.DataFrame(
            {khoa[1]: pd.Series(self._cau_hinh.du_lieu["du_lieu"]["cac_nam"], dtype="int64")})
        bang = nuoc.merge(cac_nam, how="cross")
        cot_ra = self.tham_so["cot_ra"]
        for nguon, ten in ((gni, cot_ra["gni"]), (gdp, cot_ra["gdp"])):
            bang = bang.merge(self._bang_chi_so(nguon, ten), how="left",
                              on=khoa, validate="one_to_one")
            nhat_ky.info("World Bank %s: thieu %d/%d o",
                         ten, int(bang[ten].isna().sum()), len(bang))
        bang = bang[khoa + [c for c in bang.columns if c not in khoa]]
        nhat_ky.info("Lam sach World Bank xong: %d dong ra", len(bang))
        return bang.sort_values(khoa).reset_index(drop=True)

    def _ten_khoa(self) -> tuple[str, str]:
        """Ten hai cot khoa, dung chung voi bang gia de ghep duoc."""
        lam = self._cau_hinh.du_lieu["lam_sach"]
        return lam["cot"]["quoc_gia"], lam["cot_dau_ra"]["nam"]

    @staticmethod
    def _kiem_tra(bang: pd.DataFrame, cot_can: list[str], ten: str) -> None:
        if bang.empty:
            raise LoiDuLieuError(f"Bang {ten} rong")
        thieu = [c for c in cot_can if c not in bang.columns]
        if thieu:
            raise ThieuCotError(f"Bang {ten} thieu cot: {', '.join(thieu)}")

    def _bang_quoc_gia(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Bo dong tong hop (vung, nhom nuoc) va doi ten cot."""
        cot = self.tham_so["cot_quoc_gia"]
        cot_vung = self.tham_so["cot_vung"]
        self._kiem_tra(bang, [*cot, cot_vung], "quoc gia")
        giu = bang[cot_vung].astype("string").str.strip().ne(
            self.tham_so["ma_vung_tong_hop"]).fillna(True).astype(bool)
        nhat_ky.info("World Bank: bo %d dong tong hop", int((~giu).sum()))
        nuoc = bang.loc[giu, list(cot)].rename(columns=cot)
        for ten in nuoc.columns:
            nuoc[ten] = nuoc[ten].astype("string").str.strip().replace("", pd.NA)
        ma = self._ten_khoa()[0]
        if nuoc[ma].duplicated().any():
            raise LoiDuLieuError(f"Bang quoc gia co ma {ma} bi trung")
        return nuoc

    def _bang_chi_so(self, bang: pd.DataFrame, ten: str) -> pd.DataFrame:
        """Chuan hoa mot bang chi so ve ba cot countryiso3, year, <ten>."""
        cot = self.tham_so["cot_chi_so"]
        self._kiem_tra(bang, list(cot.values()), ten)
        nam = pd.to_numeric(bang[cot["nam"]], errors="coerce")
        gia_tri = pd.to_numeric(bang[cot["gia_tri"]], errors="coerce")
        ma, ten_nam = self._ten_khoa()
        ra = pd.DataFrame({
            ma: bang[cot["quoc_gia"]].astype("string").str.strip(),
            ten_nam: nam,
            ten: gia_tri.where(gia_tri > 0),
        })
        ra = ra[ra[ma].fillna("").ne("") & ra[ten_nam].notna()]
        ra = ra.astype({ten_nam: "int64"})
        ra = ra[ra[ten_nam].isin(self._cau_hinh.du_lieu["du_lieu"]["cac_nam"])]
        if ra.duplicated([ma, ten_nam]).any():
            raise LoiDuLieuError(f"Bang {ten} co khoa ({ma}, {ten_nam}) bi trung")
        return ra


def lam_sach_world_bank(quoc_gia: pd.DataFrame, gni: pd.DataFrame,
                        gdp: pd.DataFrame) -> pd.DataFrame:
    """Lam sach du lieu World Bank.

    Tham so:
        quoc_gia, gni, gdp: ba bang tu NapApiWorldBank (khong bi sua).

    Tra ve:
        Bang gom countryiso3, year, ten_quoc_gia, khu_vuc, nhom_thu_nhap,
        gni_per_capita, gdp_per_capita. Gia tri thieu duoc de trong.

    Ngoai le:
        LoiDuLieuError: khi bang rong, thieu khoi cau hinh hoac trung khoa.
        ThieuCotError: khi thieu cot bat buoc.
    """
    bo = BoLamSachWorldBank(CauHinhDuAn.tu_tep(TEP_CAU_HINH))
    return bo.lam_sach(quoc_gia, gni, gdp)

def luu_du_lieu_sach(bang: pd.DataFrame, ten_tep: str,
                     thu_muc: Path | None = None) -> Path:
    """Ghi bang sach ra CSV trong data/processed.

    Tham so:
        bang: bang da lam sach.
        ten_tep: ten tep CSV.
        thu_muc: thu muc dich; bo trong thi lay 'lam_sach.thu_muc_processed'.

    Tra ve:
        Duong dan tep da ghi (ghi de neu da co).

    Ngoai le:
        LoiDuLieuError: khi bang rong.
    """
    if bang.empty:
        raise LoiDuLieuError(f"Bang rong, khong ghi {ten_tep}")
    if thu_muc is None:
        khoi = CauHinhDuAn.tu_tep(TEP_CAU_HINH).du_lieu["lam_sach"]
        thu_muc = TEP_CAU_HINH.parent / khoi["thu_muc_processed"]
    thu_muc = Path(thu_muc)
    thu_muc.mkdir(parents=True, exist_ok=True)
    duong_dan = thu_muc / ten_tep
    bang.to_csv(duong_dan, index=False, encoding="utf-8")
    nhat_ky.info("Da ghi %d dong vao %s", len(bang), duong_dan)
    return duong_dan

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
