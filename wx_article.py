# -*- coding: utf-8 -*-
"""公众号文章正文提取（纯 python，带 POC cookie）。用法: python wx_article.py <URL>"""
from __future__ import annotations

import html as _html
import os
import re
import sys
import urllib.request

import main

_BLOCK = re.compile(r"<(script|style)\b.*?</\1>", re.S | re.I)
_TAG = re.compile(r"<[^>]+>")
_TITLE = re.compile(r'<h1[^>]*id="activity-name"[^>]*>(.*?)</h1>', re.S)
_AUTHOR = re.compile(r'id="js_name"[^>]*>(.*?)</', re.S)
_DATE = re.compile(r'id="publish_time"[^>]*>(.*?)</', re.S)
_CONTENT = re.compile(r'<div[^>]*id="js_content"[^>]*>(.*?)</div>\s*<script', re.S)


def _clean(s: str) -> str:
    s = _html.unescape(_TAG.sub("\n", s))
    return re.sub(r"\n{2,}", "\n", re.sub(r"[ \t\u3000]+", " ", s)).strip()


def fetch(url: str, timeout: int = 30) -> dict:
    headers = {"User-Agent": main.UA, "Referer": main.HOME + "/",
               "Accept-Language": "zh-CN,zh;q=0.9"}
    ck = main.wx_cookie_header()
    if ck:
        headers["Cookie"] = ck
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        page = resp.read().decode("utf-8", "replace")
        status = resp.status
    if "wappoc_appmsgcaptcha" in page or "环境异常" in page[:4096]:
        return {"status": status, "poc_blocked": True, "bytes": len(page.encode())}
    m = _CONTENT.search(page)
    text = _clean(m.group(1)) if m else ""
    t = _TITLE.search(page); a = _AUTHOR.search(page); d = _DATE.search(page)
    return {
        "status": status, "poc_blocked": False, "bytes": len(page.encode()),
        "title": _clean(t.group(1)) if t else "",
        "author": _clean(a.group(1)) if a else "",
        "date": _clean(d.group(1)) if d else "",
        "text": text, "text_len": len(text),
    }


if __name__ == "__main__":
    r = fetch(sys.argv[1])
    if r.get("poc_blocked"):
        print("[POC] 被 wappoc_appmsgcaptcha 拦下：先在 9333 浏览器里打开任一篇文章，再 python gate_cookie.py --wx")
    for k in ("status", "bytes", "title", "author", "date", "text_len"):
        if k in r:
            print("%-9s %s" % (k, r[k]))
    if r.get("text"):
        print("----")
        print(r["text"][:400])
