from lib.covert_csv import covert_excel_to_csv
import csv
import re

# Change path to covert which excel file to csv. Use python3 __main__.py to trigger script.
excel_name = input("excel name")
excel_path = f'/Users/pf/Downloads/{excel_name}.xlsx'
csv_path = r'./a.csv'
order_detail = {}
order_summary = {}
cost_detail = {}
total = {}
shipment_cost = int(input("運費"))
ad_cost = int(input("廣告費"))

covert_excel_to_csv(excel_path, csv_path)
cold = 0

with open("/Users/pf/andy/order-shopee/cost.csv", 'r') as file:
    csvreader = csv.reader(file)
    for row in csvreader:
        if row[0] not in cost_detail:
            cost_detail[row[0]] = {row[1]: row[2]}
        else:
            cost_detail[row[0]][row[1]] = row[2]


with open(csv_path, 'r') as file:
    csvreader = csv.reader(file)
    for row in csvreader:
        if row[1] == "不成立" or row[1] == "訂單狀態":
            print(row[0], "不成立")
            continue

        if row[0] not in order_detail and re.findall("[a-z0-9]", row[0]) and row[2] == "" and row[3] == "":
            order_detail[row[0]] = {}
            order_detail[row[0]]["fee"] = int(row[15].replace(
                ".0", "")) + int(row[18].replace(".0", "")) + int(row[20].replace(".0", ""))
            clientShipMent = int(row[7].replace(".0", ""))
            totlaSellOrder = int(row[6].replace(".0", ""))

            if clientShipMent > 80 or totlaSellOrder >= 1500:
                order_detail[row[0]]["client_ship"] = clientShipMent
                cold = cold + 1

        if re.findall("[a-z0-9]", row[0]) and row[2] == "" and row[3] == "":
            print(f"sell {row[23]} {row[26]}, count {row[29]}", int(
                    row[26].replace(".0", "")) * int(row[29].replace(".0", "")))
            if "sell_total" not in order_detail[row[0]]:
                order_detail[row[0]]["sell_total"] = int(
                    row[26].replace(".0", "")) * int(row[29].replace(".0", ""))
            else:
                order_detail[row[0]]["sell_total"] = (int(row[26].replace(
                    ".0", "")) * int(row[29].replace(".0", ""))) + order_detail[row[0]]["sell_total"]

        if row[24] == "":
            row[24] = "big"
        title = row[23].replace(" ", "").replace('"', '')
        type_row = row[24].replace(" ", "")
        much = int(row[29].replace(".0", ""))
        if title not in order_summary:
            order_summary[title] = {type_row: much}
        elif type_row not in order_summary[title]:
            order_summary[title][type_row] = much
        else:
            order_summary[title][type_row] = much + \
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
