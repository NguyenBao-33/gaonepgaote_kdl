
from abc import ABC, abstractmethod
import pandas as pd


class LoiDuAnError(Exception):
    """Lop ngoai le co so cua du an."""
    pass


class ThieuCotError(LoiDuAnError):
    """Ngoai le khi du lieu thieu cot bat buoc."""
    pass


class LoiDuLieuError(LoiDuAnError):
    """Ngoai le khi du lieu khong ton tai hoac khong hop le."""
    pass


class LoiApiError(LoiDuAnError):
    """Ngoai le khi co loi trong qua trinh goi API."""
    pass



        
class BoNapDuLieu(ABC):
    """Lop co so truu tuong cho cac nguon nap du lieu."""

    def __init__(self, ten_nguon: str) -> None:
        """Khoi tao bo nap du lieu.
        Tham so:
            ten_nguon: Ten cua nguon du lieu.
        """
        self._ten_nguon = ten_nguon


    @abstractmethod
    def nap(self) -> pd.DataFrame:
        """Nap du lieu tu nguon.
        Tra ve:
            DataFrame chua du lieu duoc nap.
        """
        pass

    def __repr__(self) -> str:
        """Tra ve thong tin dai dien cua bo nap."""
        return f"{self.__class__.__name__}(ten_nguon='{self._ten_nguon}')"

