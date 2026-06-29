# 矯正署商城庫存檢查器

自動監控 [矯正署商城商品頁](https://shop.mjac.moj.gov.tw/06/_pages/product/show.php?num=66) 庫存狀態，每天 08:00 / 20:00 各檢查一次並寄信通知。

## 通知邏輯

| 頁面狀態 | 通知內容 |
|---------|---------|
| 出現「加入購物車」或「立即結帳」 | 現在有貨 🎉 |
| 出現「貨到通知我」 | 目前還在等通知 📦 |

## 方案一：GitHub Actions 排程（推薦，免費）

### 設定步驟

1. 把 `choco/` 資料夾推到 GitHub repo
2. 到 repo → Settings → Secrets and variables → Actions
3. 新增以下 Repository Secrets：
   - `SMTP_USER`：寄件信箱（如 Gmail）
   - `SMTP_PASS`：應用程式密碼（非一般登入密碼）

### Gmail 應用程式密碼取得方式

1. 前往 https://myaccount.google.com/apppasswords
2. 選擇「郵件」→ 產生密碼
3. 將產生的 16 碼密碼填入 `SMTP_PASS`

### 排程時間

- `0 0 * * *` → UTC 00:00 = 台灣 08:00
- `0 12 * * *` → UTC 12:00 = 台灣 20:00

也可以到 Actions 頁面手動觸發 (workflow_dispatch)。

## 方案二：Airflow DAG

如果你有 Airflow 環境，把 `dags/mjac_stock_checker.py` 放到 Airflow 的 dags 資料夾，並修改裡面的 SMTP 設定即可。

## 檔案結構

```
choco/
├── .github/
│   └── workflows/
│       └── stock_checker.yml    # GitHub Actions 排程設定
├── dags/
│   └── mjac_stock_checker.py   # Airflow DAG 版本
├── stock_checker.py             # 獨立腳本（GitHub Actions 呼叫）
├── requirements.txt
└── README.md
```
