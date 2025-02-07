from lib.covert_csv import covert_excel_to_csv, remove_csv_row
from lib.google_sheet_api import connet_sheet, get_sheet_data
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
excel_name = 'Order.all.20250101_20250131'
actual_money_excel = "my_balance_transaction_report.shopee.20241107_20250207"
excel_path = f'./{excel_name}.xlsx'
family_shipment = 120
actual_excel_path = f'./{actual_money_excel}.xlsx'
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
ad_cost = 2000
spreadsheet_name = "shopee"
workspace_name = "cost"

covert_excel_to_csv(excel_path, csv_path, PASSWORD)
covert_excel_to_csv(actual_excel_path, actual_csv_path)
remove_csv_row(actual_csv_path)
spreadsheet = connet_sheet(spreadsheet_name)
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
    csvreader = csv.reader(file)
    for row in csvreader:
        order_number = row[3]
        order_money = row[5]
        actual_money[order_number] = order_money


with open(csv_path, 'r') as file:
    csvreader = csv.reader(file)
    for row in csvreader:
        order_number = row[0]
        order_status = row[1]

        if order_status == "不成立" or order_status == "訂單狀態" or order_number == "":
            # print(order_status, "不成立")
            continue

        title = row[24].replace(" ", "").replace('"', '')
        type_row = row[25].replace(" ", "")
        quantity = int(row[30].replace(".0", ""))
        revert_quantity = int(row[31].replace(".0", ""))
        price = int(row[27].replace(".0", ""))
        platform_fee = int(row[18].replace(".0", ""))
        sys_fee = int(row[20].replace(".0", ""))
        shop_discount = int(row[15].replace(".0", ""))
        other_fee = int(row[19].replace(".0", ""))
        ship_type = row[42]
        order_fail_reason = row[2]
        order_reback_reason = row[3]

        if order_number not in order_detail and re.findall("[a-z0-9]", order_number) and order_fail_reason == "":
            order_detail[order_number] = {}
            order_detail[order_number]["fee"] = shop_discount + platform_fee + sys_fee + other_fee
            order_detail[order_number]["shop_discount"] = shop_discount
            clientShipMent = int(row[7].replace(".0", ""))
            totlaSellOrder = int(row[6].replace(".0", ""))

            if totlaSellOrder <= free_shipment and "宅配" in ship_type:
                order_detail[order_number]["client_ship"] = clientShipMent
                cold = cold + 1

            # if totlaSellOrder <= free_shipment and "全家冷凍" in ship_type:
            #     order_detail[order_number]["client_ship"] = clientShipMent
                # cold = cold + 1  全家冷凍不用算, 因為買家自付120, 蝦皮會代付運費

        if re.findall("[a-z0-9]", order_number) and order_fail_reason == "":
            if "sell_total" not in order_detail[order_number]:
                order_detail[order_number]["sell_total"] = int(
                    price * (quantity - revert_quantity))
            else:
                order_detail[order_number]["sell_total"] = (price * (quantity - revert_quantity)) + order_detail[order_number]["sell_total"]

        if order_detail[order_number]["sell_total"] >= free_shipment and "全家冷凍" in ship_type:
                order_detail[order_number]["client_ship"] = -family_shipment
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
            total[order] = float(cost_detail[order][i]) * float(k) + total[order]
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
print("total cost:\t", total_cost)
print("total fee:\t", total_fee, "\ntotal sell:\t", total_sell, "\ncold sell:\t", cold, "\nshipment with client:\t", total_client_ship, "\nshipment:\t", shipment_cost, "\nad cost\t", ad_cost)
print("profit\t", total_sell - total_cost - total_fee + total_client_ship - shipment_cost - ad_cost)

for id, detail in order_detail.items():
    if id not in actual_money:
        print("蝦皮錢包為入帳: ", id)

    actual_enter_money = actual_money[id]
    excel_order_money = detail["sell_total"] - detail["fee"]
    if "client_ship" in detail:
        if detail["client_ship"] < 0:
            excel_order_money = excel_order_money + detail["client_ship"]
        elif detail["shop_discount"] != detail["client_ship"]:
            excel_order_money = excel_order_money + detail["client_ship"]

    if int(actual_enter_money) != int(excel_order_money):
        print("蝦皮錢包與帳面上金額對不上: ", id, actual_enter_money, excel_order_money)
