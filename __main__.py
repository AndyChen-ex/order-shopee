from lib.covert_csv import covert_excel_to_csv
import csv
import re

# Change path to covert which excel file to csv. Use python3 __main__.py to trigger script.
excel_name = 'Order.all.20240201_20240229'
excel_path = f'/Users/pf/Downloads/{excel_name}.xlsx'
csv_path = r'./a.csv'
order_detail = {}
order_summary = {}
cost_detail = {}
total = {}
shipment_cost = 6320
ad_cost = 400

covert_excel_to_csv(excel_path, csv_path)

cold = 0

with open("/Users/pf/andy/order-shopee/cost.csv", 'r') as file:
    csvreader = csv.reader(file)
    for row in csvreader:
        order_number = row[0]
        order_status = row[1]
        order_fail_reason = row[2]
        if order_number not in cost_detail:
            cost_detail[order_number] = {order_status: order_fail_reason}
        else:
            cost_detail[order_number][order_status] = order_fail_reason


with open(csv_path, 'r') as file:
    csvreader = csv.reader(file)
    for row in csvreader:
        order_number = row[0]
        order_status = row[1]

        if order_status == "不成立" or order_status == "訂單狀態" or order_number == "":
            print(order_status, "不成立")
            continue

        title = row[24].replace(" ", "").replace('"', '')
        type_row = row[25].replace(" ", "")
        quantity = int(row[30].replace(".0", ""))
        price = int(row[27].replace(".0", ""))
        platform_fee = int(row[18].replace(".0", ""))
        sys_fee = int(row[20].replace(".0", ""))
        shop_discount = int(row[15].replace(".0", ""))
        order_fail_reason = row[2]
        order_reback_reason = row[3]

        if order_number not in order_detail and re.findall("[a-z0-9]", order_number) and order_fail_reason == "" and order_reback_reason == "":
            order_detail[order_number] = {}
            order_detail[order_number]["fee"] = shop_discount + platform_fee + sys_fee
            clientShipMent = int(row[7].replace(".0", ""))
            totlaSellOrder = int(row[6].replace(".0", ""))

            if clientShipMent > 80 or totlaSellOrder >= 1500:
                order_detail[order_number]["client_ship"] = clientShipMent
                cold = cold + 1

        if re.findall("[a-z0-9]", order_number) and order_fail_reason == "" and order_reback_reason == "":
            print(f"sell {title} {price}, count {quantity}", int(
                    price * quantity))
            if "sell_total" not in order_detail[order_number]:
                order_detail[order_number]["sell_total"] = int(
                    price * quantity)
            else:
                order_detail[order_number]["sell_total"] = (price * quantity) + order_detail[order_number]["sell_total"]

        if type_row == "":
            type_row = "big"

        if title not in order_summary:
            order_summary[title] = {type_row: quantity}
        elif type_row not in order_summary[title]:
            order_summary[title][type_row] = quantity
        else:
            order_summary[title][type_row] = quantity + \
                order_summary[title][type_row]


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
        print(order)
        total[order] = float(cost_detail[order][i]) * float(k) + total[order]
 
    total_cost = total_cost + total[order]


print(order_detail)
print("total cost:", total_cost)
print("total fee:", total_fee, "total sell:", total_sell, "cold sell:", cold, "shipment with client:", total_client_ship, "shipment:", shipment_cost, "ad cost", ad_cost)
print("profit", total_sell - total_cost - total_fee + total_client_ship - shipment_cost - ad_cost)
