#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""so-qq-replay 的 MCP 服务器（stdio，纯标准库）。

把项目能力暴露成 MCP 工具，供 pi / Claude Desktop / Cursor 等客户端直接调用：
  so_search            综合结果检索（标题/链接/来源/摘要/时间）
  so_weixin_articles   公众号文章检索（标题/作者/时间/临时链）
  so_weixin_article    单篇公众号正文（title/author/date/text）
  so_weixin_crawl      关键词批量采集 → JSONL
  so_gate_status       门禁通行证有效性（cookie 是否还能直接取数）
  so_self_test         协议自检（AES-NIST / flight fixture / sign 自洽）

用法（客户端配置里通常就是这个）：
  python C:\\pi\\元宝搜索\\so-qq-replay\\mcp_server.py
"""
from __future__ import annotations

import json
import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import main  # noqa: E402
import wx_article  # noqa: E402  (依赖 main.cookie_header / wx_cookie_header)

SUPPORTED_PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05", "2026-07-28")
SERVER_INFO = {"name": "so-qq-replay", "version": "1.1.0"}

TABS = ["", "weixin_article"]

TOOLS = [
    {
        "name": "so_search",
        "description": "在 so.qq.com（元宝搜索）检索，返回结构化条目：标题、直链、来源、摘要、发布时间。"
                       "tab 为空是综合结果，tab=weixin_article 是公众号结果。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "检索词"},
                "tab": {"type": "string", "enum": TABS, "description": "结果面，默认综合"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 50, "description": "条数，默认 10"},
            },
            "required": ["query"],
        },
        "annotations": {"readOnlyHint": True, "openWorldHint": True},
    },
    {
        "name": "so_weixin_articles",
        "description": "检索公众号文章（tab=weixin_article），返回标题、作者、发布时间与 mp.weixin 临时链接。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "检索词"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 50, "description": "条数，默认 10"},
            },
            "required": ["query"],
        },
        "annotations": {"readOnlyHint": True, "openWorldHint": True},
    },
    {
        "name": "so_weixin_article",
        "description": "取单篇公众号文章正文（依赖 wx_cookies.json 里的 poc_sid 通行证）。"
                       "返回 title / author / date / text_len / text。",
        "inputSchema": {
            "type": "object",
            "properties": {"url": {"type": "string", "description": "mp.weixin.qq.com 文章链接"}},
            "required": ["url"],
        },
        "annotations": {"readOnlyHint": True, "openWorldHint": True},
    },
    {
        "name": "so_weixin_crawl",
        "description": "按关键词批量采集公众号文章：检索 → 抽链接 → 取正文 → 写 JSONL。"
                       "返回落盘路径与成功/被拦计数。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "检索词"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 50, "description": "抓取篇数，默认 10"},
                "interval": {"type": "number", "minimum": 0, "maximum": 30, "description": "篇间隔秒数，默认 3"},
            },
            "required": ["query"],
        },
        "annotations": {"readOnlyHint": False, "openWorldHint": True},
    },
    {
        "name": "so_gate_status",
        "description": "检查门禁通行证是否还能直接取数：读 so_cookies.json 发一次 /isearch，"
                       "返回是否被 captcha 门禁拦下、cookie 数量与过期时间。",
        "inputSchema": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "探针检索词，默认 人工智能"}},
            "required": [],
        },
        "annotations": {"readOnlyHint": True, "openWorldHint": True},
    },
    {
        "name": "so_self_test",
        "description": "协议自检：AES-256-CBC NIST 向量、flight 解析 fixture、sign 自洽。纯离线。",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
]


# ---------------------------------------------------------------------------
# 工具实现
# ---------------------------------------------------------------------------

def _jar_info(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            jar = json.load(f)
    except Exception:
        return {"present": False}
    return {"present": True, "keys": sorted(jar), "count": len(jar)}


def tool_so_search(args: dict) -> dict:
    tab = args.get("tab", "")
    if tab not in TABS:
        raise ValueError("tab 只支持 %r" % (TABS,))
    return main.search(args["query"], tab=tab, limit=int(args.get("limit") or 10))


def tool_so_weixin_articles(args: dict) -> dict:
    res = main.search(args["query"], tab="weixin_article", limit=int(args.get("limit") or 10))
    for it in res.get("items") or []:
        it["author"] = it.get("source") or ""
    return res


def tool_so_weixin_article(args: dict) -> dict:
    r = wx_article.fetch(args["url"])
    if r.get("poc_blocked"):
        raise RuntimeError("被 wappoc_appmsgcaptcha 拦下：先在浏览器里打开任一篇文章，"
                           "再执行 python gate_cookie.py --wx 刷新 poc_sid")
    return r


def tool_so_weixin_crawl(args: dict) -> dict:
    import crawl_wx
    return crawl_wx.crawl(args["query"], int(args.get("limit") or 10),
                          interval=float(args.get("interval") or 3.0))


def tool_so_gate_status(args: dict) -> dict:
    query = args.get("query") or "人工智能"
    so = _jar_info(main.COOKIE_FILE)
    wx = _jar_info(main.WX_COOKIE_FILE)
    out = {"so_cookies": so, "wx_cookies": wx}
    if not so.get("present"):
        out["probe"] = {"error": "没有 so_cookies.json：先在有头浏览器过一次验证码再 gate_cookie.py --export"}
        return out
    try:
        r = main.search(query, limit=3)
        out["probe"] = {"status": r["status"], "captcha_gate": r["captcha_gate"], "count": r["count"],
                        "sample": [i["title"][:40] for i in r["items"][:3]]}
        out["ok"] = not r["captcha_gate"] and r["count"] > 0
    except Exception as e:
        out["probe"] = {"error": repr(e)}
        out["ok"] = False
    return out


def tool_so_self_test(args: dict) -> dict:
    return main.self_test()


HANDLERS = {
    "so_search": tool_so_search,
    "so_weixin_articles": tool_so_weixin_articles,
    "so_weixin_article": tool_so_weixin_article,
    "so_weixin_crawl": tool_so_weixin_crawl,
    "so_gate_status": tool_so_gate_status,
    "so_self_test": tool_so_self_test,
}


# ---------------------------------------------------------------------------
# JSON-RPC over stdio
# ---------------------------------------------------------------------------

def _send(msg: dict) -> None:
    sys.stdout.write(json.dumps(msg, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def _result(rid, result) -> None:
    _send({"jsonrpc": "2.0", "id": rid, "result": result})


def _error(rid, code: int, message: str, data=None) -> None:
    err = {"code": code, "message": message}
    if data is not None:
        err["data"] = data
    _send({"jsonrpc": "2.0", "id": rid, "error": err})


def handle(req: dict):
    method = req.get("method")
    rid = req.get("id")
    params = req.get("params") or {}

    if method == "initialize":
        want = params.get("protocolVersion")
        ver = want if want in SUPPORTED_PROTOCOLS else "2025-06-18"
        return {"protocolVersion": ver,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": SERVER_INFO,
                "instructions": "so.qq.com（元宝搜索）/ 公众号取数。先跑 so_gate_status 看通行证；"
                                "被 captcha 拦时需要在有头浏览器里人工过一次，再 gate_cookie.py --export --wx。"}

    if method == "ping":
        return {}

    if method in ("tools/list", "resources/list", "resources/templates/list", "prompts/list"):
        if method == "tools/list":
            return {"tools": TOOLS}
        if method == "resources/list":
            return {"resources": []}
        if method == "resources/templates/list":
            return {"resourceTemplates": []}
        return {"prompts": []}

    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        fn = HANDLERS.get(name)
        if fn is None:
            raise KeyError("unknown tool: %s" % name)
        data = fn(args)
        text = json.dumps(data, ensure_ascii=False, indent=1)
        if len(text) > 200_000:
            text = text[:200_000] + "\n…(截断)"
        return {"content": [{"type": "text", "text": text}],
                "structuredContent": data,
                "isError": False}

    raise NotImplementedError("method not supported: %s" % method)


def serve(stdin=None) -> int:
    stdin = stdin or sys.stdin
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception:
            _error(None, -32700, "parse error")
            continue
        if not isinstance(req, dict):
            _error(None, -32600, "invalid request")
            continue
        rid = req.get("id")
        is_notification = "id" not in req
        try:
            out = handle(req)
        except NotImplementedError as e:
            if not is_notification:
                _error(rid, -32601, str(e))
            continue
        except KeyError as e:
            if not is_notification:
                _error(rid, -32602, str(e))
            continue
        except Exception as e:
            sys.stderr.write("%s -> %r\n%s" % (req.get("method"), e, traceback.format_exc()))
            sys.stderr.flush()
            if not is_notification:
                text = json.dumps({"error": repr(e), "tool": (req.get("params") or {}).get("name")},
                                  ensure_ascii=False)
                _send({"jsonrpc": "2.0", "id": rid,
                       "result": {"content": [{"type": "text", "text": text}], "isError": True}})
            continue
        if not is_notification:
            _result(rid, out)
    return 0


if __name__ == "__main__":
    sys.exit(serve())
