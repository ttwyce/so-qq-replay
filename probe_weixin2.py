# -*- coding: utf-8 -*-
"""公众号 tab：重试到放行 → 抽文章链接 → 取正文"""
import re, sys, time, urllib.parse, urllib.request
import main
q = sys.argv[1] if len(sys.argv) > 1 else "人工智能"
url = main.HOME + "/isearch?" + urllib.parse.urlencode({"query": q, "quick": "1", "tab": "weixin_article"})
html = ""
for i in range(20):
    req = urllib.request.Request(url, headers={"User-Agent": main.UA,
        "Accept-Language": "zh-CN,zh;q=0.9", "Referer": main.HOME + "/"})
    with urllib.request.urlopen(req, timeout=25) as r:
        html = r.read().decode("utf-8", "replace")
    if "anticaptcha/" not in html:
        print("PASS at try", i, "bytes", len(html.encode()), flush=True); break
    time.sleep(4)
else:
    sys.exit("never passed")
links = []
for l in re.findall(r'https?://mp\.weixin\.qq\.com/s[^"\\\s<>]+', html):
    l = l.replace("\\u0026", "&").replace("\\/", "/").replace("&amp;", "&")
    if l not in links: links.append(l)
print("links", len(links))
for l in links[:3]: print("  ", l[:130])
titles = main.collect_titles(main.extract_business_blocks(html), main.extract_flight_text(html))
print("titles", len(titles), titles[:4])
if links:
    a = links[0]
    req = urllib.request.Request(a, headers={"User-Agent": main.UA, "Referer": main.HOME + "/"})
    with urllib.request.urlopen(req, timeout=25) as r:
        art = r.read().decode("utf-8", "replace")
    print("ARTICLE bytes", len(art.encode()), "| 环境异常:", ("环境异常" in art or "去验证" in art))
    m = re.search(r"<h1[^>]*>(.*?)</h1>", art, re.S)
    print("h1", re.sub(r"<[^>]+>", "", m.group(1)).strip()[:60] if m else "(none)")
    body = re.sub(r"<script.*?</script>|<style.*?</style>", " ", art, flags=re.S)
    body = re.sub(r"<[^>]+>", " ", body); body = re.sub(r"\s+", " ", body).strip()
    print("text_len", len(body), "|", body[:150])
