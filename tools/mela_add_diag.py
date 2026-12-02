"""diagnose 4: real add-to-cart flow on a product page + full add response. Never places an order."""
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
        cu = s.cart_url()
        r = s.fetch(cu); d = (r.get("json") or {}).get("Data") or {}
        print("CART:", json.dumps({k: v for k, v in d.items() if k != "Summary"})[:1500])
        r = s.fetch(cu, "POST", {"Sku": "3003", "Quantity": 1, "Configurations": [], "PromotionId": 0, "LineType": None, "LineId": None, "Position": None})
        dd = (r.get("json") or {}).get("Data") or {}
        print("ADD keys:", list(dd.keys()), "item keys:", list((dd.get("Item") or {}).keys()))
        det = (dd.get("Item") or {}).get("Details") or {}
        print("ADD details (no text):", json.dumps({k: v for k, v in det.items() if k not in ("Description", "PriceRange", "Title", "Images")})[:1200])
        print("ADD other:", json.dumps({k: v for k, v in dd.items() if k != "Item"})[:800], "| msgs:", (r.get("json") or {}).get("ErrorMessages"))
        seen = []
        pg.on("request", lambda rq: seen.append(("REQ", rq.method, rq.url[:150], (rq.post_data or "")[:300])) if "/api/" in rq.url and rq.method != "GET" else None)
        def onresp(rs):
            if "/api/cart" in rs.url and rs.request.method != "GET":
                try: seen.append(("RESP", rs.status, rs.text()[:300]))
                except Exception: pass
        pg.on("response", onresp)
        pg.goto(ms.BASE + "/productstore/extra-savings/monthly-specials?sc_lang=en-US", wait_until="domcontentloaded", timeout=60000)
        pg.wait_for_timeout(8000)
        card = pg.locator("text=Shop More Options").first
        print("shop-more:", pg.locator("text=Shop More Options").count())
        card.click(timeout=8000)
        pg.wait_for_timeout(6000)
        print("url now:", pg.url[:120])
        ctl = pg.evaluate("""() => Array.from(document.querySelectorAll('button,[role=button],a')).map(e => (e.innerText||'').trim().replace(/\\s+/g,' ')).filter(t => t && t.length < 60 && /cart|add|order|quantity|select/i.test(t) && !/playlist_add/.test(t)).slice(0,30)""")
        print("controls:", ctl)
        b = pg.get_by_role("button", name=re.compile(r"^\s*add to (cart|order)", re.I))
        print("add-to-cart buttons:", b.count())
        if b.count():
            b.first.click(timeout=8000); pg.wait_for_timeout(5000)
        for x in seen: print(json.dumps(x)[:700])
        print("summary:", s.summary())
        r = s.fetch(cu); d = (r.get("json") or {}).get("Data") or {}
        print("items after:", json.dumps(d.get("Items"))[:500])
        for it in d.get("Items") or []:
            lid = (it.get("Details") or it).get("LineId"); print("remove", lid, s.remove_line(lid).get("status"))
    except Exception as e:
        print("ERROR", type(e).__name__, str(e)[:300])
    finally:
        s.close()

def main():
    cfg = {"proxy": os.environ["PROXY_URL"], "sticky_base": 10000, "headless": True, "session_minutes": 120, "fast": False}
    with sync_playwright() as p:
        run(p, 15, "Abel P", "San Diego", cfg)

main()
