FROM python:3.11.5-slim-bullseye

ENV TZ=Asia/Taipei


RUN pip install pandas
RUN pip install openpyxl
RUN pip install xlrd
RUN pip install msoffcrypto-tool
RUN pip install gspread google-auth
RUN pip install python-dotenv

WORKDIR /opt/app
