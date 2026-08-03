"""
基金数据获取层

数据源：
  - 天天基金 fundcomapi.tiantianfunds.com → 实时估值
  - 东方财富 fundsuggest.eastmoney.com    → 基金搜索
  - 东方财富 fundmobapi.eastmoney.com     → 基金持仓（含占比）
  - 东方财富 pingzhongdata                → 兜底数据（名称+净值）
  - 腾讯财经 qt.gtimg.cn                  → 股票行情 / 大盘指数
"""
import json
import re
import time
from datetime import datetime

from .http_client import http_get

# ============================================================
# 常量
# ============================================================
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Referer": "https://fund.eastmoney.com/",
}

# 移动端模拟 headers（避免 FundMNInverstPosition 反爬）
MOBILE_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Linux; Android 13; SM-G9910) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Mobile Safari/537.36"
    ),
    "Accept": "application/json",
    "Referer": "https://m.fund.eastmoney.com/",
}


class FundAPI:
    """基金数据 API 封装（所有方法为静态方法，无状态）"""

    # ---------- 基金搜索 ----------
    @staticmethod
    def search_funds(keyword: str) -> list[dict]:
        """搜索基金（东方财富 JSONP → JSON）"""
        url = "https://fundsuggest.eastmoney.com/FundSearch/api/FundSearchAPI.ashx"
        params = {"m": "1", "key": keyword, "_": int(time.time() * 1000)}
        try:
            resp = http_get(url, params=params, headers=HEADERS, timeout=5)
            data = json.loads(resp.text)
            funds = []
            datas = data.get("Datas", [])
            if isinstance(datas, list):
                for item in datas:
                    funds.append({
                        "code": str(item.get("CODE", "")).strip(),
                        "name": str(item.get("NAME", "")).strip(),
                        "type": str(item.get("CATEGORYDESC", "")).strip(),
                        "pinyin": str(item.get("JP", "")).strip(),
                    })
            return funds
        except Exception:
            return []

    # ---------- 交易日判断 ----------
    @staticmethod
    def _is_trading_day() -> bool:
        wd = datetime.now().weekday()  # 0=Mon, 6=Sun
        return wd < 5

    # ---------- pingzhongdata 兜底数据 ----------
    @staticmethod
    def _get_fund_pingzhongdata(code: str) -> dict | None:
        """
        获取基金品种数据（东方财富 pingzhongdata.js）
        包含基金名称、历史净值走势等
        """
        url = f"https://fund.eastmoney.com/pingzhongdata/{code}.js"
        try:
            resp = http_get(url, headers=HEADERS, timeout=8)
            text = resp.text
            if not text or len(text) < 100:
                return None

            result = {"code": code, "name": "", "nav_trend": []}

            name_match = re.search(r'var\s+fS_name\s*=\s*"([^"]*)"', text)
            if name_match:
                result["name"] = name_match.group(1)

            trend_match = re.search(
                r'Data_netWorthTrend\s*=\s*(\[[^\]]*\])', text, re.DOTALL
            )
            if trend_match:
                try:
                    trend_str = trend_match.group(1)
                    trend_str = re.sub(r'new\s+Date\([^)]+\)', 'null', trend_str)
                    trend_data = json.loads(trend_str)
                    if isinstance(trend_data, list):
                        for item in trend_data:
                            ts = item.get("x") if isinstance(item, dict) else None
                            nav = item.get("y") if isinstance(item, dict) else None
                            if ts:
                                date_str = datetime.fromtimestamp(ts / 1000).strftime("%Y-%m-%d")
                                result["nav_trend"].append({
                                    "date": date_str,
                                    "nav": float(nav) if nav else None,
                                })
                except (json.JSONDecodeError, SyntaxError, ValueError):
                    pass

            return result if result["name"] or result["nav_trend"] else None
        except Exception:
            return None

    # ---------- 基金实时估值 ----------
    @staticmethod
    def get_fund_valuation(fund_codes: list[str]) -> dict:
        """
        获取基金估值（双数据源兜底）
        1. 天天基金估值 API（交易日有实时估算净值）
        2. pingzhongdata 兜底（永远有最新净值）
        """
        if not fund_codes:
            return {}

        result = {}
        uncached_codes = list(fund_codes)

        # 第一数据源：天天基金估值 API
        fields = "FCODE,SHORTNAME,GZ,GZZZL,GZTIME,DWJZ,JZRQ,ZZL,TYPE"
        for i in range(0, len(uncached_codes), 50):
            chunk = uncached_codes[i:i + 50]
            url = "https://fundcomapi.tiantianfunds.com/mm/newCore/FundValuationLast"
            params = {"FCODES": ",".join(chunk), "FIELDS": fields}
            try:
                resp = http_get(url, params=params, headers=HEADERS, timeout=8)
                data = resp.json()
                items = data.get("Data") or data.get("data") or []
                if isinstance(items, list):
                    for item in items:
                        # 兼容两种格式：数组 [CODE, NAME, ...] 和对象 {FCODE, SHORTNAME, ...}
                        if isinstance(item, list) and len(item) >= 1:
                            code = str(item[0]).strip() if len(item) > 0 else ""
                            result[code] = {
                                "code": code,
                                "name": str(item[1]).strip() if len(item) > 1 else "",
                                "estimate_nav": float(item[2]) if len(item) > 2 and item[2] else None,
                                "estimate_change_pct": float(item[3]) if len(item) > 3 and item[3] else None,
                                "estimate_time": str(item[4]).strip() if len(item) > 4 else "",
                                "nav": float(item[5]) if len(item) > 5 and item[5] else None,
                                "nav_date": str(item[6]).strip() if len(item) > 6 else "",
                                "nav_change_pct": float(item[7]) if len(item) > 7 and item[7] else None,
                                "type": str(item[10]).strip() if len(item) > 10 else "",
                            }
                        elif isinstance(item, dict):
                            code = str(item.get("FCODE", "")).strip()
                            if code:
                                result[code] = {
                                    "code": code,
                                    "name": str(item.get("SHORTNAME", "")).strip(),
                                    "estimate_nav": float(item["GZ"]) if item.get("GZ") else None,
                                    "estimate_change_pct": float(item["GZZZL"]) if item.get("GZZZL") is not None else None,
                                    "estimate_time": str(item.get("GZTIME", "")).strip(),
                                    "nav": float(item["DWJZ"] or item.get("NAV")) if (item.get("DWJZ") or item.get("NAV")) else None,
                                    "nav_date": str(item.get("JZRQ") or item.get("PDATE", "")).strip(),
                                    "nav_change_pct": float(item["ZZL"]) if item.get("ZZL") is not None else None,
                                    "type": "",
                                }
            except Exception:
                continue

        # 第二数据源：pingzhongdata 兜底（名称或净值缺失时补充）
        for code in uncached_codes:
            if code in result and result[code].get("name") and result[code].get("nav"):
                continue  # 名称和净值都有，跳过
            pz = FundAPI._get_fund_pingzhongdata(code)
            if pz:
                nav = None
                nav_date = ""
                nav_prev = None
                if pz.get("nav_trend") and len(pz["nav_trend"]) >= 2:
                    latest = pz["nav_trend"][-1]
                    prev = pz["nav_trend"][-2]
                    nav = latest.get("nav")
                    nav_date = latest.get("date", "")
                    nav_prev = prev.get("nav")
                elif pz.get("nav_trend"):
                    latest = pz["nav_trend"][-1]
                    nav = latest.get("nav")
                    nav_date = latest.get("date", "")

                nav_change_pct = None
                if nav is not None and nav_prev is not None and nav_prev > 0:
                    nav_change_pct = ((nav - nav_prev) / nav_prev) * 100

                result[code] = {
                    "code": code,
                    "name": pz.get("name", ""),
                    "estimate_nav": None,
                    "estimate_change_pct": None,
                    "estimate_time": "",
                    "nav": nav,
                    "nav_date": nav_date,
                    "nav_change_pct": round(nav_change_pct, 2) if nav_change_pct is not None else None,
                    "type": "",
                }

        # 补充名称
        for code in uncached_codes:
            if code in result and not result[code].get("name"):
                pz = FundAPI._get_fund_pingzhongdata(code)
                if pz and pz.get("name"):
                    result[code]["name"] = pz["name"]

        return result

    # ---------- 基金重仓股 ----------
    @staticmethod
    def get_fund_holdings(fund_code: str) -> list[dict]:
        """
        获取前十大重仓股（含持仓占比、行业）
        主数据源: FundMNInverstPosition（东方财富移动端 API）
        兜底: pingzhongdata.js
        """
        # 主数据源：FundMNInverstPosition（含占比、行业），最多重试3次
        url = (f"https://fundmobapi.eastmoney.com/FundMNewApi/FundMNInverstPosition"
               f"?FCODE={fund_code}&deviceid=Wap&plat=WAP&product=EFund&version=2.0.0")
        for attempt in range(3):
            try:
                resp = http_get(url, headers=MOBILE_HEADERS, timeout=5 + attempt * 3)
                data = resp.json()
                if data.get("Success") and data.get("Datas") and data["Datas"].get("fundStocks"):
                    stocks = data["Datas"]["fundStocks"]
                    if stocks:
                        stock_codes = [str(s.get("GPDM", "")).strip() for s in stocks[:10]]
                        quotes = FundAPI.get_stock_quotes(stock_codes)

                        holdings = []
                        for s in stocks[:10]:
                            sc = str(s.get("GPDM", "")).strip()
                            q = quotes.get(sc, {})
                            try:
                                ratio = float(str(s.get("JZBL", "")).strip())
                            except (ValueError, TypeError):
                                ratio = 0.0
                            holdings.append({
                                "stock_code": sc,
                                "stock_name": str(s.get("GPJC", "")).strip() or q.get("name", sc),
                                "ratio": ratio,
                                "change_type": str(s.get("PCTNVCHGTYPE", "")).strip(),
                                "industry": str(s.get("INDEXNAME", "")).strip(),
                            })
                        return holdings
            except Exception:
                if attempt < 2:
                    time.sleep(1)  # 重试前等1秒

        # 兜底：pingzhongdata.js（只有代码，无占比）
        try:
            resp = http_get(
                f"https://fund.eastmoney.com/pingzhongdata/{fund_code}.js",
                headers=HEADERS, timeout=8
            )
            text = resp.text
            m = re.search(r'stockCodes\s*=\s*(\[[^\]]*\])', text)
            if not m:
                return []
            codes_raw = re.findall(r'"(\d+)"', m.group(1))
            if not codes_raw:
                return []

            stock_codes = []
            for raw in codes_raw:
                if len(raw) >= 7:
                    stock_codes.append(raw[:6])
                elif len(raw) == 6:
                    stock_codes.append(raw)

            if not stock_codes:
                return []

            quotes = FundAPI.get_stock_quotes(stock_codes)
            return [{
                "stock_code": sc,
                "stock_name": quotes.get(sc, {}).get("name", sc),
                "ratio": 0.0,
                "change_type": "",
                "industry": "",
            } for sc in stock_codes[:10]]
        except Exception:
            return []

    # ---------- 股票实时行情 ----------
    @staticmethod
    def get_stock_quotes(stock_codes: list[str]) -> dict:
        """获取股票实时行情（腾讯财经）"""
        if not stock_codes:
            return {}

        tencent_codes = []
        code_map = {}
        for c in stock_codes:
            c = str(c).strip()
            if c.startswith("6"):
                tc = f"sh{c}"
            elif c.startswith(("0", "3", "1")):
                tc = f"sz{c}"
            else:
                tc = c
            tencent_codes.append(tc)
            code_map[tc] = c

        url = f"https://qt.gtimg.cn/q={','.join(tencent_codes)}"
        try:
            resp = http_get(url, headers=HEADERS, timeout=5, encoding="gbk")
            text = resp.text
            result = {}
            for line in text.strip().split("\n"):
                line = line.strip()
                if not line or "=" not in line:
                    continue
                parts = line.split("=", 1)
                if len(parts) < 2:
                    continue
                raw_code = parts[0].replace("v_", "").strip()
                data_str = parts[1].strip().strip('"').strip(";")
                fields = data_str.split("~")
                if len(fields) < 40:
                    continue
                original_code = code_map.get(raw_code, raw_code)
                result[original_code] = {
                    "name": fields[1] if len(fields) > 1 else "",
                    "price": float(fields[3]) if len(fields) > 3 and fields[3] else 0,
                    "change_pct": float(fields[32]) if len(fields) > 32 and fields[32] else 0,
                    "change_value": float(fields[31]) if len(fields) > 31 and fields[31] else 0,
                    "high": float(fields[33]) if len(fields) > 33 and fields[33] else 0,
                    "low": float(fields[34]) if len(fields) > 34 and fields[34] else 0,
                    "time": fields[30] if len(fields) > 30 else "",
                }
            return result
        except Exception:
            return {}

    # ---------- 大盘指数 ----------
    @staticmethod
    def get_market_index() -> dict:
        """获取大盘指数（腾讯财经）"""
        index_codes = {
            "sh000001": "上证指数",
            "sz399001": "深证成指",
            "sz399006": "创业板指",
            "sh000688": "科创50",
            "sh000300": "沪深300",
        }
        url = f"https://qt.gtimg.cn/q={','.join(index_codes.keys())}"
        try:
            resp = http_get(url, headers=HEADERS, timeout=5, encoding="gbk")
            text = resp.text
            result = {}
            for line in text.strip().split("\n"):
                if "=" not in line:
                    continue
                parts = line.split("=", 1)
                raw_code = parts[0].replace("v_", "").strip()
                data_str = parts[1].strip().strip('"').strip(";")
                fields = data_str.split("~")
                if len(fields) < 40:
                    continue
                name = index_codes.get(raw_code, raw_code)
                result[name] = {
                    "price": float(fields[3]) if len(fields) > 3 and fields[3] else 0,
                    "change_pct": float(fields[32]) if len(fields) > 32 and fields[32] else 0,
                    "change_value": float(fields[31]) if len(fields) > 31 and fields[31] else 0,
                    "high": float(fields[33]) if len(fields) > 33 and fields[33] else 0,
                    "low": float(fields[34]) if len(fields) > 34 and fields[34] else 0,
                }
            return result
        except Exception:
            return {}
