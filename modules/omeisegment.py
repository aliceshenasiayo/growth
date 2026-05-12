"""Playwright 自動化 - Omeisegment eDM 建立"""

import os
import time
from playwright.sync_api import sync_playwright, Page


def login(page: Page):
    url = os.getenv("OMEISEGMENT_URL", "https://app.omeisegment.com")
    email = os.getenv("OMEISEGMENT_EMAIL")
    password = os.getenv("OMEISEGMENT_PASSWORD")

    page.goto(f"{url}/login")
    page.wait_for_load_state("networkidle")

    page.fill('input[type="email"], input[name="email"]', email)
    page.fill('input[type="password"], input[name="password"]', password)
    page.click('button[type="submit"]')
    page.wait_for_load_state("networkidle")
    print("✓ 已登入 Omeisegment")


def create_edm(
    html_content: str,
    subject: str,
    preview_text: str,
    campaign_name: str,
    source_edm_name: str = None,
    headless: bool = False
):
    """
    在 Omeisegment 中建立新 eDM：
    1. 登入
    2. 複製現有 eDM（若提供 source_edm_name）或建立新的
    3. 貼入 HTML、主旨、預覽文字
    """
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()

        try:
            login(page)
            _navigate_to_campaigns(page)

            if source_edm_name:
                _duplicate_campaign(page, source_edm_name, campaign_name)
            else:
                _create_new_campaign(page, campaign_name)

            _fill_edm_details(page, subject, preview_text)
            _paste_html(page, html_content)

            print(f"✓ eDM 已建立：{campaign_name}")
        finally:
            # 截圖存檔供確認
            screenshot_path = f"./output/{campaign_name}_screenshot.png"
            page.screenshot(path=screenshot_path)
            print(f"✓ 截圖已存至：{screenshot_path}")
            browser.close()


def _navigate_to_campaigns(page: Page):
    """導航至 eDM / Campaigns 頁面"""
    url = os.getenv("OMEISEGMENT_URL", "https://app.omeisegment.com")
    page.goto(f"{url}/campaigns")
    page.wait_for_load_state("networkidle")
    time.sleep(1)


def _duplicate_campaign(page: Page, source_name: str, new_name: str):
    """找到來源 eDM 並複製"""
    # 搜尋來源 eDM
    search_input = page.locator('input[placeholder*="search"], input[placeholder*="搜尋"]').first
    if search_input.is_visible():
        search_input.fill(source_name)
        time.sleep(1)

    # 點選更多選單 → 複製
    row = page.locator(f'tr:has-text("{source_name}"), .campaign-item:has-text("{source_name}")').first
    row.locator('button[aria-label*="more"], .more-actions, .dropdown-toggle').click()
    page.locator('text=複製, text=Duplicate, text=Copy').first.click()
    page.wait_for_load_state("networkidle")

    # 修改名稱
    name_input = page.locator('input[placeholder*="名稱"], input[name="name"]').first
    if name_input.is_visible():
        name_input.clear()
        name_input.fill(new_name)
    print(f"✓ 已複製並命名為：{new_name}")


def _create_new_campaign(page: Page, campaign_name: str):
    """建立全新 eDM"""
    page.locator('button:has-text("建立"), button:has-text("Create"), a:has-text("New")').first.click()
    page.wait_for_load_state("networkidle")

    name_input = page.locator('input[placeholder*="名稱"], input[name="name"]').first
    if name_input.is_visible():
        name_input.fill(campaign_name)
    print(f"✓ 已建立新 eDM：{campaign_name}")


def _fill_edm_details(page: Page, subject: str, preview_text: str):
    """填入主旨與預覽文字"""
    subject_input = page.locator('input[name="subject"], input[placeholder*="主旨"], input[placeholder*="Subject"]').first
    if subject_input.is_visible():
        subject_input.clear()
        subject_input.fill(subject)

    preview_input = page.locator('input[name="preview"], input[placeholder*="預覽"], input[placeholder*="Preview"]').first
    if preview_input.is_visible():
        preview_input.clear()
        preview_input.fill(preview_text)

    print("✓ 已填入主旨與預覽文字")


def _paste_html(page: Page, html_content: str):
    """切換至 HTML 編輯模式並貼入內容"""
    # 嘗試點選「HTML 編輯」或「程式碼」按鈕
    html_btn = page.locator(
        'button:has-text("HTML"), button:has-text("程式碼"), '
        'a:has-text("HTML Editor"), [data-tab="html"]'
    ).first
    if html_btn.is_visible():
        html_btn.click()
        time.sleep(1)

    # 找到 textarea 或 CodeMirror 編輯器
    textarea = page.locator("textarea.html-editor, .CodeMirror textarea, textarea[name='html']").first
    if textarea.is_visible():
        textarea.click()
        page.keyboard.press("Control+A")
        page.keyboard.type(html_content)
    else:
        # 嘗試透過 JavaScript 設定編輯器內容
        page.evaluate(f"""
            const editor = window.emailEditor || window.htmlEditor;
            if (editor && editor.setContent) editor.setContent({repr(html_content)});
            else {{
                const ta = document.querySelector('textarea');
                if (ta) ta.value = {repr(html_content)};
            }}
        """)

    print("✓ 已貼入 HTML 內容")

    # 儲存
    save_btn = page.locator('button:has-text("儲存"), button:has-text("Save")').first
    if save_btn.is_visible():
        save_btn.click()
        page.wait_for_load_state("networkidle")
        print("✓ 已儲存")
