import gspread
from google.oauth2.service_account import Credentials


def connect_sheet(sheet_name):
    # 設置憑證和範圍
    scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
    creds = Credentials.from_service_account_file('./gcm-3-0-b8192-5696825368d1.json', scopes=scope)

    # 授權客戶端
    client = gspread.authorize(creds)

    # 打開Google Sheets
    spreadsheet = client.open(sheet_name)

    return spreadsheet

def get_sheet_data(spreadsheet, workspaceName):
    # 選擇工作表
    worksheet = spreadsheet.worksheet(workspaceName)

    # 獲取數據
    data = worksheet.get_all_records()

    return data
