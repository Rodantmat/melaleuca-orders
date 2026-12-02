"""diagnose 2: watch what the real 'Add to cart' button sends, then undo it. Never places an order."""
import os, sys, json, re
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "local"))
import melaleuca_scan as ms
from playwright.sync_api import sync_playwright

def run(p, n, tab, region, cfg):
    a = {"tab": tab, "user": os.environ["MELA_USER_%d" % n], "pass": os.environ["MELA_PASS_%d" % n], "region": region}
    print("=== account", n, tab, region); sys.stdout.flush()
    s = ms.Session(p, a, n, cfg, None)
    try:
        s.login()
        pg = s.page
        print("page after login:", pg.url[:100])
        cu = s.cart_url()
        seen = []
        def onreq(rq):
            if "/api/" in rq.url and rq.method != "GET":
                h = {k: v[:60] for k, v in rq.headers.items() if k.lower() not in ("cookie",)}
                seen.append((rq.method, rq.url[:200], h, (rq.post_data or "")[:500]))
        pg.on("request", onreq)
        pg.goto(ms.BASE + "/productstore/extra-savings/monthly-specials?sc_lang=en-US", wait_until="domcontentloaded", timeout=60000)
        pg.wait_for_timeout(9000)
        btns = pg.get_by_role("button", name=re.compile(r"add", re.I))
        print("add buttons found:", btns.count())
        for i in range(min(btns.count(), 6)):
            try:
                t = btns.nth(i).inner_text(timeout=2000)[:40]
            except Exception:
                t = "?"
            print("  btn", i, repr(t))
        if btns.count():
            btns.first.scroll_into_view_if_needed(timeout=5000)
            btns.first.click(timeout=8000)
            pg.wait_for_timeout(5000)
        for x in seen:
            print("REQ", json.dumps(x)[:1500])
        print("page text bits:", " ".join(pg.inner_text("body", timeout=3000).split())[:300])
        print("summary after real click:", s.summary())
        r = s.fetch(cu); d = (r.get("json") or {}).get("Data") or {}
        items = d.get("Items") or []
        print("cart items:", json.dumps(items)[:600])
        for it in items:
            lid = (it.get("Details") or it).get("LineId")
            print("remove", lid, s.remove_line(lid).get("status"))
        print("end summary:", s.summary())
    except Exception as e:
        print("ERROR", type(e).__name__, str(e)[:300])
    finally:
        s.close()

def main():
    cfg = {"proxy": os.environ["PROXY_URL"], "sticky_base": 10000, "headless": True, "session_minutes": 120, "fast": False}
    with sync_playwright() as p:
        run(p, 15, "Abel P", "San Diego", cfg)

main()
