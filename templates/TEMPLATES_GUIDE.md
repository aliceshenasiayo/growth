# eDM 模板說明

## 模板清單

| 檔案 | 適用場景 | 商品數量 | 風格 |
|------|---------|---------|------|
| template_01_hero_single_cta.html | 單一主題、主打品牌形象或節慶活動 | 0（純文案） | 簡潔現代 |
| template_02_multi_product_grid.html | 多商品優惠清單、一般旅遊行程 | 最多 3 個 | 白底橘色 |
| template_03_cruise_itinerary.html | 郵輪、高端旅遊產品 | 最多 2 個 | 深藍金色奢華 |

## 佔位符命名規則

- `[XXX]` → 需替換的內容
- `[HERO_IMAGE]` → Hero Banner 圖片 URL
- `[PRODUCT_N_IMAGE]` → 第 N 個商品圖片（N=1,2,3）
- `[PRODUCT_N_URL]` → 第 N 個商品連結
- `[CTA_URL]` → 主要行動按鈕連結
- `[UNSUBSCRIBE_URL]` → 取消訂閱連結（Omeisegment 變數）
- `[LOGO_URL]` → AsiaYo Logo URL

## 新增模板

1. 複製現有模板為 `template_0N_描述.html`
2. 使用相同的 `[佔位符]` 命名規則
3. 在此文件更新模板清單
