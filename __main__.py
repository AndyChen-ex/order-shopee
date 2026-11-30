from lib.covert_csv import convert_excel_to_csv, remove_csv_row
from lib.google_sheet_api import connect_sheet, get_sheet_data, append_missing_costs, deduplicate_sheet, write_report_sheet
import csv
import re
import os
import sys
from dotenv import load_dotenv

load_dotenv()

def append_to_file(filename, text):
    with open(filename, 'a') as file:
        file.write(text + '\n')


# Usage: ./run.sh <Order.all excel path> <balance transaction report excel path>
# Falls back to the defaults below if no arguments are passed.
PASSWORD = os.getenv("PASSWORD")
excel_path = sys.argv[1] if len(sys.argv) > 1 else '/Users/pf/Downloads/Order.all.20260301_20260331.xlsx'
actual_excel_path = sys.argv[2] if len(sys.argv) > 2 else '/Users/pf/Downloads/my_balance_transaction_report.shopee.20260211_20260511.xlsx'
family_shipment = 120
ke_shipment = 105
user_cold_shipment = 225
csv_path = r'./order.csv'
actual_csv_path = r'./balance.csv'
order_detail = {}
order_summary = {}
cost_detail = {}
total = {}
actual_money = {}
missing_costs = set()
cold = 0
shipment_cost = 0
free_shipment = 1200  # 宅配免運門檻
family_free_shipment = 600  # 全家冷凍免運門檻（僅供參考，實際以買家支付運費==0判斷）
ad_cost = 0
spreadsheet_name = "shopee"
workspace_name = "cost"

convert_excel_to_csv(excel_path, csv_path, PASSWORD)
convert_excel_to_csv(actual_excel_path, actual_csv_path)
remove_csv_row(actual_csv_path)
spreadsheet = connect_sheet(spreadsheet_name)
removed = deduplicate_sheet(spreadsheet, workspace_name)
if removed > 0:
    print(f"已合併 {removed} 筆重複的成本資料")
cost_data = get_sheet_data(spreadsheet, workspace_name)
for data in cost_data:
    order_name = data["Name"]
    order_type = data["Type"]
    order_cost = data["Cost"]

    if order_name not in cost_detail:
        cost_detail[order_name] = {order_type: order_cost}
    else:
        cost_detail[order_name][order_type] = order_cost


# 假設 local CSV 檔叫 "data.csv"
# 並且 CSV 有欄位: Name, Type, Cost
if not os.path.exists("cost.csv"):
    with open("cost.csv", "w", newline="", encoding="utf-8-sig") as csvfile:
        csv.DictWriter(csvfile, fieldnames=["Name", "Type", "Cost"]).writeheader()

with open("cost.csv", newline="", encoding="utf-8-sig") as csvfile:
    reader = csv.DictReader(csvfile)
    for data in reader:
        order_name = data["Name"]
        order_type = data["Type"]
        order_cost = data["Cost"]

        if order_name not in cost_detail:
            cost_detail[order_name] = {order_type: order_cost}
        else:
            cost_detail[order_name][order_type] = order_cost

with open(actual_csv_path, 'r', encoding="utf-8-sig") as file:
    csvreader = csv.DictReader(file)
    for row in csvreader:
        order_number = row["訂單編號"]
        order_money = row["金額"]
        actual_money[order_number] = order_money

with open(csv_path, 'r', encoding="utf-8-sig") as file:
    csvreader = csv.DictReader(file)
    for row in csvreader:
        order_number = row["訂單編號"]
        order_status = row["訂單狀態"]

        if order_status == "不成立" or order_status == "訂單狀態" or order_number == "":
            # print(order_status, "不成立")
            continue

        title = row["商品名稱"].replace(" ", "").replace('"', '')
        type_row = row["商品選項名稱"].replace(" ", "")
        quantity = int(row["數量"].replace(".0", ""))
        returned_quantity = int(row["退貨數量"].replace(".0", "") or "0")
        price = int(row["商品活動價格"].replace(".0", ""))
        platform_fee = int(row["成交手續費"].replace(".0", ""))
        sys_fee = int(row["金流與系統處理費"].replace(".0", ""))
        shop_discount = int(row["賣家負擔優惠券"].replace(".0", ""))
        other_fee = int(row["其他服務費"].replace(".0", ""))
        ship_type = row["寄送方式"]
        order_fail_reason = row["不成立原因"]
        order_reback_reason = row["退貨 / 退款狀態"]
    

        if order_number not in order_detail and re.findall("[a-z0-9]", order_number) and order_fail_reason == "":
            order_detail[order_number] = {}
            order_detail[order_number]["fee"] = shop_discount + platform_fee + sys_fee + other_fee
            order_detail[order_number]["shop_discount"] = shop_discount
            clientShipMent = int(row["買家支付運費"].replace(".0", ""))
            totlaSellOrder = int(row["商品總價"].replace(".0", ""))
            shopeePayShipment = int(row["蝦皮補助運費"].replace(".0", ""))

            if totlaSellOrder <= free_shipment and "宅配" in ship_type:
                order_detail[order_number]["client_ship"] = clientShipMent
                cold = cold + 1

            # 全家冷凍/嘉里快遞：買家支付運費=0 代表賣家負擔，從入帳扣除
            if "全家冷凍" in ship_type and clientShipMent == 0:
                if shopeePayShipment != 0:
                    order_detail[order_number]["client_ship"] = -family_shipment + shopeePayShipment
                else:
                    order_detail[order_number]["client_ship"] = -family_shipment
                cold = cold + 1
            elif "嘉里快遞" in ship_type and clientShipMent == 0:
                order_detail[order_number]["client_ship"] = -ke_shipment
                cold = cold + 1
            elif "賣家宅配：冷凍" in ship_type and clientShipMent != 0:
                order_detail[order_number]["client_ship"] = user_cold_shipment
                cold = cold + 1

        if re.findall("[a-z0-9]", order_number) and order_fail_reason == "":
            detail = order_detail[order_number]
            detail["ordered_quantity"] = detail.get("ordered_quantity", 0) + quantity
            detail["returned_quantity"] = detail.get("returned_quantity", 0) + returned_quantity
            if order_reback_reason == "已同意申請":
                detail["has_approved_return"] = True

            if "sell_total" not in order_detail[order_number]:
                order_detail[order_number]["sell_total"] = int(
                    price * (quantity))
            else:
                order_detail[order_number]["sell_total"] = (price * (quantity)) + order_detail[order_number]["sell_total"]


        if type_row == "":
            type_row = "big"

        if title not in order_summary:
            order_summary[title] = {type_row: quantity}
        elif type_row not in order_summary[title]:
            order_summary[title][type_row] = quantity
        else:
            order_summary[title][type_row] = quantity + \
                order_summary[title][type_row]

with open(csv_path, 'r', encoding="utf-8-sig") as file:
    csvreader = csv.DictReader(file)
    for row in csvreader:
        order_number = row["訂單編號"]
        order_fail_reason = row["不成立原因"]
        price = int(row["商品活動價格"].replace(".0", ""))
        if row["退貨數量"] == "":
            continue
        else:
            revert_quantity = int(row["退貨數量"].replace(".0", ""))

        if order_number in order_detail and order_fail_reason == "" and revert_quantity > 0:
            order_detail[order_number]["sell_total"] = order_detail[order_number]["sell_total"] - (price * (revert_quantity))


total_fee = 0
total_sell = 0
total_cost = 0
total_client_ship = 0

single_unit = {}

# The fee amounts listed in order.csv are used as-is.  Do not infer refunds from return status.

for id, detail in order_detail.items():
    total_fee = detail["fee"] + total_fee
    total_sell = detail["sell_total"] + total_sell
    if "client_ship" in detail:
        total_client_ship = detail["client_ship"] + total_client_ship

for order, order_type in order_summary.items():
    if order not in total:
        total[order] = 0

    for i, k in order_type.items():
        try:
            cost_value = float(cost_detail.get(order, {}).get(i))
            total[order] = total.get(order) + cost_value * float(k)
        except:
            missing_costs.add((order, i))
            append_to_file("fail_file", f"{order} +  {i}")
            
 
    total_cost = total_cost + total[order]

total_actual_income = sum(int(actual_money[id]) for id in order_detail if id in actual_money)
profit = round(total_sell - total_cost - total_fee + total_client_ship - shipment_cost - ad_cost)
wallet_profit = total_actual_income - round(total_cost) - shipment_cost - ad_cost
profit_diff = profit - wallet_profit

gross_profit = total_sell - round(total_cost)
other_fees = total_fee - total_client_ship + shipment_cost + ad_cost
balance_check = gross_profit - other_fees - profit

print("-" * 45)
print("           財務摘要")
print("-" * 45)
print(f"  商品總銷售額     : {total_sell:>10,}")
print(f"  成本             : {round(total_cost):>10,}")
print(f"  毛利（銷售-成本）: {gross_profit:>10,}")
print("-" * 45)
print(f"  平台手續費       : {total_fee:>10,}")
print(f"  買家運費補貼     : {total_client_ship:>10,}")
print(f"  運費成本         : {shipment_cost:>10,}")
print(f"  廣告費           : {ad_cost:>10,}")
print(f"  其他費用小計     : {other_fees:>10,}")
print("-" * 45)
print(f"  淨利潤（公式）   : {profit:>10,}")
print(f"  淨利潤（錢包驗證): {wallet_profit:>10,}")
print(f"  蝦皮錢包總收入   : {total_actual_income:>10,}")
print(f"  冷凍/宅配 訂單數 : {cold:>10,}")
print("-" * 45)
print(f"  平衡檢查（應為0）: {balance_check:>+10,}  （毛利-其他費用-淨利潤）")
if profit_diff != 0:
    print(f"  ⚠ 錢包差異       : {profit_diff:>+10,}")
else:
    print(f"  ✓ 錢包驗證一致")
print("-" * 45)

mismatch_orders = []
missing_orders = []

for id, detail in order_detail.items():
    if id not in actual_money:
        missing_orders.append(id)
        continue

    actual_enter_money = actual_money[id]
    excel_order_money = detail["sell_total"] - detail["fee"]

    if "client_ship" in detail:
        if detail["client_ship"] < 0:
            excel_order_money = excel_order_money + detail["client_ship"]
        elif detail["shop_discount"] != detail["client_ship"]:
            excel_order_money = excel_order_money + detail["client_ship"]

    if int(actual_enter_money) != int(excel_order_money):
        mismatch_orders.append((id, actual_enter_money, excel_order_money))

if missing_orders:
    print(f"\n【蝦皮錢包未入帳】共 {len(missing_orders)} 筆")
    for id in missing_orders:
        print(f"  {id}")

if mismatch_orders:
    print(f"\n【金額對不上】共 {len(mismatch_orders)} 筆")
    print(f"  {'訂單編號':<25} {'實際入帳':>10} {'帳面金額':>10} {'差額':>8}")
    print("  " + "-" * 55)
    for id, actual, excel in mismatch_orders:
        diff = int(actual) - int(excel)
        print(f"  {id:<25} {int(actual):>10,} {int(excel):>10,} {diff:>+8,}")

if not missing_orders and not mismatch_orders:
    print("\n✓ 所有訂單金額核對無誤")

if missing_costs:
    added = append_missing_costs(spreadsheet, workspace_name, missing_costs)
    print(f"\n【已新增 {added} 筆缺漏成本到 Google Sheet】請至 '{workspace_name}' 填入金額")
    if added < len(missing_costs):
        print(f"  （{len(missing_costs) - added} 筆已存在，略過）")

# 從檔名取出期間，例如 Order.all.20260101_20260131 → report_202601
period_match = re.search(r'Order\.all\.(\d{6})', excel_path)
report_sheet_name = f"report_{period_match.group(1)}" if period_match else "report"

summary = {
    "total_sell":          total_sell,
    "total_cost":          round(total_cost),
    "gross_profit":        gross_profit,
    "total_fee":           total_fee,
    "total_client_ship":   total_client_ship,
    "shipment_cost":       shipment_cost,
    "ad_cost":             ad_cost,
    "other_fees":          other_fees,
    "profit":              profit,
    "wallet_profit":       wallet_profit,
    "total_actual_income": total_actual_income,
    "cold":                cold,
    "balance_check":       balance_check,
}

write_report_sheet(spreadsheet, report_sheet_name, summary, mismatch_orders, missing_orders)
print(f"\n報表已寫入 Google Sheet：'{report_sheet_name}'")
