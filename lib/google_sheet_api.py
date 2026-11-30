import gspread
from gspread.exceptions import WorksheetNotFound
from google.oauth2.service_account import Credentials

COST_HEADERS = ("Name", "Type", "Cost")


def get_cost_records(worksheet):
    """Return the cost rows without requiring an exact worksheet header layout.

    gspread's ``expected_headers`` rejects a sheet if it contains any extra
    columns or its columns are in a different order.  The cost sheet only
    needs Name, Type, and Cost, so read those columns by name instead.
    """
    values = worksheet.get_all_values()
    if not values:
        return []

    header_positions = {
        header.strip(): index
        for index, header in enumerate(values[0])
        if header.strip() in COST_HEADERS
    }
    missing_headers = [header for header in COST_HEADERS if header not in header_positions]
    if missing_headers:
        raise ValueError(
            f"Worksheet '{worksheet.title}' must contain the columns "
            f"Name, Type, and Cost. Missing: {', '.join(missing_headers)}."
        )

    records = []
    for row in values[1:]:
        record = {
            header: row[index] if index < len(row) else ""
            for header, index in header_positions.items()
        }
        if any(record.values()):
            records.append(record)

    return records


def connect_sheet(sheet_name):
    # 設置憑證和範圍
    scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
    creds = Credentials.from_service_account_file('./gcm-3-0-b8192-8aa07e809ab6.json', scopes=scope)

    # 授權客戶端
    client = gspread.authorize(creds)

    # 打開Google Sheets
    spreadsheet = client.open(sheet_name)

    return spreadsheet

def get_sheet_data(spreadsheet, workspaceName):
    worksheet = spreadsheet.worksheet(workspaceName)

    return get_cost_records(worksheet)

def deduplicate_sheet(spreadsheet, workspaceName):
    """
    合併 (Name, Type) 相同的列，有 Cost 的優先保留，回傳刪除筆數。
    """
    worksheet = spreadsheet.worksheet(workspaceName)
    existing = get_cost_records(worksheet)

    seen = {}
    for row in existing:
        key = (row["Name"], row["Type"])
        if key not in seen or (not seen[key]["Cost"] and row["Cost"]):
            seen[key] = row

    removed = len(existing) - len(seen)
    if removed > 0:
        worksheet.clear()
        worksheet.append_row(["Name", "Type", "Cost"])
        rows = [[r["Name"], r["Type"], r["Cost"]] for r in seen.values()]
        if rows:
            worksheet.append_rows(rows, value_input_option="USER_ENTERED")

    return removed

def write_report_sheet(spreadsheet, sheet_name, summary, mismatch_orders, missing_orders):
    """
    建立（或覆寫）一個 sheet，將財務摘要、金額對不上、未入帳訂單寫入。
    """
    try:
        worksheet = spreadsheet.worksheet(sheet_name)
        worksheet.clear()
    except WorksheetNotFound:
        worksheet = spreadsheet.add_worksheet(title=sheet_name, rows=200, cols=10)

    rows = []

    # 財務摘要
    rows.append(["財務摘要", ""])
    rows.append(["項目", "金額"])
    rows.append(["商品總銷售額",      summary["total_sell"]])
    rows.append(["成本",              summary["total_cost"]])
    rows.append(["毛利（銷售-成本）", summary["gross_profit"]])
    rows.append(["平台手續費",        summary["total_fee"]])
    rows.append(["買家運費補貼",      summary["total_client_ship"]])
    rows.append(["運費成本",          summary["shipment_cost"]])
    rows.append(["廣告費",            summary["ad_cost"]])
    rows.append(["其他費用小計",      summary["other_fees"]])
    rows.append(["淨利潤（公式）",    summary["profit"]])
    rows.append(["淨利潤（錢包驗證）",summary["wallet_profit"]])
    rows.append(["蝦皮錢包總收入",    summary["total_actual_income"]])
    rows.append(["冷凍/宅配 訂單數",  summary["cold"]])
    rows.append(["平衡檢查（應為0）", summary["balance_check"]])
    rows.append([])

    # 金額對不上
    rows.append(["【金額對不上】", f"共 {len(mismatch_orders)} 筆"])
    if mismatch_orders:
        rows.append(["訂單編號", "實際入帳", "帳面金額", "差額"])
        for id, actual, excel in mismatch_orders:
            diff = int(actual) - int(excel)
            rows.append([id, int(actual), int(excel), diff])
    rows.append([])

    # 未入帳
    rows.append(["【蝦皮錢包未入帳】", f"共 {len(missing_orders)} 筆"])
    for id in missing_orders:
        rows.append([id])

    worksheet.append_rows(rows, value_input_option="USER_ENTERED")

def append_missing_costs(spreadsheet, workspaceName, missing_items):
    """
    missing_items: set of (name, type) tuples
    Appends rows with empty Cost for each missing item not already in the sheet.
    """
    worksheet = spreadsheet.worksheet(workspaceName)
    existing = get_cost_records(worksheet)
    existing_keys = {(row["Name"], row["Type"]) for row in existing}

    rows_to_add = [
        [name, item_type, ""]
        for name, item_type in sorted(missing_items)
        if (name, item_type) not in existing_keys
    ]

    if rows_to_add:
        worksheet.append_rows(rows_to_add, value_input_option="USER_ENTERED")

    return len(rows_to_add)
