"""
命令行入口 — 基估宝 CLI

用法:
  python main.py                    交互模式
  python main.py search <关键词>     搜索基金
  python main.py add <基金代码>      添加基金到自选
  python main.py remove <基金代码>   从自选移除基金
  python main.py watch              查看自选基金实时估值
  python main.py detail <基金代码>   查看基金详情 + 重仓股
  python main.py index              查看大盘指数
  python main.py list               列出所有自选基金
"""
import sys

# Windows 控制台 UTF-8 编码修复
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from .app import FundApp, BLUE, BOLD, RED, YELLOW, GRAY, GREEN, RESET


def print_usage():
    print(f"""
{BOLD}{BLUE}  基估宝 Python 版 — 基金实时估值查看工具{RESET}
  {GRAY}数据来源：天天基金 / 东方财富 / 腾讯财经{RESET}

{BOLD}  用法:{RESET}
    python main.py                    交互模式
    python main.py search <关键词>     搜索基金
    python main.py add <基金代码>      添加基金到自选
    python main.py remove <基金代码>   从自选移除基金
    python main.py watch              查看自选基金实时估值
    python main.py detail <基金代码>   查看基金详情 + 重仓股
    python main.py index              查看大盘指数
    python main.py list               列出所有自选基金
    python main.py help               显示此帮助

{BOLD}  示例:{RESET}
    python main.py search 新能源
    python main.py add 000001
    python main.py watch
    python main.py detail 110022
    python main.py index
""")


def interactive_mode(app: FundApp):
    """交互模式（无命令行参数时进入）"""
    print(f"\n{BOLD}{BLUE}  🏦 基估宝 — 交互模式{RESET}")
    print(f"  {GRAY}输入 help 查看命令，输入 quit 退出{RESET}\n")

    while True:
        try:
            cmd = input(f"  {BOLD}基估宝>{RESET} ").strip()
            if not cmd:
                continue

            parts = cmd.split(maxsplit=1)
            action = parts[0].lower()
            arg = parts[1] if len(parts) > 1 else ""

            if action in ("q", "quit", "exit"):
                print(f"  {GRAY}再见!{RESET}")
                break
            elif action in ("h", "help"):
                print_usage()
            elif action in ("s", "search"):
                if arg:
                    app.search(arg)
                else:
                    kw = input(f"  {GRAY}输入搜索关键词: {RESET}")
                    if kw:
                        app.search(kw)
            elif action in ("a", "add"):
                if arg:
                    app.add(arg)
                else:
                    c = input(f"  {GRAY}输入基金代码: {RESET}")
                    if c:
                        app.add(c)
            elif action in ("r", "remove", "rm"):
                if arg:
                    app.remove(arg)
                else:
                    c = input(f"  {GRAY}输入要移除的基金代码: {RESET}")
                    if c:
                        app.remove(c)
            elif action in ("w", "watch"):
                app.watch()
            elif action in ("d", "detail"):
                if arg:
                    app.detail(arg)
                else:
                    c = input(f"  {GRAY}输入基金代码: {RESET}")
                    if c:
                        app.detail(c)
            elif action in ("i", "index"):
                app.index()
            elif action in ("l", "list"):
                app.list_funds()
            else:
                print(f"  {RED}未知命令: {action}，输入 help 查看帮助{RESET}")

        except KeyboardInterrupt:
            print(f"\n  {GRAY}再见!{RESET}")
            break
        except EOFError:
            break


def main():
    app = FundApp()
    app.init_defaults()

    if len(sys.argv) < 2:
        interactive_mode(app)
    else:
        cmd = sys.argv[1].lower()
        arg = sys.argv[2] if len(sys.argv) > 2 else ""

        if cmd == "search":
            app.search(arg)
        elif cmd == "add":
            app.add(arg)
        elif cmd == "remove":
            app.remove(arg)
        elif cmd == "watch":
            app.watch()
        elif cmd == "detail":
            app.detail(arg)
        elif cmd == "index":
            app.index()
        elif cmd == "list":
            app.list_funds()
        elif cmd in ("help", "-h", "--help"):
            print_usage()
        else:
            print(f"  {RED}未知命令: {cmd}{RESET}")
            print_usage()


if __name__ == "__main__":
    main()
