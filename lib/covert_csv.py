import pandas as pd


def covert_excel_to_csv(excel_path, csv_path):
    read_file = pd.read_excel(excel_path)
    read_file.to_csv (csv_path, index = None, header=True)


    return 