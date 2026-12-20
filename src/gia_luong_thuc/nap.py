
from pathlib import Path
import json
import re

import pandas as pd
import requests

from gia_luong_thuc.lop_co_so import (
    BoNapDuLieu,
    LoiDuLieuError,
    LoiApiError
)


class NapCsvWfp(BoNapDuLieu):
    """Nap du lieu gia luong thuc tu cac tep CSV WFP."""

    def __init__(self, cau_hinh):
        super().__init__(ten_nguon="WFP")

        self.cau_hinh = cau_hinh
        self.thu_muc_raw = Path(cau_hinh.duong_dan_raw) / "WFP_CSV"
        self.cac_nam = cau_hinh.cac_nam

        # Thong tin HDX
        self.url_hdx = cau_hinh.url_wfp_food_price
        self.ten_dataset = cau_hinh.name_of_dataset

    # --------------------------------------------------
    # Tach nam tu ten tep
    # --------------------------------------------------
    @staticmethod
    def tach_nam(ten_tep: str) -> int | None:
        ket_qua = re.search(r"\b\d{4}\b", ten_tep)

        if ket_qua:
            return int(ket_qua.group())

        return None

    # --------------------------------------------------
    # 1. Lay danh sach resource
    # --------------------------------------------------
    def _lay_danh_sach_tep(self):
        """Lay danh sach tep tu HDX."""

        try:
            response = requests.get(
                self.url_hdx,
                params={"id": self.ten_dataset},
                timeout=60
            )

            response.raise_for_status()
            ket_qua = response.json()

        except (requests.RequestException, ValueError) as exc:
            raise LoiApiError(
                f"Khong the ket noi HDX: {exc}"
            ) from exc

        if not isinstance(ket_qua, dict):
            raise LoiApiError(
                "Du lieu tra ve khong dung dinh dang."
            )

        if not ket_qua.get("success"):
            raise LoiApiError(
                "HDX khong tra ve thong tin dataset hop le."
            )

        try:
            danh_sach = ket_qua["result"]["resources"]

        except (KeyError, TypeError) as exc:
            raise LoiApiError(
                "Khong tim thay danh sach resource trong phan hoi HDX."
            ) from exc

        if not isinstance(danh_sach, list):
            raise LoiApiError(
                "Danh sach resource tu HDX khong hop le."
            )

        return danh_sach

    # --------------------------------------------------
    # 2. Tim tep theo nam
    # --------------------------------------------------
    def _tim_tep_theo_nam(self, danh_sach_resources):
        """Tim URL file CSV WFP theo nam."""

        tep_theo_nam = {}

        for resource in danh_sach_resources:
            if not isinstance(resource, dict):
                continue

            ten = resource.get("name", "")
            url = resource.get("url", "")
            dinh_dang = resource.get("format", "").lower()

            # Chi lay file CSV
            if dinh_dang != "csv":
                continue

            # Tim nam trong ten tep
            nam = self.tach_nam(ten)

            # Neu ten khong co nam thi tim trong URL
            if nam is None:
                nam = self.tach_nam(url)

            if nam is not None:
                tep_theo_nam[nam] = url

        return tep_theo_nam

    # --------------------------------------------------
    # 3. Tai tep CSV
    # --------------------------------------------------
    def _tai_tep(self, url, duong_dan):
        """Tai tep CSV tu HDX."""

        try:
            response = requests.get(
                url,
                timeout=120
            )

            response.raise_for_status()

            with open(duong_dan, "wb") as tep:
                tep.write(response.content)

        except requests.RequestException as exc:
            raise LoiApiError(
                f"Khong the tai tep {duong_dan.name}: {exc}"
            ) from exc

    # --------------------------------------------------
    # 4. Nap va gom du lieu
    # --------------------------------------------------
    def nap(self) -> pd.DataFrame:
        """Nap va gop du lieu WFP tu cac tep CSV theo nam."""

        cac_bang = []

        if not self.cac_nam:
            raise LoiDuLieuError(
                "Khong co nam nao duoc cau hinh de nap du lieu WFP."
            )

        # Tao thu muc raw neu chua ton tai
        self.thu_muc_raw.mkdir(
            parents=True,
            exist_ok=True
        )

        # Lay danh sach tep tu HDX
        danh_sach_tep = self._lay_danh_sach_tep()

        tep_theo_nam = self._tim_tep_theo_nam(
            danh_sach_tep
        )

        for nam in self.cac_nam:

            duong_dan = (
                self.thu_muc_raw
                / f"wfp_food_prices_{nam}.csv"
            )

            # Kiem tra tep co ton tai khong
            if not duong_dan.is_file():

                if nam not in tep_theo_nam:
                    raise LoiDuLieuError(
                        f"Khong tim thay tep WFP nam {nam}."
                    )

                # Tai tep neu chua ton tai
                self._tai_tep(
                    tep_theo_nam[nam],
                    duong_dan
                )

            try:
                df = pd.read_csv(
                    duong_dan,
                    skiprows=[1]
                )

            except (
                OSError,
                pd.errors.ParserError,
                pd.errors.EmptyDataError,
                UnicodeDecodeError
            ) as exc:

                raise LoiDuLieuError(
                    f"Khong the doc tep {duong_dan}: {exc}"
                ) from exc

            if df.empty:
                raise LoiDuLieuError(
                    f"Tep WFP khong co du lieu: {duong_dan}"
                )

            cac_bang.append(df)

        # Gop du lieu va danh lai index
        du_lieu = pd.concat(
            cac_bang,
            ignore_index=True
        )

        return du_lieu


# ==================================================
# CLASS NAP DU LIEU WORLD BANK
# ==================================================

class NapApiWorldBank(BoNapDuLieu):
    """Nap du lieu GNI, GDP va thong tin quoc gia tu World Bank API."""

    def __init__(self, cau_hinh):
        super().__init__(ten_nguon="World Bank")

        self.cau_hinh = cau_hinh
        self.thu_muc_raw = Path(cau_hinh.duong_dan_raw) / "API_WORLD_BANK"

        self.url_gni = cau_hinh.url_gni
        self.url_gdp = cau_hinh.url_gdp
        self.url_quoc_gia = cau_hinh.url_quoc_gia

    # --------------------------------------------------
    # 1. Goi World Bank API
    # --------------------------------------------------
    def _goi_api(self, url: str) -> list[dict]:
        """Goi World Bank API va lay du lieu qua cac trang."""

        cac_ban_ghi = []
        trang = 1

        while True:

            try:
                response = requests.get(
                    url,
                    params={
                        "format": "json",
                        "per_page": 1000,
                        "page": trang
                    },
                    timeout=120
                )

                response.raise_for_status()
                du_lieu = response.json()

            except (requests.RequestException, ValueError) as exc:
                raise LoiApiError(
                    f"Loi khi goi World Bank API: {exc}"
                ) from exc

            # Kiem tra cau truc JSON
            if (
                not isinstance(du_lieu, list)
                or len(du_lieu) < 2
                or not isinstance(du_lieu[0], dict)
                or not isinstance(du_lieu[1], list)
            ):
                raise LoiApiError(
                    "Cau truc JSON World Bank khong hop le."
                )

            metadata = du_lieu[0]
            ban_ghi = du_lieu[1]

            # Kiem tra tung ban ghi
            if not all(
                isinstance(item, dict) for item in ban_ghi
            ):
                raise LoiApiError(
                    "Du lieu World Bank chua ban ghi khong hop le."
                )

            cac_ban_ghi.extend(ban_ghi)

            # Lay tong so trang
            try:
                tong_so_trang = int(
                    metadata.get("pages", 1)
                )

            except (TypeError, ValueError) as exc:
                raise LoiApiError(
                    "Metadata World Bank khong co so trang hop le."
                ) from exc

            if tong_so_trang < 1:
                raise LoiApiError(
                    "So trang World Bank khong hop le."
                )

            if trang >= tong_so_trang:
                break

            trang += 1

        return cac_ban_ghi

    # --------------------------------------------------
    # 2. Doc cache
    # --------------------------------------------------
    def _doc_cache(self, ten_tep: str):
        """Doc du lieu JSON tu cache neu tep da ton tai."""

        duong_dan = self.thu_muc_raw / ten_tep

        # Neu chua co cache thi tra ve None
        if not duong_dan.exists():
            return None

        try:
            with open(
                duong_dan,
                "r",
                encoding="utf-8"
            ) as tep:

                du_lieu = json.load(tep)

            # Kiem tra du lieu trong cache
            if not isinstance(du_lieu, list):
                raise LoiDuLieuError(
                    f"Cache khong dung dinh dang danh sach: {duong_dan}"
                )

            if not all(
                isinstance(item, dict) for item in du_lieu
            ):
                raise LoiDuLieuError(
                    f"Cache chua ban ghi khong hop le: {duong_dan}"
                )

            return du_lieu

        except (OSError, json.JSONDecodeError) as exc:
            raise LoiDuLieuError(
                f"Loi doc cache {duong_dan}: {exc}"
            ) from exc

    # --------------------------------------------------
    # 3. Luu cache
    # --------------------------------------------------
    def _luu_cache(
        self,
        du_lieu: list[dict],
        ten_tep: str
    ) -> None:
        """Luu du lieu JSON vao cache."""

        if (
            not du_lieu
            or not all(isinstance(item, dict) for item in du_lieu)
        ):
            raise LoiDuLieuError(
                "Du lieu khong hop le, khong the luu cache."
            )

        # Tao thu muc raw neu chua ton tai
        self.thu_muc_raw.mkdir(
            parents=True,
            exist_ok=True
        )

        duong_dan = self.thu_muc_raw / ten_tep

        try:
            with open(
                duong_dan,
                "x",
                encoding="utf-8"
            ) as tep:

                json.dump(
                    du_lieu,
                    tep,
                    ensure_ascii=False,
                    indent=2
                )

        except FileExistsError:
            return

        except OSError as exc:
            raise LoiDuLieuError(
                f"Khong the tao cache {duong_dan}: {exc}"
            ) from exc

    # --------------------------------------------------
    # 4. Lam phang JSON
    # --------------------------------------------------
    @staticmethod
    def _lam_phang_json(
        du_lieu: list[dict]
    ) -> pd.DataFrame:
        """Chuyen danh sach JSON thanh DataFrame."""

        if not du_lieu:
            raise LoiDuLieuError(
                "Khong co du lieu de chuyen thanh DataFrame."
            )

        if not all(
            isinstance(item, dict) for item in du_lieu
        ):
            raise LoiDuLieuError(
                "Du lieu JSON chua ban ghi khong hop le."
            )

        return pd.json_normalize(du_lieu)

    # --------------------------------------------------
    # 5. Nap du lieu tu API hoac cache
    # --------------------------------------------------
    def _nap_nguon(
        self,
        url: str,
        ten_tep_cache: str
    ) -> pd.DataFrame:
        """Nap du lieu tu cache hoac World Bank API."""

        # Buoc 1: Kiem tra cache
        du_lieu = self._doc_cache(ten_tep_cache)

        # Buoc 2: Neu chua co cache thi goi API
        if du_lieu is None:

            du_lieu = self._goi_api(url)

            if not du_lieu:
                raise LoiDuLieuError(
                    f"World Bank khong tra du lieu ve cho {url}"
                )

            # Buoc 3: Luu cache
            self._luu_cache(
                du_lieu,
                ten_tep_cache
            )

        # Buoc 4: Chuyen JSON thanh DataFrame
        return self._lam_phang_json(du_lieu)

    # --------------------------------------------------
    # 6. Nap GNI
    # --------------------------------------------------
    def nap_gni(self) -> pd.DataFrame:
        """Nap du lieu GNI binh quan dau nguoi."""

        return self._nap_nguon(
            self.url_gni,
            "wb_gni.json"
        )

    # --------------------------------------------------
    # 7. Nap GDP
    # --------------------------------------------------
    def nap_gdp(self) -> pd.DataFrame:
        """Nap du lieu GDP binh quan dau nguoi."""

        return self._nap_nguon(
            self.url_gdp,
            "wb_gdp.json"
        )

    # --------------------------------------------------
    # 8. Nap thong tin quoc gia
    # --------------------------------------------------
    def nap_quoc_gia(self) -> pd.DataFrame:
        """Nap danh sach quoc gia va thong tin phan loai thu nhap."""

        return self._nap_nguon(
            self.url_quoc_gia,
            "wb_country.json"
        )

    # Phuong thuc nap bat buoc cua class cha
    def nap(self) -> pd.DataFrame:
        return self.nap_gni()

def _doc_mot_csv(tep: Path) -> pd.DataFrame:
    """Đọc một tệp CSV và tự động bỏ dòng thẻ HXL bắt đầu bằng '#' nếu có."""
    try:
        with tep.open("r", encoding="utf-8-sig") as f:
            _ = f.readline()
            dong_hai = f.readline().lstrip()
        bo_dong = [1] if dong_hai.startswith("#") else None
        df = pd.read_csv(tep, skiprows=bo_dong, low_memory=False)
    except (
        OSError,
        pd.errors.ParserError,
        pd.errors.EmptyDataError,
        UnicodeDecodeError,
    ) as exc:
        raise LoiDuLieuError(f"Khong the doc tep {tep}: {exc}") from exc

    if df.empty:
        raise LoiDuLieuError(f"Tep khong co du lieu: {tep}")
    return df


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Nạp dữ liệu từ một tệp CSV hoặc toàn bộ các tệp CSV trong một thư mục."""
    duong = Path(duong_dan)
    if not duong.exists():
        raise LoiDuLieuError(f"Khong tim thay duong dan: {duong}")
    if duong.is_file():
        return _doc_mot_csv(duong)

    cac_tep = sorted(duong.glob("*.csv"))
    if not cac_tep:
        raise LoiDuLieuError(f"Khong co tep CSV trong thu muc: {duong}")
    return pd.concat((_doc_mot_csv(tep) for tep in cac_tep), ignore_index=True)