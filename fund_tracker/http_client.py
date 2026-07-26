"""
HTTP 请求工具 — 零依赖（纯标准库 urllib）
"""
import json
from urllib.request import Request, urlopen
from urllib.error import URLError
from urllib.parse import urlencode


def http_get(url, params=None, headers=None, timeout=6, encoding="utf-8"):
    """纯标准库 HTTP GET，返回简易 response（.text, .json()）"""
    if params:
        url = url + "?" + urlencode(params)

    req = Request(url)
    req.add_header("User-Agent",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    if headers:
        for k, v in headers.items():
            req.add_header(k, v)

    try:
        resp = urlopen(req, timeout=timeout)
        raw = resp.read()
        try:
            text = raw.decode(encoding)
        except (UnicodeDecodeError, LookupError):
            text = raw.decode("gbk", errors="replace")
        return _SimpleResponse(text, resp.status)
    except URLError as e:
        raise Exception(f"HTTP 请求失败: {e}")


class _SimpleResponse:
    """模拟 requests.Response 的轻量替代"""
    def __init__(self, text, status):
        self.text = text
        self.status_code = status

    def json(self):
        return json.loads(self.text)
