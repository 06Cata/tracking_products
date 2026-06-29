"""
矯正署商城庫存檢查 DAG
目標網址: https://shop.mjac.moj.gov.tw/06/_pages/product/show.php?num=74
每天 08:00 / 20:00 (Asia/Taipei) 各執行一次
如果頁面出現「加入購物車」或「立即結帳」→ 寄信通知「現在有貨」
如果頁面出現「貨到通知我」→ 寄信通知「目前還在等通知」
"""

import smtplib
from email.mime.text import MIMEText
from datetime import datetime, timedelta

import requests
from bs4 import BeautifulSoup

from airflow import DAG
from airflow.operators.python import PythonOperator


# ======================== 設定 ========================
TARGET_URL = "https://shop.mjac.moj.gov.tw/06/_pages/product/show.php?num=74"
TO_EMAIL = "catalinakuowork@gmail.com"

# SMTP 設定 — 請在 Airflow Variables 或環境變數中設定
# 這裡用 Gmail SMTP 為範例，需要開啟「應用程式密碼」
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USER = "your_email@gmail.com"       # TODO: 換成你的寄件信箱
SMTP_PASS = "your_app_password"          # TODO: 換成應用程式密碼


# ======================== 功能函式 ========================
def check_stock_and_notify(**kwargs):
    """檢查庫存狀態並寄送通知信"""

    # 1. 抓取網頁
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/126.0.0.0 Safari/537.36"
        )
    }
    resp = requests.get(TARGET_URL, headers=headers, timeout=30)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")

    # 2. 判斷庫存狀態
    # 有貨: 出現 class="addtocart canbuy" 或 class="buynow canbuy"
    # 沒貨: 出現 id="nobuy" 且 d-block (可見)
    add_cart_btn = soup.find("div", class_="addtocart")
    buy_now_btn = soup.find("div", class_="buynow")
    no_buy_btn = soup.find("div", id="nobuy", attrs={"data-no": "67"})

    in_stock = False
    if add_cart_btn and "canbuy" in add_cart_btn.get("class", []):
        in_stock = True
    elif buy_now_btn and "canbuy" in buy_now_btn.get("class", []):
        in_stock = True

    # 也檢查 nobuy 是否為 d-block（顯示中）
    nobuy_visible = False
    if no_buy_btn and "d-block" in no_buy_btn.get("class", []):
        nobuy_visible = True

    # 決定通知內容
    if in_stock:
        subject = "🎉 矯正署商城有貨了！"
        body = (
            f"商品頁面: {TARGET_URL}\n\n"
            f"生巧克力-伯爵紅茶風味 現在有貨！趕快去搶購 🛒\n\n"
            f"檢查時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )
    else:
        subject = "📦 矯正署商城庫存通知"
        body = (
            f"商品頁面: {TARGET_URL}\n\n"
            f"生巧克力-伯爵紅茶風味 目前還在等通知，尚未補貨。\n\n"
            f"檢查時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )

    print(f"庫存狀態: {'有貨' if in_stock else '缺貨'}")
    print(f"Subject: {subject}")

    # 3. 寄送 Email
    msg = MIMEText(body, "plain", "utf-8")
    msg["From"] = SMTP_USER
    msg["To"] = TO_EMAIL
    msg["Subject"] = subject

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.starttls()
        server.login(SMTP_USER, SMTP_PASS)
        server.sendmail(SMTP_USER, TO_EMAIL, msg.as_string())

    print(f"✅ 已寄送通知信至 {TO_EMAIL}")


# ======================== DAG 定義 ========================
default_args = {
    "owner": "catalina",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=3),
}

with DAG(
    dag_id="mjac_stock_checker",
    default_args=default_args,
    description="每天 08:00 / 20:00 檢查矯正署商城庫存並寄信通知",
    # Cron: 每天 0:00 和 12:00 UTC = 台灣時間 08:00 和 20:00
    schedule_interval="0 0,12 * * *",
    start_date=datetime(2025, 6, 29),
    catchup=False,
    tags=["stock-checker", "notification"],
) as dag:

    check_task = PythonOperator(
        task_id="check_stock_and_notify",
        python_callable=check_stock_and_notify,
    )
