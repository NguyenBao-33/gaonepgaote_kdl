
from pathlib import Path
import yaml


class CauHinhDuAn:
    """Doc cau hinh cua du an."""

    def __init__(self, duong_dan):
        self.duong_dan = Path(duong_dan)

        # Kiem tra file co ton tai khong
        if not self.duong_dan.exists():
            raise FileNotFoundError("Khong tim thay file cau hinh")

        # Doc file YAML
        try:
            with open(self.duong_dan, "r", encoding="utf-8") as tep:
                self.du_lieu = yaml.safe_load(tep)
        except yaml.YAMLError:
            raise ValueError("File YAML khong hop le")

        # Kiem tra noi dung file
        if not isinstance(self.du_lieu, dict):
            raise ValueError("Cau hinh phai la dictionary")

        if "du_lieu" not in self.du_lieu:
            raise ValueError("Thieu muc du_lieu")

        if "world_bank" not in self.du_lieu:
            raise ValueError("Thieu muc world_bank")

    @classmethod
    def tu_tep(cls, duong_dan="cau_hinh.yaml"):
        return cls(duong_dan)

    @property
    def duong_dan_raw(self):
        return Path(self.du_lieu["du_lieu"]["thu_muc_raw"])

    @property
    def cac_nam(self):
        return self.du_lieu["du_lieu"]["cac_nam"]

    @property
    def url_gni(self):
        return self.du_lieu["world_bank"]["url_gni"]

    @property
    def url_quoc_gia(self):
        return self.du_lieu["world_bank"]["url_quoc_gia"]

    @property
    def url_gdp(self):
        return self.du_lieu["world_bank"]["url_gdp"]
    @property
    def url_wfp_food_price(self):
        return self.du_lieu["global_wtf_food_prices"]["url"]

    @property
    def name_of_dataset(self):
        return self.du_lieu["global_wtf_food_prices"]["dataset"]