from lib.covert_csv import convert_excel_to_csv, remove_csv_row
from lib.google_sheet_api import connect_sheet, get_sheet_data
import csv
import re
import os
from dotenv import load_dotenv

load_dotenv()

def append_to_file(filename, text):
    with open(filename, 'a') as file:
        file.write(text + '\n')


# Change path to covert which excel file to csv. Use python3 __main__.py to trigger script.
PASSWORD = os.getenv("PASSWORD")
excel_name = 'Order.all.20250701_20250731'
actual_money_excel = "my_balance_transaction_report.shopee.20250525_20250825"
excel_path = f'/Users/pf/Downloads/{excel_name}.xlsx'
family_shipment = 120
ke_shipment = 105
actual_excel_path = f'/Users/pf/Downloads/{actual_money_excel}.xlsx'
csv_path = r'./order.csv'
actual_csv_path = r'./balance.csv'
order_detail = {}
order_summary = {}
cost_detail = {}
total = {}
reject_order = {}
actual_money = {}
cold = 0
shipment_cost = 0
free_shipment = 1200
ad_cost = 0
spreadsheet_name = "shopee"
workspace_name = "cost"

convert_excel_to_csv(excel_path, csv_path, PASSWORD)
convert_excel_to_csv(actual_excel_path, actual_csv_path)
remove_csv_row(actual_csv_path)
spreadsheet = connect_sheet(spreadsheet_name)
cost_data = get_sheet_data(spreadsheet, workspace_name)


for data in cost_data:
    order_name = data["Name"]
    order_type = data["Type"]
    order_cost = data["Cost"]

    if order_name not in cost_detail:
        cost_detail[order_name] = {order_type: order_cost}
    else:
        cost_detail[order_name][order_type] = order_cost

with open(actual_csv_path, 'r') as file:
    csvreader = csv.DictReader(file)
    for row in csvreader:
        order_number = row["訂單編號"]
        order_money = row["金額"]
        actual_money[order_number] = order_money


with open(csv_path, 'r') as file:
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
        price = int(row["商品活動價格"].replace(".0", ""))
        platform_fee = int(row["成交手續費"].replace(".0", ""))
        sys_fee = int(row["金流與系統處理費"].replace(".0", ""))
        shop_discount = int(row["賣場優惠券"].replace(".0", ""))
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

            if totlaSellOrder <= free_shipment and "宅配" in ship_type:
                order_detail[order_number]["client_ship"] = clientShipMent
                cold = cold + 1

            # if totlaSellOrder <= free_shipment and "全家冷凍" in ship_type:
            #     order_detail[order_number]["client_ship"] = clientShipMent
                # cold = cold + 1  全家冷凍不用算, 因為買家自付120, 蝦皮會代付運費

        if re.findall("[a-z0-9]", order_number) and order_fail_reason == "":
            if "sell_total" not in order_detail[order_number]:
                order_detail[order_number]["sell_total"] = int(
                    price * (quantity))
            else:
                order_detail[order_number]["sell_total"] = (price * (quantity)) + order_detail[order_number]["sell_total"]

        if order_detail[order_number]["sell_total"] >= free_shipment:
            if "全家冷凍" in ship_type:
                order_detail[order_number]["client_ship"] = -family_shipment
                cold = cold + 1
            elif "嘉里快遞" in ship_type:
                order_detail[order_number]["client_ship"] = -ke_shipment
                cold = cold + 1
            
            cold = cold + 1


        if type_row == "":
            type_row = "big"

        if title not in order_summary:
            order_summary[title] = {type_row: quantity}
        elif type_row not in order_summary[title]:
            order_summary[title][type_row] = quantity
        else:
            order_summary[title][type_row] = quantity + \
                order_summary[title][type_row]

        if order_reback_reason == "已同意申請":
            if title not in reject_order:
                reject_order[title] = {type_row: quantity}
            elif type_row not in reject_order[title]:
                reject_order[title][type_row] = quantity
            else:
                reject_order[title][type_row] = quantity + \
                    reject_order[title][type_row]


with open(csv_path, 'r') as file:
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
            text = f"{order} +  {i}"
            append_to_file("fail_file", text)
            
 
    total_cost = total_cost + total[order]

for reject, reject_content in reject_order.items():
    for name, quality in reject_content.items():
        try:
            total_cost = total_cost + float(cost_detail[reject][name]) * float(quality)
        except:
            text = f"{order} +  {i}"
            append_to_file("fail_file", text)

print(order_detail)
print("total cost:\t", round(total_cost))
print("total fee:\t", total_fee, "\ntotal sell:\t", total_sell, "\ncold sell:\t", cold, "\nshipment with client:\t", total_client_ship, "\nshipment:\t", shipment_cost, "\nad cost\t", ad_cost)
print("profit(total_sell - total_cost - total_fee + total_client_ship - shipment_cost - ad_cost)\t", round(total_sell - total_cost - total_fee + total_client_ship - shipment_cost - ad_cost))

for id, detail in order_detail.items():
    if id not in actual_money:
        print("蝦皮錢包未入帳: ", id)
        continue

    actual_enter_money = actual_money[id]
    excel_order_money = detail["sell_total"] - detail["fee"]

    if "client_ship" in detail:
        if detail["client_ship"] < 0:
            excel_order_money = excel_order_money + detail["client_ship"]
        elif detail["shop_discount"] != detail["client_ship"]:
            excel_order_money = excel_order_money + detail["client_ship"]

    if int(actual_enter_money) != int(excel_order_money):
        print("蝦皮錢包與帳面上金額對不上: ", id, actual_enter_money, excel_order_money)
