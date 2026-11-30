import pandas as pd
import msoffcrypto
import pandas as pd
from io import BytesIO


def convert_excel_to_csv(excel_path, csv_path, password=None):
    if password:
        buffer = BytesIO()
        with open(excel_path, "rb") as f:
            office_file = msoffcrypto.OfficeFile(f)
            office_file.load_key(password=password)  # 解密
            office_file.decrypt(buffer)  # 解密後寫入 buffer

        # 使用 pandas 讀取解密後的 Excel
        read_file = pd.read_excel(buffer, engine="openpyxl")
        read_file.to_csv(csv_path, index=None, header=True, encoding="utf-8-sig")
    else:
        read_file = pd.read_excel(excel_path)
        read_file.to_csv(csv_path, index=None, header=True, encoding="utf-8-sig")

    return 

def remove_csv_row(file_path):
    # 讀取 CSV 檔案
    df = pd.read_csv(file_path, skiprows=lambda x: x < 10)  # 先跳過前幾行

    # 找到 "交易明細" 所在的行
    start_row = df[df.iloc[:, 0] == "交易日期"].index[0]

    # 只保留 "交易明細" 後的行
    df = df.iloc[start_row:]

    # 重新設定標題
    df.columns = df.iloc[0]  # 第一行作為標題
    df = df[1:].reset_index(drop=True)  # 刪除標題行並重設索引

    # 存回新的 CSV 檔案
    df.to_csv(file_path, index=False, encoding="utf-8-sig")

