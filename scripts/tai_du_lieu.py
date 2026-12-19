import sys
import logging
from pathlib import Path

# Them thu muc src vao Python path
THU_MUC_GOC = Path(__file__).resolve().parent.parent
THU_MUC_SRC = THU_MUC_GOC / "src"
if str(THU_MUC_SRC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_SRC))

from gia_luong_thuc.cau_hinh import CauHinhDuAn
from gia_luong_thuc.nap import NapApiWorldBank, NapCsvWfp

THU_MUC_RAW = THU_MUC_GOC / "data" / "raw"


def nap_du_lieu_vao_raw():
    """Nap du lieu WFP va World Bank vao chuong trinh."""

    # Buoc 1: Tao thu muc raw neu chua co
    THU_MUC_RAW.mkdir(parents=True, exist_ok=True)

    # Buoc 2: Doc cau hinh du an
    cau_hinh = CauHinhDuAn.tu_tep(
        THU_MUC_GOC / "cau_hinh.yaml"
    )

    # Buoc 3: Khoi tao cac doi tuong nap du lieu
    nap_api = NapApiWorldBank(cau_hinh)
    nap_wfp = NapCsvWfp(cau_hinh)

    # Buoc 4: Nap du lieu WFP
    print("[dang nap] WFP...")
    du_lieu_wfp = nap_wfp.nap()

    # Buoc 5: Nap du lieu World Bank
    print("[dang nap] World Bank...")
    du_lieu_gni = nap_api.nap_gni()
    du_lieu_gdp = nap_api.nap_gdp()
    du_lieu_quoc_gia = nap_api.nap_quoc_gia()

    # Buoc 6: In ket qua
    print(f"WFP: {len(du_lieu_wfp)} ban ghi")
    print(f"GNI: {len(du_lieu_gni)} ban ghi")
    print(f"GDP: {len(du_lieu_gdp)} ban ghi")
    print(f"Quoc gia: {len(du_lieu_quoc_gia)} ban ghi")

    logging.info("Nap du lieu thanh cong.")

    return {
        "wfp": du_lieu_wfp,
        "gni": du_lieu_gni,
        "gdp": du_lieu_gdp,
        "quoc_gia": du_lieu_quoc_gia
    }


def main():
    """Ham chay chuong trinh."""

    try:
        nap_du_lieu_vao_raw()
        print("[xong] nap")

    except Exception as exc:
        logging.exception(
            "Loi trong qua trinh nap du lieu"
        )
        print(f"[loi] {exc}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()