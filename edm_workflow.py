#!/usr/bin/env python3
"""
AsiaYo eDM 自動化工作流程
用法: python edm_workflow.py --sheet <SHEET_ID> [--blog <URL_OR_FILE>] [--range <SHEET_RANGE>]
"""

import os
import sys
import argparse
from pathlib import Path
from datetime import datetime
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.markdown import Markdown

load_dotenv()

console = Console()


# ── 工具函式 ────────────────────────────────────────────────────────────────

def fetch_blog(source: str) -> str:
    """抓取 blog 內容：支援 URL 或本地檔案路徑"""
    if source.startswith("http"):
        console.print(f"[cyan]正在抓取 blog：{source}[/cyan]")
        resp = requests.get(source, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        # 移除 script/style，只保留文字
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        article = soup.find("article") or soup.find("main") or soup.body
        return article.get_text(separator="\n", strip=True) if article else soup.get_text()
    else:
        return Path(source).read_text(encoding="utf-8")


def save_output(filename: str, content: str) -> str:
    """儲存輸出至 output/ 目錄"""
    Path("./output").mkdir(exist_ok=True)
    path = f"./output/{filename}"
    Path(path).write_text(content, encoding="utf-8")
    return path


def preview_html_in_browser(html_path: str):
    """用系統預設瀏覽器預覽 HTML"""
    import webbrowser
    webbrowser.open(f"file://{Path(html_path).resolve()}")


def list_templates() -> list[Path]:
    """列出 templates/ 目錄中的所有 HTML 模板"""
    templates = sorted(Path("./templates").glob("*.html"))
    return templates


# ── 主流程 ───────────────────────────────────────────────────────────────────

def run(sheet_id: str, blog_source: str = None, sheet_range: str = "Sheet1!A1:Z100"):
    from modules.sheets import fetch_products, format_products_text
    from modules.content import plan_edm_content, select_template, generate_html
    from modules.omeisegment import create_edm

    timestamp = datetime.now().strftime("%Y%m%d_%H%M")

    # ── STEP 1: 讀取資料 ────────────────────────────────────────────────────
    console.rule("[bold blue]Step 1 / 讀取資料[/bold blue]")

    blog_text = ""
    if blog_source:
        blog_text = fetch_blog(blog_source)
        console.print(f"[green]✓ Blog 內容已讀取（{len(blog_text)} 字元）[/green]")

    console.print("[cyan]正在從 Google Sheets 抓取商品清單...[/cyan]")
    products = fetch_products(sheet_id, sheet_range)
    products_text = format_products_text(products)
    console.print(f"[green]✓ 已載入 {len(products)} 筆商品[/green]")
    console.print(Panel(products_text[:1500] + ("..." if len(products_text) > 1500 else ""), title="商品清單預覽"))

    # ── STEP 2: Claude 規劃 eDM 內容 ────────────────────────────────────────
    console.rule("[bold blue]Step 2 / 規劃 eDM 內容[/bold blue]")
    console.print("[cyan]Claude 正在規劃 eDM 主題與架構...[/cyan]")

    content_plan = plan_edm_content(blog_text, products_text)
    console.print(Panel(Markdown(content_plan), title="eDM 內容規劃"))

    plan_path = save_output(f"{timestamp}_content_plan.md", content_plan)
    console.print(f"[dim]規劃已儲存至：{plan_path}[/dim]")

    if not Confirm.ask("\n[bold]內容規劃是否確認？（確認後進行模板選擇）[/bold]"):
        revised = Prompt.ask("請輸入修改指示（或按 Enter 取消）")
        if revised:
            # 重新生成加上修改指示
            from modules.content import get_client
            client = get_client()
            import anthropic
            msg = client.messages.create(
                model="claude-opus-4-7",
                max_tokens=4096,
                messages=[
                    {"role": "user", "content": f"請根據以下規劃和修改指示，重新輸出修訂後的 eDM 規劃：\n\n【原規劃】\n{content_plan}\n\n【修改指示】\n{revised}"},
                ]
            )
            content_plan = msg.content[0].text
            console.print(Panel(Markdown(content_plan), title="修訂後的 eDM 內容規劃"))
            save_output(f"{timestamp}_content_plan_revised.md", content_plan)
        else:
            console.print("[yellow]已取消。[/yellow]")
            sys.exit(0)

    # ── STEP 3: 選擇模板 ────────────────────────────────────────────────────
    console.rule("[bold blue]Step 3 / 選擇 eDM 模板[/bold blue]")

    templates = list_templates()
    if not templates:
        console.print("[red]錯誤：templates/ 目錄中沒有 HTML 模板，請先新增模板。[/red]")
        sys.exit(1)

    console.print("[cyan]Claude 正在推薦最適合的模板...[/cyan]")
    template_recommendation = select_template(content_plan)
    console.print(Panel(Markdown(template_recommendation), title="模板推薦"))

    console.print("\n[bold]可用模板清單：[/bold]")
    for i, t in enumerate(templates, 1):
        console.print(f"  {i}. {t.stem}")

    # 讓用戶逐封確認模板
    edm_count = int(Prompt.ask("本次共有幾封 eDM？", default="1"))
    selected_templates = []
    for i in range(edm_count):
        choice = Prompt.ask(f"第 {i+1} 封 eDM 使用哪個模板編號？（輸入數字）")
        selected_templates.append(templates[int(choice) - 1])
        console.print(f"[green]✓ 第 {i+1} 封選用：{templates[int(choice)-1].stem}[/green]")

    # ── STEP 4: 生成 HTML ───────────────────────────────────────────────────
    console.rule("[bold blue]Step 4 / 生成 eDM HTML[/bold blue]")

    generated_htmls = []
    subjects = []
    preview_texts = []

    for i, template_path in enumerate(selected_templates, 1):
        console.print(f"[cyan]正在生成第 {i} 封 eDM HTML（使用模板：{template_path.stem}）...[/cyan]")

        html = generate_html(
            template_path=str(template_path),
            content_plan=content_plan,
            edm_index=i,
            blog_text=blog_text,
            products_text=products_text
        )

        html_path = save_output(f"{timestamp}_edm_{i}.html", html)
        generated_htmls.append((html, html_path))
        console.print(f"[green]✓ HTML 已儲存至：{html_path}[/green]")

        # 瀏覽器預覽
        preview_html_in_browser(html_path)
        console.print("[dim]已在瀏覽器開啟預覽[/dim]")

        if not Confirm.ask(f"\n第 {i} 封 HTML 視覺確認是否通過？"):
            console.print("[yellow]請手動編輯 output 目錄中的 HTML 後，重新執行 Step 5 上傳。[/yellow]")
            console.print(f"檔案路徑：{html_path}")
            sys.exit(0)

        # 收集主旨與預覽文字
        subject = Prompt.ask(f"第 {i} 封主旨（Email Subject）")
        preview = Prompt.ask(f"第 {i} 封預覽文字（Preview Text）")
        subjects.append(subject)
        preview_texts.append(preview)

    # ── STEP 5: 上傳至 Omeisegment ──────────────────────────────────────────
    console.rule("[bold blue]Step 5 / 上傳至 Omeisegment[/bold blue]")

    source_edm = Prompt.ask("要複製的來源 eDM 名稱（留空則建立全新）", default="")

    for i, ((html, html_path), subject, preview) in enumerate(zip(generated_htmls, subjects, preview_texts), 1):
        campaign_name = Prompt.ask(f"第 {i} 封 eDM 在 Omeisegment 中的名稱", default=f"AsiaYo_{timestamp}_EDM{i}")

        console.print(f"[cyan]正在建立 Omeisegment eDM：{campaign_name}...[/cyan]")
        create_edm(
            html_content=html,
            subject=subject,
            preview_text=preview,
            campaign_name=campaign_name,
            source_edm_name=source_edm if source_edm else None,
            headless=False  # headless=True 可設為無頭模式
        )

    console.rule("[bold green]完成！[/bold green]")
    console.print(f"[green]✓ 共建立 {edm_count} 封 eDM，所有 HTML 儲存於 ./output/ 目錄。[/green]")


# ── 入口 ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="AsiaYo eDM 自動化工作流程")
    parser.add_argument("--sheet", required=True, help="Google Sheet ID")
    parser.add_argument("--blog", default=None, help="Blog URL 或本地檔案路徑")
    parser.add_argument("--range", default="Sheet1!A1:Z100", help="Sheet 範圍（預設：Sheet1!A1:Z100）")
    args = parser.parse_args()

    run(sheet_id=args.sheet, blog_source=args.blog, sheet_range=args.range)


if __name__ == "__main__":
    main()
