import pandas as pd
import msoffcrypto
import pandas as pd
from io import BytesIO


def covert_excel_to_csv(excel_path, csv_path):
    password = ""
    buffer = BytesIO()
    with open(excel_path, "rb") as f:
        office_file = msoffcrypto.OfficeFile(f)
        office_file.load_key(password=password)  # 解密
        office_file.decrypt(buffer)  # 解密後寫入 buffer

    # 使用 pandas 讀取解密後的 Excel
    read_file = pd.read_excel(buffer, engine="openpyxl")
    read_file.to_csv (csv_path, index = None, header=True)


    return 