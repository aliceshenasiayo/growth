"""Claude API - 內容規劃與 HTML 生成"""

import os
import anthropic
from pathlib import Path


def get_client():
    return anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))


def plan_edm_content(blog_text: str, products_text: str) -> str:
    """
    Step 1: 根據 blog 內容與商品清單，規劃 eDM 主題、架構、主旨。
    可能建議拆分為 2-3 封。
    """
    client = get_client()

    prompt = f"""你是 AsiaYo 旅行社的 eDM 行銷企劃，專精 CRM 再行銷與用戶喚回。

以下是本次活動的素材：

【Blog 內容】
{blog_text}

【商品清單】
{products_text}

請幫我規劃 eDM 的內容架構，包含：
1. 建議的 eDM 數量（1-3 封）及各封主題說明
2. 每封 eDM 的：
   - 主旨（Email Subject）：吸引人點開，50字以內
   - 預覽文字（Preview Text）：主旨的補充，60字以內
   - 內容區塊架構（Hero Banner 文案、各商品呈現方式、CTA 按鈕文字等）
   - 適合的商品分組（從清單中挑選哪些商品放入此封）
3. 整體行銷策略說明（為何這樣分組、主打什麼訴求）

請以繁體中文回覆，條列清楚方便確認。"""

    message = client.messages.create(
        model="claude-opus-4-7",
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}]
    )
    return message.content[0].text


def select_template(content_plan: str, templates_dir: str = "./templates") -> str:
    """
    Step 2: 根據內容規劃，列出模板選項供用戶選擇。
    回傳建議的模板名稱清單與說明。
    """
    client = get_client()

    template_files = list(Path(templates_dir).glob("*.html"))
    template_names = "\n".join([f"- {t.stem}: {t.name}" for t in template_files])

    prompt = f"""根據以下 eDM 內容規劃，從可用模板中推薦最適合的模板：

【內容規劃摘要】
{content_plan}

【可用模板清單】
{template_names}

請說明：
1. 每封 eDM 建議使用哪個模板，並解釋原因
2. 如果某封 eDM 沒有完全匹配的模板，說明需要哪些調整

以繁體中文回覆，條列清楚。"""

    message = client.messages.create(
        model="claude-opus-4-7",
        max_tokens=2048,
        messages=[{"role": "user", "content": prompt}]
    )
    return message.content[0].text


def generate_html(
    template_path: str,
    content_plan: str,
    edm_index: int = 1,
    blog_text: str = "",
    products_text: str = ""
) -> str:
    """
    Step 3: 根據選定模板與內容規劃，生成完整的 eDM HTML。
    """
    client = get_client()

    template_html = Path(template_path).read_text(encoding="utf-8")

    prompt = f"""你是一位 HTML Email 開發專家。請根據以下資料，生成一封完整的 eDM HTML。

【模板 HTML（請以此為基礎修改）】
{template_html}

【內容規劃（第 {edm_index} 封）】
{content_plan}

【商品資料】
{products_text}

【Blog 素材摘要】
{blog_text[:2000] if blog_text else "（無）"}

要求：
- 以模板結構為基礎，填入實際文案與商品資料
- 保持 Email HTML 相容性（使用 table-based layout，inline CSS）
- 圖片 src 使用描述性佔位符，例如：[HERO_IMAGE] [PRODUCT_1_IMAGE]
- 所有文案使用繁體中文
- CTA 連結使用佔位符：[CTA_URL] [PRODUCT_1_URL]
- 只輸出完整 HTML，不要加說明文字

輸出完整 HTML："""

    message = client.messages.create(
        model="claude-opus-4-7",
        max_tokens=8192,
        messages=[{"role": "user", "content": prompt}]
    )
    return message.content[0].text
