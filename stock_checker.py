"""
矯正署商城庫存檢查（獨立腳本，供 GitHub Actions 排程使用）
追蹤商品:
  - num=66 生巧克力-伯爵紅茶風味(大)
  - num=65 生巧克力-原味(大)
每天 08:00 / 20:00 (Asia/Taipei) 各執行一次
如果頁面出現「加入購物車」或「立即結帳」→ 寄信通知「現在有貨」
如果頁面出現「貨到通知我」→ 寄信通知「目前還在等通知」
"""

import os
import smtplib
from email.mime.text import MIMEText
from datetime import datetime
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

# 載入 .env（本機測試用，GitHub Actions 會用 Secrets）
load_dotenv(Path(__file__).parent / ".env")

# ======================== 設定 ========================
PRODUCTS = [
    {
        "name": "生巧克力-伯爵紅茶風味(大)",
        "url": "https://shop.mjac.moj.gov.tw/06/_pages/product/show.php?num=66",
        "data_no": "66",
    },
    {
        "name": "生巧克力-原味(大)",
        "url": "https://shop.mjac.moj.gov.tw/06/_pages/product/show.php?num=65",
        "data_no": "65",
    },
    {
        "name": "桃妮 生巧克力",
        "url": "https://shop.mjac.moj.gov.tw/03/_pages/product/show.php?num=54",
        "data_no": "54",
    },
    {
        "name": "宜蘭 生可可",
        "url": "https://shop.mjac.moj.gov.tw/19/_pages/product/show.php?num=33",
        "data_no": "33",
    },
]

TO_EMAIL = os.getenv("TO_EMAIL", "catalinakuowork@gmail.com")
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASS", "")


def check_stock(url: str) -> str:
    """
    檢查單一商品庫存狀態
    Returns:
        "in_stock" = 有貨（加入購物車/立即結帳）
        "waiting" = 缺貨（貨到通知我）
        "display_only" = 展示中
    """
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/126.0.0.0 Safari/537.36"
        )
    }
    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")

    # 有貨 → 頁面會有 class 含 "canbuy" 的按鈕（加入購物車 / 立即結帳）
    add_cart_btn = soup.find("div", class_="addtocart")
    buy_now_btn = soup.find("div", class_="buynow")

    if add_cart_btn and "canbuy" in add_cart_btn.get("class", []):
        return "in_stock"
    if buy_now_btn and "canbuy" in buy_now_btn.get("class", []):
        return "in_stock"

    # 檢查 nobuy 按鈕的文字來區分「貨到通知我」和「展示中」
    nobuy_btns = soup.find_all("div", id="nobuy")
    for btn in nobuy_btns:
        if "d-block" in btn.get("class", []):
            text = btn.get_text(strip=True)
            if "展示中" in text:
                return "display_only"

    return "waiting"


def send_notification(results: list[dict]):
    """寄送通知信（一封包含所有商品狀態）"""
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 組合信件內容
    lines = []
    any_in_stock = False

    for item in results:
        name = item["name"]
        url = item["url"]
        status = item["status"]

        if status == "in_stock":
            any_in_stock = True
            lines.append(f"✅ {name} → 現在有貨！趕快去搶購 🛒")
        elif status == "display_only":
            lines.append(f"🖼️ {name} → 展示中（尚未開賣）")
        else:
            lines.append(f"⏳ {name} → 目前還在等通知，尚未補貨")
        lines.append(f"   商品頁面: {url}")
        lines.append("")

    if any_in_stock:
        subject = "🎉 矯正署商城有貨了！"
    else:
        subject = "📦 矯正署商城庫存通知"

    body = "\n".join(lines) + f"\n檢查時間: {now_str}"

    msg = MIMEText(body, "plain", "utf-8")
    msg["From"] = SMTP_USER
    msg["To"] = TO_EMAIL
    msg["Subject"] = subject

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.starttls()
        server.login(SMTP_USER, SMTP_PASS)
        server.sendmail(SMTP_USER, TO_EMAIL, msg.as_string())

    print(f"✅ 已寄送通知信至 {TO_EMAIL}")


def main():
    if not SMTP_USER or not SMTP_PASS:
        raise ValueError(
            "請設定環境變數 SMTP_USER 和 SMTP_PASS（GitHub Secrets）"
        )

    results = []
    for product in PRODUCTS:
        print(f"🔍 正在檢查: {product['name']} ({product['url']})")
        status = check_stock(product["url"])
        status_map = {
            "in_stock": "有貨 ✅",
            "waiting": "缺貨 ❌（貨到通知我）",
            "display_only": "展示中 🖼️",
        }
        print(f"   📊 庫存狀態: {status_map.get(status, status)}")
        results.append({
            "name": product["name"],
            "url": product["url"],
            "status": status,
        })

    send_notification(results)


if __name__ == "__main__":
    main()
