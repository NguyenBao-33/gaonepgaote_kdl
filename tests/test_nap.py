import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import pandas as pd

from gia_luong_thuc.cau_hinh import CauHinhDuAn
from gia_luong_thuc.lop_co_so import LoiDuLieuError
from gia_luong_thuc.nap import NapApiWorldBank, NapCsvWfp


DUONG_DAN_MAU = Path(__file__).resolve().parent / "data" / "wb_gdp_sample.json"


class TestNapDuLieu(unittest.TestCase):
    def setUp(self):
        self.thu_muc_tam = tempfile.TemporaryDirectory()
        self.thu_muc_raw = Path(self.thu_muc_tam.name)
        thu_muc_raw_mac_dinh = (self.thu_muc_raw / "raw").as_posix()
        tep_cau_hinh = self.thu_muc_raw / "cau_hinh.yaml"
        tep_cau_hinh.write_text(
            f"""
du_lieu:
  thu_muc_raw: "{thu_muc_raw_mac_dinh}"
  cac_nam:
    - 2023
    - 2024
world_bank:
  url_gdp: "https://example.test/gdp"
  url_gni: "https://example.test/gni"
  url_quoc_gia: "https://example.test/countries"
global_wtf_food_prices:
  url: "https://example.test/wfp"
  dataset: "global-wfp-food-prices"
""",
            encoding="utf-8",
        )
        self.cau_hinh = CauHinhDuAn.tu_tep(tep_cau_hinh)

        with DUONG_DAN_MAU.open("r", encoding="utf-8") as tep:
            self.du_lieu_mau = json.load(tep)

    def tearDown(self):
        self.thu_muc_tam.cleanup()

    def dat_thu_muc_raw(self, thu_muc: Path) -> Path:
        thu_muc.mkdir(parents=True, exist_ok=True)
        self.cau_hinh.du_lieu["du_lieu"]["thu_muc_raw"] = str(thu_muc)
        thu_muc_wb = thu_muc / "API_WORLD_BANK"
        thu_muc_wb.mkdir(parents=True, exist_ok=True)
        return thu_muc_wb

    def test_du_lieu_mau_nho_hon_100kb(self):
        self.assertLess(DUONG_DAN_MAU.stat().st_size, 100 * 1024)

    def test_doc_cache_doc_du_lieu_hop_le(self):
        thu_muc_wb = self.dat_thu_muc_raw(self.thu_muc_raw / "raw")
        (thu_muc_wb / "wb_gdp.json").write_text(
            json.dumps(self.du_lieu_mau, ensure_ascii=False),
            encoding="utf-8",
        )

        nap = NapApiWorldBank(self.cau_hinh)

        self.assertEqual(nap._doc_cache("wb_gdp.json"), self.du_lieu_mau)

    def test_doc_cache_tra_ve_none_neu_tep_chua_ton_tai(self):
        self.dat_thu_muc_raw(self.thu_muc_raw / "raw")
        nap = NapApiWorldBank(self.cau_hinh)

        self.assertIsNone(nap._doc_cache("wb_gdp.json"))

    def test_doc_cache_tu_choi_ban_ghi_khong_hop_le(self):
        thu_muc_wb = self.dat_thu_muc_raw(self.thu_muc_raw / "raw")
        (thu_muc_wb / "wb_gdp.json").write_text(
            json.dumps([{"date": "2024"}, "khong-hop-le"]),
            encoding="utf-8",
        )
        nap = NapApiWorldBank(self.cau_hinh)

        with self.assertRaises(LoiDuLieuError):
            nap._doc_cache("wb_gdp.json")

    def test_nap_gdp_dung_cache_khong_goi_api(self):
        thu_muc_wb = self.dat_thu_muc_raw(self.thu_muc_raw / "raw")
        (thu_muc_wb / "wb_gdp.json").write_text(
            json.dumps(self.du_lieu_mau, ensure_ascii=False),
            encoding="utf-8",
        )
        nap = NapApiWorldBank(self.cau_hinh)

        with patch.object(nap, "_goi_api") as goi_api:
            bang = nap.nap_gdp()

        goi_api.assert_not_called()
        self.assertIsInstance(bang, pd.DataFrame)
        self.assertEqual(bang.shape[0], len(self.du_lieu_mau))
        self.assertIn("countryiso3code", bang.columns)

    def test_luu_cache_tao_tep(self):
        thu_muc_wb = self.dat_thu_muc_raw(self.thu_muc_raw / "raw")
        nap = NapApiWorldBank(self.cau_hinh)

        nap._luu_cache(self.du_lieu_mau, "wb_gdp.json")

        tep_cache = thu_muc_wb / "wb_gdp.json"
        self.assertTrue(tep_cache.is_file())
        self.assertEqual(
            json.loads(tep_cache.read_text(encoding="utf-8")),
            self.du_lieu_mau,
        )

    def test_luu_cache_khong_ghi_de(self):
        thu_muc_wb = self.dat_thu_muc_raw(self.thu_muc_raw / "raw")
        tep_cache = thu_muc_wb / "wb_gdp.json"
        tep_cache.write_text("[]", encoding="utf-8")
        nap = NapApiWorldBank(self.cau_hinh)

        nap._luu_cache(self.du_lieu_mau, "wb_gdp.json")

        self.assertEqual(tep_cache.read_text(encoding="utf-8"), "[]")

    def test_tach_nam(self):
        nap = NapCsvWfp(self.cau_hinh)

        self.assertEqual(nap.tach_nam("wfp-food-prices-2024.csv"), 2024)
        self.assertIsNone(nap.tach_nam("https://example.test/data.csv"))

    def test_tim_tep_theo_nam(self):
        nap = NapCsvWfp(self.cau_hinh)
        resources = [
            {"name": "WFP prices 2023", "url": "https://example.test/2023.csv", "format": "CSV"},
            {"name": "WFP prices 2024", "url": "https://example.test/2024.csv", "format": "csv"},
            {"name": "README", "url": "https://example.test/readme.txt", "format": "txt"},
        ]

        self.assertEqual(
            nap._tim_tep_theo_nam(resources),
            {
                2023: "https://example.test/2023.csv",
                2024: "https://example.test/2024.csv",
            },
        )

    def test_goi_api_xu_ly_metadata_va_cac_trang(self):
        nap = NapApiWorldBank(self.cau_hinh)
        phan_hoi_trang_1 = Mock()
        phan_hoi_trang_1.raise_for_status = Mock()
        phan_hoi_trang_1.json.return_value = [
            {"pages": 2},
            [{"date": "2024", "value": 1}],
        ]
        phan_hoi_trang_2 = Mock()
        phan_hoi_trang_2.raise_for_status = Mock()
        phan_hoi_trang_2.json.return_value = [
            {"pages": 2},
            [{"date": "2023", "value": 2}],
        ]

        with patch(
            "gia_luong_thuc.nap.requests.get",
            side_effect=[phan_hoi_trang_1, phan_hoi_trang_2],
        ) as goi:
            ket_qua = nap._goi_api("https://example.test/gdp")

        self.assertEqual(
            ket_qua,
            [
                {"date": "2024", "value": 1},
                {"date": "2023", "value": 2},
            ],
        )
        self.assertEqual(goi.call_count, 2)


if __name__ == "__main__":
    unittest.main()