# -*- coding: utf-8 -*-
"""公众号采集：query → /isearch 列表 → mp.weixin 正文 → JSONL
用法: python crawl_wx.py "关键词" [条数] [输出文件]
前置: gate_cookie.py --export 与 --wx（两份 cookie 都在项目目录）
"""
from __future__ import annotations

import html as _html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

import main
import wx_article

HERE = os.path.dirname(os.path.abspath(__file__))
_LINK = re.compile(r'https?://mp\.weixin\.qq\.com/s[^"\'\\\s<>]+')


def list_links(query: str, tab: str = "weixin_article", timeout: int = 25) -> list[str]:
    params = {"query": query, "quick": "1"}
    if tab:
        params["tab"] = tab
    url = main.HOME + "/isearch?" + urllib.parse.urlencode(params, encoding="utf-8")
    h = {"User-Agent": main.UA, "Accept-Language": "zh-CN,zh;q=0.9", "Referer": main.HOME + "/"}
    ck = main.cookie_header()
    if ck:
        h["Cookie"] = ck
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
        page = r.read().decode("utf-8", "replace")
    if "anticaptcha/" in page:
        raise RuntimeError("被门禁拦下：先在有头窗口过验证码，再 python gate_cookie.py --export")
    out: list[str] = []
    for raw in _LINK.findall(page):
        u = _html.unescape(raw.replace("\\u0026", "&").replace("\\/", "/"))
        if "signature=" in u and len(u) > 80 and u not in out:
            out.append(u)
    return out


def crawl(query: str, limit: int = 10, out_path: str | None = None,
          interval: float = 3.0, tab: str = "weixin_article") -> dict:
    links = list_links(query, tab)
    out_path = out_path or os.path.join(HERE, "wx_%s.jsonl" % re.sub(r"\W+", "_", query)[:24])
    got = blocked = failed = 0
    with open(out_path, "w", encoding="utf-8") as f:
        for i, u in enumerate(links[:limit], 1):
            try:
                r = wx_article.fetch(u)
            except Exception as e:
                failed += 1
                print("  [%d/%d] ERR %r" % (i, min(limit, len(links)), e), file=sys.stderr)
                time.sleep(interval)
                continue
            if r.get("poc_blocked"):
                blocked += 1
                print("  [%d/%d] POC 拦下（重跑 gate_cookie.py --wx）" % (i, min(limit, len(links))), file=sys.stderr)
                time.sleep(interval)
                continue
            rec = {"query": query, "url": u, "title": r["title"], "author": r["author"],
                   "date": r["date"], "text_len": r["text_len"], "text": r["text"]}
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            got += 1
            print("  [%d/%d] %-30s %5d 字  %s" % (i, min(limit, len(links)), r["title"][:30], r["text_len"], r["author"]),
                  file=sys.stderr)
            time.sleep(interval)
    return {"query": query, "links": len(links), "fetched": got, "poc_blocked": blocked,
            "failed": failed, "out": out_path}


if __name__ == "__main__":
    q = sys.argv[1] if len(sys.argv) > 1 else "人工智能"
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    p = sys.argv[3] if len(sys.argv) > 3 else None
    print(json.dumps(crawl(q, n, p), ensure_ascii=False))
