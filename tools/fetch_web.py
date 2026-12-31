# -*- coding: utf-8 -*-
"""网页正文抓取（标准库）：python fetch_web.py [--out DIR] URL [URL...]
→ 每个 URL 存一文件 DIR/<url-slug>.txt，并打印标题+正文前 400 字"""
from __future__ import annotations

import os
import re
import sys
import urllib.parse
import urllib.request
from html.parser import HTMLParser

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


class _P(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip = 0
        self.title = ""
        self._in_title = False
        self.buf: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "svg"):
            self.skip += 1
        elif tag == "title":
            self._in_title = True
        elif tag in ("p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "section", "pre"):
            self.buf.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg") and self.skip:
            self.skip -= 1
        elif tag == "title":
            self._in_title = False

    def handle_data(self, d):
        if self.skip:
            return
        if self._in_title:
            self.title += d.strip()
        else:
            self.buf.append(d)


def fetch(url: str, timeout: int = 30) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9"})
    raw = urllib.request.urlopen(req, timeout=timeout).read()
    page = raw.decode("utf-8", "replace")
    p = _P()
    p.feed(page)
    text = re.sub(r"[ \t\u3000]+", " ", "".join(p.buf))
    text = re.sub(r"\n\s*\n+", "\n", text).strip()
    return {"url": url, "bytes": len(raw), "title": p.title, "text": text, "text_len": len(text)}


def _slug(url: str) -> str:
    p = urllib.parse.urlparse(url)
    host = p.netloc.replace("www.", "")
    for s in reversed([x for x in p.path.split("/") if x]):
        s = re.sub(r"\.(html?|php|md)$", "", s)
        s = re.sub(r"[^\w.\-]+", "-", s).strip("-.")
        if re.search(r"[A-Za-z\u4e00-\u9fa5]{2}", s):
            return "%s_%s" % (host, s[:50])
    return host


if __name__ == "__main__":
    args = sys.argv[1:]
    out_dir = "."
    if args[:1] == ["--out"]:
        out_dir = args[1]
        args = args[2:]
    os.makedirs(out_dir, exist_ok=True)
    for u in args:
        try:
            r = fetch(u)
        except Exception as e:
            print("ERR %s %r" % (u, e))
            continue
        fn = os.path.join(out_dir, _slug(u) + ".txt")
        with open(fn, "w", encoding="utf-8") as f:
            f.write("# %s\n%s\n\n%s" % (r["title"], u, r["text"]))
        print("[%s] %s  %d 字 → %s" % (u.split("/")[2], r["title"][:40], r["text_len"], fn))
        print(r["text"][:400].replace("\n", " ") + "\n")
