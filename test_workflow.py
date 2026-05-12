#!/usr/bin/env python3
"""
eDM 工作流程測試腳本（Mock 模式）
不需要 Google Sheets API 或 Omeisegment 帳號即可測試。

用法：
  python test_workflow.py --step all        # 跑完整流程（需 ANTHROPIC_API_KEY）
  python test_workflow.py --step content    # 只測試內容規劃
  python test_workflow.py --step html       # 只測試 HTML 生成
  python test_workflow.py --step template   # 只預覽模板（不呼叫 Claude）
"""

import argparse
import webbrowser
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.prompt import Confirm, Prompt

load_dotenv()
console = Console()

# ── Mock 資料 ────────────────────────────────────────────────────────────────

MOCK_BLOG_TEXT = """
【部落格文章摘要】
夏日郵輪特輯：探索亞洲最美海上風光

今年夏天，AsiaYo 攜手多家頂級郵輪品牌，推出限時優惠行程。
從基隆出發，穿越日本沖繩、石垣島、到沖繩那霸，
或往南探索菲律賓馬尼拉、科隆島的絕美珊瑚礁海域。

特色亮點：
- 全包式艙房享受：早中晚三餐、娛樂設施一應俱全
- 港口停靠時間充裕，可自由安排岸上活動
- 限時早鳥優惠最高 7 折起，部分艙房附贈岸上觀光
- 適合家庭、蜜月、親子旅遊

優惠期限：即日起至 2026/06/30，出發日期 2026/07 - 2026/09
"""

MOCK_PRODUCTS = [
    {
        "商品名": "皇家加勒比海洋自由號｜日韓沖繩 5 晚 6 日",
        "行程天數": "6日5夜",
        "行程日期": "2026/07/10、2026/07/24、2026/08/07",
        "出發港口": "基隆",
        "行經城市": "沖繩那霸、石垣島、宮古島",
        "旅遊國家": "日本",
        "每人原價": "28,000",
        "每人優惠價": "19,600",
        "優惠折扣": "7折",
        "優惠適用艙房": "海景艙、陽台艙"
    },
    {
        "商品名": "麗星郵輪雙子星號｜菲律賓科隆島 4 晚 5 日",
        "行程天數": "5日4夜",
        "行程日期": "2026/07/18、2026/08/01、2026/08/15",
        "出發港口": "高雄",
        "行經城市": "馬尼拉、科隆島",
        "旅遊國家": "菲律賓",
        "每人原價": "22,500",
        "每人優惠價": "15,750",
        "優惠折扣": "7折",
        "優惠適用艙房": "內艙、海景艙"
    },
    {
        "商品名": "公主郵輪珊瑚公主號｜沖繩 & 九州 7 晚 8 日",
        "行程天數": "8日7夜",
        "行程日期": "2026/08/03、2026/08/17、2026/09/01",
        "出發港口": "基隆",
        "行經城市": "沖繩那霸、長崎、福岡",
        "旅遊國家": "日本",
        "每人原價": "45,000",
        "每人優惠價": "31,500",
        "優惠折扣": "7折",
        "優惠適用艙房": "陽台艙、迷你套房"
    },
    {
        "商品名": "挪威郵輪喜悅號｜越南峴港 & 胡志明市 6 晚 7 日",
        "行程天數": "7日6夜",
        "行程日期": "2026/07/25、2026/08/08、2026/08/22",
        "出發港口": "基隆",
        "行經城市": "峴港、胡志明市、芽莊",
        "旅遊國家": "越南",
        "每人原價": "38,000",
        "每人優惠價": "26,600",
        "優惠折扣": "7折",
        "優惠適用艙房": "海景艙、陽台艙、套房"
    },
]


def get_products_text(products):
    from modules.sheets import format_products_text
    return format_products_text(products)


# ── 各步驟測試函式 ────────────────────────────────────────────────────────────

def test_templates():
    """預覽所有模板（不呼叫 Claude API）"""
    console.rule("[bold blue]模板預覽測試[/bold blue]")
    templates = sorted(Path("./templates").glob("*.html"))

    if not templates:
        console.print("[red]templates/ 目錄中沒有模板[/red]")
        return

    for t in templates:
        console.print(f"\n[cyan]模板：{t.name}[/cyan]")
        console.print(f"  路徑：{t}")
        console.print(f"  大小：{t.stat().st_size:,} bytes")

        if Confirm.ask(f"  在瀏覽器中預覽 {t.stem}？"):
            webbrowser.open(f"file://{t.resolve()}")

    console.print("\n[green]✓ 模板預覽完成[/green]")


def test_content_plan():
    """測試 Claude 內容規劃（Step 2）"""
    console.rule("[bold blue]Step 2 測試：Claude 內容規劃[/bold blue]")
    from modules.content import plan_edm_content

    products_text = get_products_text(MOCK_PRODUCTS)
    console.print("[dim]使用 Mock 商品資料（4 筆郵輪行程）[/dim]")
    console.print("[cyan]呼叫 Claude API 規劃 eDM 內容...[/cyan]")

    result = plan_edm_content(MOCK_BLOG_TEXT, products_text)

    console.print(Panel(Markdown(result), title="Claude 規劃結果"))
    save_path = f"./output/test_{datetime.now().strftime('%H%M%S')}_content_plan.md"
    Path("./output").mkdir(exist_ok=True)
    Path(save_path).write_text(result, encoding="utf-8")
    console.print(f"[green]✓ 已儲存至：{save_path}[/green]")
    return result


def test_html_generation(content_plan: str = None):
    """測試 Claude HTML 生成（Step 4）"""
    console.rule("[bold blue]Step 4 測試：HTML 生成[/bold blue]")
    from modules.content import generate_html

    templates = sorted(Path("./templates").glob("*.html"))
    if not templates:
        console.print("[red]沒有可用模板[/red]")
        return

    console.print("[bold]選擇要測試的模板：[/bold]")
    for i, t in enumerate(templates, 1):
        console.print(f"  {i}. {t.stem}")

    choice = Prompt.ask("輸入模板編號", default="1")
    selected = templates[int(choice) - 1]

    if not content_plan:
        content_plan = f"""
第 1 封 eDM：夏日郵輪限時 7 折優惠
主旨：夏日郵輪🚢限時 7 折！基隆出發沖繩、菲律賓任選
預覽文字：4條精選航線早鳥開搶，最低 NT$15,750 起，6/30 截止
Hero 文案：乘風破浪，開啟屬於你的夏日藍調
商品：皇家加勒比海洋自由號、公主郵輪珊瑚公主號
"""

    products_text = get_products_text(MOCK_PRODUCTS)
    console.print(f"[cyan]使用模板：{selected.stem}，呼叫 Claude 生成 HTML...[/cyan]")

    html = generate_html(
        template_path=str(selected),
        content_plan=content_plan,
        edm_index=1,
        blog_text=MOCK_BLOG_TEXT,
        products_text=products_text
    )

    Path("./output").mkdir(exist_ok=True)
    out_path = f"./output/test_{datetime.now().strftime('%H%M%S')}_edm.html"
    Path(out_path).write_text(html, encoding="utf-8")
    console.print(f"[green]✓ HTML 已儲存：{out_path}[/green]")

    if Confirm.ask("在瀏覽器中預覽生成的 HTML？"):
        webbrowser.open(f"file://{Path(out_path).resolve()}")

    return html, out_path


def test_full_flow():
    """跑完整流程（Mock 資料，跳過 Google Sheets 和 Omeisegment）"""
    console.rule("[bold green]完整流程測試（Mock 模式）[/bold green]")
    console.print("[dim]使用 Mock 資料，跳過 Google Sheets 和 Omeisegment 步驟[/dim]\n")

    products_text = get_products_text(MOCK_PRODUCTS)
    console.print(Panel(products_text, title="Mock 商品清單（4 筆）"))

    content_plan = test_content_plan()

    if not Confirm.ask("\n繼續進行 HTML 生成？"):
        return

    html, out_path = test_html_generation(content_plan)

    console.print("\n[bold yellow]Omeisegment 步驟已跳過（Mock 模式）[/bold yellow]")
    console.print(f"HTML 輸出路徑：{out_path}")
    console.rule("[bold green]測試完成[/bold green]")


# ── 入口 ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="eDM 工作流程測試腳本")
    parser.add_argument(
        "--step",
        choices=["all", "template", "content", "html"],
        default="all",
        help="要測試的步驟（預設：all）"
    )
    args = parser.parse_args()

    if args.step == "template":
        test_templates()
    elif args.step == "content":
        test_content_plan()
    elif args.step == "html":
        test_html_generation()
    else:
        test_full_flow()


if __name__ == "__main__":
    main()
