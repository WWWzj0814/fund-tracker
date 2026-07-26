"""
基估宝 — 基金实时估值查看工具
================================
用法: python main.py [命令]

命令:
  search <关键词>    搜索基金
  add <基金代码>     添加基金到自选
  remove <基金代码>  从自选移除
  watch             查看自选实时估值
  detail <基金代码>  基金详情+重仓股
  index             大盘指数
  list              自选列表
  help              帮助信息

项目结构:
  fund_tracker/          Python 包
    http_client.py       零依赖 HTTP 工具
    storage.py           JSON 持久化
    fund_api.py          数据获取（天天基金/东方财富/腾讯财经）
    app.py               业务逻辑
    cli.py               命令行界面
  index.html             网页版（双击浏览器打开）
  fund_data.json         本地数据
"""
from fund_tracker.cli import main

if __name__ == "__main__":
    main()
