#!/bin/bash
set -e

cd "$(dirname "$0")"

ORDER_FILE=$(osascript -e 'POSIX path of (choose file with prompt "選擇蝦皮訂單 Excel 檔案 (Order.all...)")')
BALANCE_FILE=$(osascript -e 'POSIX path of (choose file with prompt "選擇蝦皮錢包對帳 Excel 檔案 (balance_transaction_report...)")')

source venv/bin/activate
python3 __main__.py "$ORDER_FILE" "$BALANCE_FILE"
