# -*- coding: utf-8 -*-
"""公众号（weixin_article tab）取数实测：结果列表 + 文章正文可读性"""
import json, re, sys, urllib.parse, urllib.request
import main

HOME = main.HOME

def get(url, referer=HOME + "/"):
    h = {"User-Agent": main.UA, "Accept-Language": "zh-CN,zh;q=0.9", "Referer": referer}
    ck = main.cookie_header()
    if ck: h["Cookie"] = ck
    wc = main.wx_cookie_header()
    if wc: h["Cookie"] = (ck + "; " if ck else "") + wc
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.status, r.read().decode("utf-8", "replace")

q = sys.argv[1] if len(sys.argv) > 1 else "人工智能"
url = HOME + "/isearch?" + urllib.parse.urlencode({"query": q, "quick": "1", "tab": "weixin_article"})
st, html = get(url)
print("LIST status", st, "bytes", len(html.encode()), "gate", "anticaptcha/" in html)
links = re.findall(r'https?://mp\.weixin\.qq\.com/s\?[^"\\\s]+', html)
uniq = []
for l in links:
    l = l.replace("\\u0026", "&").replace("\\/", "/").replace("&amp;", "&")
    if l not in uniq: uniq.append(l)
print("article_links", len(uniq))
for l in uniq[:3]: print("  ", l[:120])
if not uniq:
    titles = main.collect_titles(main.extract_business_blocks(html), main.extract_flight_text(html))
    print("titles", len(titles), titles[:5])
    sys.exit(0)
cand = [l for l in uniq if "signature=" in l and len(l) > 80] or uniq
a = cand[0]
st2, art = get(a, HOME + "/")

print("ARTICLE status", st2, "bytes", len(art.encode()))
m = re.search(r"<h1[^>]*>(.*?)</h1>", art, re.S)
print("title", (m.group(1).strip()[:60] if m else "(none)"))
m2 = re.search(r'id="js_content"(.{0,400})', art, re.S)
print("has_js_content", bool(m2), "| 环境异常" if "环境异常" in art or "去验证" in art else "")
body = re.sub(r"<script.*?</script>|<style.*?</style>", " ", art, flags=re.S)
body = re.sub(r"<[^>]+>", " ", body)
body = re.sub(r"\s+", " ", body).strip()
print("text_len", len(body), "|", body[:180])
