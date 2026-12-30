# -*- coding: utf-8 -*-
"""门禁通行证：从已通过验证码的有头浏览器导出 cookie → so_cookies.json，并回验一次 /isearch"""
import json, os, sys, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "so_cookies.json")
PORT = int(os.environ.get("CDP_PORT", "9333"))
NAMES = ("cuid", "SNUID", "seccodeRight", "successCount", "SUV", "ppinf", "pprdig", "ld", "pgv_pvi")


def export_wx():
    """导出 mp.weixin.qq.com 的 cookie（poc_sid 等）→ wx_cookies.json"""
    sys.path.insert(0, os.environ.get("CDP_HELPER_DIR", os.path.expanduser("~")))
    import wsmini
    from cdp_cap import Page
    v = wsmini.http_json("http://127.0.0.1:%d/json/version" % PORT)
    pg = Page(v["webSocketDebuggerUrl"])
    ck = [c for c in pg.call("Storage.getCookies", {})["result"]["cookies"]
          if "weixin.qq.com" in c["domain"]]
    jar = {c["name"]: c["value"] for c in ck}
    out = os.path.join(HERE, "wx_cookies.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(jar, f, ensure_ascii=False, indent=1)
    return jar, out


def export_cookies():
    sys.path.insert(0, os.environ.get("CDP_HELPER_DIR", os.path.expanduser("~")))
    import wsmini
    from cdp_cap import Page
    v = wsmini.http_json("http://127.0.0.1:%d/json/version" % PORT)
    pg = Page(v["webSocketDebuggerUrl"])
    ck = [c for c in pg.call("Storage.getCookies", {})["result"]["cookies"]
          if "qq.com" in c["domain"]]
    data = {c["name"]: c["value"] for c in ck}
    keep = {k: v for k, v in data.items() if k in NAMES or k in ("cuid", "SNUID")}
    keep.update({k: v for k, v in data.items() if k in ("seccodeRight", "successCount")})
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(keep, f, ensure_ascii=False, indent=2)
    return keep, ck


def verify(cookie: str, query: str = "人工智能", tab: str = "weixin_article"):
    import main
    params = {"query": query, "quick": "1"}
    if tab:
        params["tab"] = tab
    url = main.HOME + "/isearch?" + urllib.parse.urlencode(params, encoding="utf-8")
    req = urllib.request.Request(url, headers={
        "User-Agent": main.UA, "Accept-Language": "zh-CN,zh;q=0.9",
        "Referer": main.HOME + "/", "Cookie": cookie})
    with urllib.request.urlopen(req, timeout=25) as r:
        html = r.read().decode("utf-8", "replace"); st = r.status
    gate = "anticaptcha/" in html
    n = 0 if gate else len(main.collect_titles(
        main.extract_business_blocks(html), main.extract_flight_text(html)))
    return {"status": st, "bytes": len(html.encode()), "gate": gate, "titles": n}


def main():
    if not os.path.exists(OUT) and "--export" not in sys.argv:
        print("[hint] 没有 %s，先 --export 从 9333 端口的有头浏览器导出" % OUT, file=sys.stderr)
    if "--wx" in sys.argv:
        jar, out = export_wx()
        print("[export-wx] %d cookies -> %s" % (len(jar), out), file=sys.stderr)
        print("  " + ", ".join(sorted(jar)), file=sys.stderr)
    if "--export" in sys.argv:
        keep, ck = export_cookies()
        print("[export] %d cookies -> %s" % (len(keep), OUT), file=sys.stderr)
        for c in ck:
            if c["name"] in keep:
                exp = c.get("expires", 0)
                when = time.strftime("%Y-%m-%d %H:%M", time.localtime(exp)) if exp and exp > 0 else "session"
                print("  %-13s len=%-3d exp=%s" % (c["name"], len(c["value"]), when), file=sys.stderr)
    if not os.path.exists(OUT):
        return 2
    with open(OUT, encoding="utf-8") as f:
        ck = json.load(f)
    cookie = "; ".join("%s=%s" % (k, v) for k, v in ck.items())
    r = verify(cookie)
    print(json.dumps(r, ensure_ascii=False))
    print("[gate] %s" % ("PASS" if not r["gate"] else "GATED — 需要人工在有头窗口再过一次"), file=sys.stderr)
    return 0 if not r["gate"] else 1


if __name__ == "__main__":
    sys.exit(main())
