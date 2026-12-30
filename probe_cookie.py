# -*- coding: utf-8 -*-
"""带 cookie jar 的会话化重试：先热身首页，再试 isearch"""
import http.cookiejar as cj, re, sys, time, urllib.parse, urllib.request
import main
jar = cj.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
H = {"User-Agent": main.UA, "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
     "Accept-Language": "zh-CN,zh;q=0.9", "Referer": main.HOME + "/",
     "Upgrade-Insecure-Requests": "1"}
def g(u, ref=main.HOME + "/"):
    h = dict(H); h["Referer"] = ref
    with op.open(urllib.request.Request(u, headers=h), timeout=25) as r:
        return r.read().decode("utf-8", "replace")
try:
    hb = g(main.HOME + "/"); print("HOME bytes", len(hb.encode()), "gate", "anticaptcha/" in hb)
except Exception as e: print("HOME err", repr(e))
print("cookies", [(c.name, c.value[:16]) for c in jar])
q = sys.argv[1] if len(sys.argv) > 1 else "人工智能"
url = main.HOME + "/isearch?" + urllib.parse.urlencode({"query": q, "quick": "1", "tab": "weixin_article"})
for i in range(12):
    try: body = g(url)
    except Exception as e: print(i, "ERR", repr(e)); time.sleep(3); continue
    gate = "anticaptcha/" in body
    print(i, "gate", gate, "bytes", len(body.encode()), flush=True)
    if not gate:
        links = re.findall(r'https?://mp\.weixin\.qq\.com/s[^"\\\s<>]+', body)
        print("  links", len(links), links[0][:110] if links else "")
        break
    time.sleep(3)
print("cookies_after", [(c.name, c.value[:16]) for c in jar])
