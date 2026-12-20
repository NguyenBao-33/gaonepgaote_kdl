#!/bin/bash

# Di chuyen den thu muc chua file run.sh
cd "$(dirname "$0")" || exit 1

# Xac dinh lenh Python kha dung (tranh loi lenh python3 tren Windows)
if python3 --version >/dev/null 2>&1; then
    PYTHON_CMD="python3"
elif python --version >/dev/null 2>&1; then
    PYTHON_CMD="python"
else
    echo "[loi] Khong tim thay Python!"
    exit 1
fi

# Tao moi truong ao neu chua ton tai
if [ ! -d ".venv" ]; then
    echo "[dang tao] Moi truong ao .venv..."
    "$PYTHON_CMD" -m venv .venv
    if [ $? -ne 0 ]; then
        echo "[loi] Khong the tao moi truong ao!"
        exit 1
    fi
fi

# Kich hoat moi truong ao (Linux/macOS hoac Windows Git Bash)
if [ -f ".venv/bin/activate" ]; then
    source .venv/bin/activate
elif [ -f ".venv/Scripts/activate" ]; then
    source .venv/Scripts/activate
else
    echo "[loi] Khong tim thay tep kich hoat trong .venv!"
    exit 1
fi

# Cai dat cac thu vien can thiet
if [ -f "requirements.txt" ]; then
    echo "[dang cai] Cac thu vien tu requirements.txt..."
    python -m pip install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "[loi] Cai dat thu vien that bai!"
        exit 1
    fi
else
    echo "[loi] Khong tim thay requirements.txt!"
    exit 1
fi

# Chay toan bo chuong trinh phan tich
echo "[bat dau] Dang chay toan bo quy trinh..."
export PYTHONPATH="src"

python chay.py --giai-doan tat-ca
MA_KET_QUA=$?

# Thong bao ket qua
if [ $MA_KET_QUA -eq 0 ]; then
    echo "[xong] Hoan tat toan bo quy trinh!"
    exit 0
else
    echo "[loi] Qua trinh chay that bai!"
    exit $MA_KET_QUA
fi