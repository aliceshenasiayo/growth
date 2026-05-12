"""Google Sheets API - 抓取商品清單資料"""

import os
import json
from google.oauth2 import service_account
from googleapiclient.discovery import build


SCOPES = ["https://www.googleapis.com/auth/spreadsheets.readonly"]


def get_service():
    cred_path = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON", "./credentials/google_service_account.json")
    creds = service_account.Credentials.from_service_account_file(cred_path, scopes=SCOPES)
    return build("sheets", "v4", credentials=creds)


def fetch_products(sheet_id: str, sheet_range: str = "Sheet1!A1:Z100") -> list[dict]:
    """
    從 Google Sheet 抓取商品清單，第一列為欄位名稱。
    回傳 list of dict，每個 dict 代表一筆商品。
    """
    service = get_service()
    result = service.spreadsheets().values().get(
        spreadsheetId=sheet_id,
        range=sheet_range
    ).execute()

    rows = result.get("values", [])
    if not rows:
        return []

    headers = rows[0]
    products = []
    for row in rows[1:]:
        # 補齊欄位數量不足的情況
        padded = row + [""] * (len(headers) - len(row))
        products.append(dict(zip(headers, padded)))

    return products


def format_products_text(products: list[dict]) -> str:
    """將商品清單轉為純文字，供 Claude 讀取"""
    lines = []
    for i, p in enumerate(products, 1):
        parts = [f"商品 {i}："]
        for k, v in p.items():
            if v:
                parts.append(f"  {k}：{v}")
        lines.append("\n".join(parts))
    return "\n\n".join(lines)
