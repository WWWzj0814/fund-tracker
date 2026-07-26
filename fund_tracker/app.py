"""
业务逻辑层

封装基金业务操作：搜索、自选管理、估值查看、详情、大盘指数。
连接 Storage（持久化）和 FundAPI（数据获取）。
"""
from datetime import datetime

from .storage import Storage, DEFAULT_FUNDS
from .fund_api import FundAPI

# ANSI 颜色
RED = "\033[91m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
GRAY = "\033[90m"
BOLD = "\033[1m"
RESET = "\033[0m"


class FundApp:
    """主应用类"""

    def __init__(self):
        self.storage = Storage()
        self.api = FundAPI()

    # ---------- 初始化 ----------
    def init_defaults(self):
        """首次运行添加示例基金；回填已有基金的空名称"""
        for code in self.storage.watchlist:
            stored_name = self.storage.funds.get(code, {}).get("name", "")
            if not stored_name:
                pz = self.api._get_fund_pingzhongdata(code)
                if pz and pz.get("name"):
                    self.storage.update_fund_name(code, pz["name"])

        if not self.storage.watchlist:
            print(f"\n  {YELLOW}首次运行，添加默认示例基金...{RESET}")
            for code in DEFAULT_FUNDS:
                name = ""
                pz = self.api._get_fund_pingzhongdata(code)
                if pz and pz.get("name"):
                    name = pz["name"]
                self.storage.add_fund(code, name)

    # ---------- 搜索 ----------
    def search(self, keyword: str):
        print(f"\n{BLUE}{BOLD}🔍 搜索基金: {keyword}{RESET}\n")
        results = self.api.search_funds(keyword)
        if not results:
            print(f"  {GRAY}未找到匹配的基金{RESET}")
            return
        print(f"  {GRAY}找到 {len(results)} 个结果:{RESET}\n")
        print(f"  {'代码':<8} {'名称':<24} {'类型':<10} {'拼音':<12}")
        print(f"  {'─' * 6} {'─' * 22} {'─' * 8} {'─' * 10}")
        for f in results[:20]:
            print(f"  {f['code']:<8} {f['name']:<24} {f['type']:<10} {f['pinyin']:<12}")

    # ---------- 自选管理 ----------
    def add(self, code: str):
        print(f"\n{BLUE}{BOLD}📌 添加基金: {code}{RESET}\n")
        name = ""
        results = self.api.search_funds(code)
        if results:
            for r in results:
                if r["code"] == code:
                    name = r["name"]
                    break
            if not name:
                name = results[0]["name"]
        if not name:
            pz = self.api._get_fund_pingzhongdata(code)
            if pz and pz.get("name"):
                name = pz["name"]
        self.storage.add_fund(code, name)
        print(f"  {GREEN}✓ 已添加 {code} {name} 到自选列表{RESET}")

    def remove(self, code: str):
        self.storage.remove_fund(code)
        print(f"\n  {YELLOW}✓ 已移除 {code}{RESET}")

    def list_funds(self):
        codes = self.storage.watchlist
        if codes:
            print(f"\n  {BOLD}自选基金列表 ({len(codes)} 个):{RESET}")
            for c in codes:
                name = self.storage.funds.get(c, {}).get("name", "")
                print(f"    {c}  {name}")
            print()
        else:
            print(f"\n  {GRAY}自选列表为空{RESET}\n")

    # ---------- 实时估值 ----------
    def watch(self):
        codes = self.storage.watchlist
        if not codes:
            print(f"\n  {GRAY}自选列表为空，使用 'python main.py add <代码>' 添加基金{RESET}")
            return

        is_td = self.api._is_trading_day()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        trading_status = f"{GREEN}交易日{RESET}" if is_td else f"{YELLOW}非交易日{RESET}"

        print(f"\n{BLUE}{BOLD}📊 基金实时估值{RESET}")
        print(f"  {GRAY}更新时间: {now_str}  |  今天: {trading_status}{GRAY}")
        if not is_td:
            print(f"  {YELLOW}  非交易日无实时估值，以下为最新净值数据{RESET}")
        print()

        valuations = self.api.get_fund_valuation(codes)

        hdr = f"  {'代码':<8} {'基金名称':<20} {'估算净值':>10} {'估算涨跌':>10} {'最新净值':>10} {'净值日期':<12} {'状态':<8}"
        print(hdr)
        print(f"  {'─' * 6} {'─' * 18} {'─' * 8} {'─' * 8} {'─' * 8} {'─' * 10} {'─' * 6}")

        today_str = datetime.now().strftime("%Y-%m-%d")
        for code in codes:
            v = valuations.get(code)
            if v and (v.get("name") or v.get("nav")):
                name = (v.get("name", "") or self.storage.funds.get(code, {}).get("name", ""))[:18]
                gz = f"{v['estimate_nav']:.4f}" if v.get("estimate_nav") else "  —"
                gszzl = v.get("estimate_change_pct")
                if gszzl is not None:
                    gszzl_str = f"{gszzl:+.2f}%"
                    gszzl_color = RED if gszzl > 0 else GREEN if gszzl < 0 else ""
                else:
                    gszzl_str = "  —"
                    gszzl_color = ""
                dwjz = f"{v['nav']:.4f}" if v.get("nav") else "  —"
                jzrq = v.get("nav_date", "—")[:10]
                et = v.get("estimate_time", "")
                has_estimate = bool(et and et[:10] == today_str)
                if has_estimate:
                    status = f"{GREEN}实时{RESET}"
                elif et:
                    status = f"{GRAY}{et[5:10]}{RESET}"
                else:
                    status = f"{GRAY}—{RESET}"
                print(
                    f"  {code:<8} {name:<20} {gz:>10} "
                    f"{gszzl_color}{gszzl_str:>10}{RESET} {dwjz:>10} {jzrq:<12} {status}"
                )
            else:
                name = self.storage.funds.get(code, {}).get("name", "未知")[:18]
                print(f"  {code:<8} {name:<20} {'—':>10} {'—':>10} {'—':>10} {'—':<12} {GRAY}无数据{RESET}")
        print()

    # ---------- 基金详情 ----------
    def detail(self, code: str):
        print(f"\n{BLUE}{BOLD}🔎 基金详情: {code}{RESET}\n")
        valuations = self.api.get_fund_valuation([code])
        v = valuations.get(code)

        if v:
            print(f"  {BOLD}基金名称:{RESET} {v.get('name', code)}")
            print(f"  {BOLD}基金代码:{RESET} {code}")
            if v.get("estimate_nav"):
                print(f"  {BOLD}估算净值:{RESET} {v['estimate_nav']:.4f}")
            if v.get("estimate_change_pct") is not None:
                gszzl = v["estimate_change_pct"]
                color = RED if gszzl > 0 else GREEN if gszzl < 0 else ""
                print(f"  {BOLD}估算涨跌:{RESET} {color}{gszzl:+.2f}%{RESET}")
            if v.get("nav"):
                print(f"  {BOLD}最新净值:{RESET} {v['nav']:.4f} (日期: {v.get('nav_date', '-')})")
            if v.get("nav_change_pct") is not None:
                zzl = v["nav_change_pct"]
                color = RED if zzl > 0 else GREEN if zzl < 0 else ""
                print(f"  {BOLD}最新涨跌:{RESET} {color}{zzl:+.2f}%{RESET}")
            print(f"  {BOLD}估值时间:{RESET} {v.get('estimate_time', '-')}")

        # 重仓股
        print(f"\n  {BOLD}📦 前十大重仓股:{RESET}\n")
        holdings = self.api.get_fund_holdings(code)
        if not holdings:
            print(f"  {GRAY}  暂无重仓股数据{RESET}")
            return

        stock_codes = [h["stock_code"] for h in holdings]
        quotes = self.api.get_stock_quotes(stock_codes)

        print(f"  {'股票名称':<12} {'代码':<8} {'占比':>8} {'现价':>8} {'涨跌幅':>10} {'行业':<8}")
        print(f"  {'─' * 10} {'─' * 6} {'─' * 6} {'─' * 6} {'─' * 8} {'─' * 6}")
        for h in holdings:
            sc = str(h["stock_code"])
            q = quotes.get(sc, {})
            price = f"{q['price']:.2f}" if q.get("price") else "—"
            change = q.get("change_pct")
            if change is not None:
                change_str = f"{change:+.2f}%"
                change_color = RED if change > 0 else GREEN if change < 0 else ""
            else:
                change_str = "—"
                change_color = ""
            ratio = h.get("ratio", 0) or 0
            industry = h.get("industry", "")[:6]
            print(
                f"  {h['stock_name']:<12} {sc:<8} {ratio:>7.2f}% "
                f"{price:>8} {change_color}{change_str:>10}{RESET} {industry:<8}"
            )
        print()

    # ---------- 大盘指数 ----------
    def index(self):
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"\n{BLUE}{BOLD}📈 大盘指数{RESET}")
        print(f"  {GRAY}更新时间: {now_str}{RESET}\n")
        indices = self.api.get_market_index()
        print(f"  {'指数名称':<10} {'最新价':>10} {'涨跌幅':>10} {'涨跌额':>10} {'最高':>10} {'最低':>10}")
        print(f"  {'─' * 8} {'─' * 8} {'─' * 8} {'─' * 8} {'─' * 8} {'─' * 8}")
        for name, data in indices.items():
            price = f"{data['price']:.2f}"
            change = data.get("change_pct", 0)
            change_color = RED if change > 0 else GREEN if change < 0 else ""
            change_str = f"{change:+.2f}%"
            change_val = f"{data.get('change_value', 0):+.2f}"
            high = f"{data.get('high', 0):.2f}"
            low = f"{data.get('low', 0):.2f}"
            print(
                f"  {name:<10} {price:>10} {change_color}{change_str:>10}{RESET} "
                f"{change_val:>10} {high:>10} {low:>10}"
            )
        print()
