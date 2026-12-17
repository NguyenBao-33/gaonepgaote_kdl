
#!/bin/bash

# Di chuyen den thu muc chua file run.sh
cd "$(dirname "$0")"

# Tao moi truong ao neu chua ton tai
if [ ! -d ".venv" ]; then
    echo "[dang tao] Moi truong ao .venv..."
    python3 -m venv .venv
    if [ $? -ne 0 ]; then
        echo "[loi] Khong the tao moi truong ao!"
        exit 1
    fi
fi

# Kich hoat moi truong ao
source .venv/bin/activate

# Cai dat cac thu vien can thiet
if [ -f "requirement.txt" ]; then
    echo "[dang cai] Cac thu vien tu requirement.txt..."
    python -m pip install -r requirement.txt
    if [ $? -ne 0 ]; then
        echo "[loi] Cai dat thu vien that bai!"
        exit 1
    fi
else
    echo "[loi] Khong tim thay request.txt"
    exit 1
fi

# Chay chuong trinh tai du lieu
echo "[bat dau] Dang nap du lieu..."

python scripts/tai_du_lieu.py
MA_KET_QUA=$?

# Thong bao ket qua
if [ $MA_KET_QUA -eq 0 ]; then
    echo "[xong] Nap du lieu thanh cong!"
    exit 0
else
    echo "[loi] Qua trinh nap du lieu that bai!"
    exit $MA_KET_QUA
fi
