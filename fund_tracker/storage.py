"""
本地 JSON 持久化存储

模拟原项目 hzm0321/real-time-fund 的 localStorage 封装（Zustand storageStore），
改为 Python 本地 JSON 文件实现。
"""
import json
import os
from datetime import datetime


DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fund_data.json")
DEFAULT_FUNDS = ["000001", "110022", "161725"]


class Storage:
    """本地持久化存储"""

    def __init__(self, filepath: str = DATA_FILE):
        self.filepath = filepath
        self.data = self._load()

    def _load(self) -> dict:
        if os.path.exists(self.filepath):
            try:
                with open(self.filepath, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                pass
        return {
            "funds": {},
            "watchlist": [],
            "holdings": {},
            "created_at": datetime.now().isoformat(),
        }

    def save(self):
        with open(self.filepath, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

    def add_fund(self, code: str, name: str = ""):
        code = str(code).strip()
        if code not in self.data["funds"]:
            self.data["funds"][code] = {
                "name": name,
                "added_at": datetime.now().isoformat(),
            }
        elif name and not self.data["funds"][code].get("name"):
            self.data["funds"][code]["name"] = name
        if code not in self.data["watchlist"]:
            self.data["watchlist"].append(code)
        self.save()

    def update_fund_name(self, code: str, name: str):
        """更新基金名称（如果之前为空）"""
        code = str(code).strip()
        if code in self.data["funds"] and name:
            if not self.data["funds"][code].get("name"):
                self.data["funds"][code]["name"] = name
                self.save()

    def remove_fund(self, code: str):
        code = str(code).strip()
        self.data["watchlist"] = [c for c in self.data["watchlist"] if c != code]
        if code in self.data["funds"]:
            del self.data["funds"][code]
        self.save()

    @property
    def watchlist(self) -> list:
        return self.data.get("watchlist", [])

    @property
    def funds(self) -> dict:
        return self.data.get("funds", {})
