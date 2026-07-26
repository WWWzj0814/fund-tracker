# 基估宝 — 基金实时估值查看工具

实时追踪基金净值与持仓变化，支持 **Python CLI** 和 **网页版** 两种使用方式。

## 功能

- 🔍 **基金搜索** — 按名称/代码模糊搜索（东方财富 API）
- 📊 **实时估值** — 交易日查看估算净值与涨跌幅（天天基金 API）
- 📦 **重仓股详情** — 前十大持仓 + 实时股价 + 行业分布（东方财富移动端 API）
- 📈 **大盘指数** — 上证/深证/创业板/科创50/沪深300（腾讯财经）
- ⭐ **自选管理** — 本地 JSON 持久化，添加/移除自选基金

## 快速开始

### Python CLI

```bash
# 零依赖，Python 3.10+ 即可运行
python main.py                  # 交互模式
python main.py search 新能源     # 搜索基金
python main.py add 000001       # 添加自选
python main.py watch            # 查看估值
python main.py detail 110022    # 基金详情+重仓股
python main.py index            # 大盘指数
```

### 网页版

双击 `index.html` 即可在浏览器中打开，无需服务器。

## 技术特点

- **零依赖**：纯 Python 标准库（`urllib`），无需 `pip install`
- **多数据源兜底**：天天基金 → pingzhongdata 自动降级，CORS 友好的 JSONP/Script 注入
- **双端架构**：CLI（ANSI 颜色终端输出）+ HTML（响应式暗色 UI）

## 数据源

| 数据 | API |
|---|---|
| 基金搜索 | `fundsuggest.eastmoney.com` |
| 实时估值 | `fundcomapi.tiantianfunds.com` |
| 持仓+占比 | `fundmobapi.eastmoney.com` |
| 兜底净值 | `fund.eastmoney.com/pingzhongdata` |
| 股票行情 / 大盘 | `qt.gtimg.cn` |

## 项目结构

```
├── main.py                 # CLI 入口
├── index.html              # 网页版
├── fund_tracker/           # Python 核心包
│   ├── http_client.py      # 零依赖 HTTP 工具
│   ├── storage.py          # JSON 持久化
│   ├── fund_api.py         # 数据获取层
│   ├── app.py              # 业务逻辑
│   └── cli.py              # 命令行界面
└── fund_data.json          # 本地数据
```

## 灵感来源

本项目借鉴了 [hzm0321/real-time-fund](https://github.com/hzm0321/real-time-fund) 的数据接口思路，使用 Python + 纯 HTML 重写，去除了 Node.js/React/Supabase 依赖。
