# -*- coding: utf-8 -*-
import time, urllib.parse, urllib.request, sys
import main
q = sys.argv[1] if len(sys.argv) > 1 else "人工智能"
tab = sys.argv[2] if len(sys.argv) > 2 else "weixin_article"
for i in range(8):
    url = main.HOME + "/isearch?" + urllib.parse.urlencode({"query": q, "quick": "1", "tab": tab})
    req = urllib.request.Request(url, headers={"User-Agent": main.UA,
        "Accept-Language": "zh-CN,zh;q=0.9", "Referer": main.HOME + "/"})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            body = r.read().decode("utf-8", "replace"); st = r.status
    except Exception as e:
        print(i, "ERR", repr(e)); time.sleep(5); continue
    g = "anticaptcha/" in body
    n = len(body.encode())
    titles = 0 if g else len(main.collect_titles(main.extract_business_blocks(body), main.extract_flight_text(body)))
    print(i, "status", st, "gate", g, "bytes", n, "titles", titles, flush=True)
    time.sleep(5)
