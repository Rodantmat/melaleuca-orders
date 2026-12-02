"""diagnose 5: does the cart add stick when the browser is headless vs headed? Never places an order."""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "local"))
import melaleuca_scan as ms
from playwright.sync_api import sync_playwright

def run(p, n, tab, region, headless):
    cfg = {"proxy": os.environ["PROXY_URL"], "sticky_base": 10000, "headless": headless, "session_minutes": 120, "fast": False}
    a = {"tab": tab, "user": os.environ["MELA_USER_%d" % n], "pass": os.environ["MELA_PASS_%d" % n], "region": region}
    print("=== account", n, tab, "headless =", headless); sys.stdout.flush()
    s = ms.Session(p, a, n, cfg, None)
    try:
        s.login()
        cu = s.cart_url()
        print("UA:", s.page.evaluate("navigator.userAgent")[:120], "| webdriver:", s.page.evaluate("navigator.webdriver"))
        r = s.fetch(cu, "POST", {"Sku": "3003", "Quantity": 1, "Configurations": [], "PromotionId": 0, "LineType": None, "LineId": None, "Position": None})
        dd = (r.get("json") or {}).get("Data") or {}
        item = dd.get("Item") or {}
        print("Validation:", json.dumps(item.get("Validation"))[:900])
        print("LineId:", (item.get("Details") or {}).get("LineId"), "points:", (item.get("Details") or {}).get("Points"))
        print("summary after add:", s.summary())
        r = s.fetch(cu); d = (r.get("json") or {}).get("Data") or {}
        print("items:", json.dumps(d.get("Items"))[:400])
        for it in d.get("Items") or []:
            lid = (it.get("Details") or it).get("LineId"); print("remove", lid, s.remove_line(lid).get("status"))
    except Exception as e:
        print("ERROR", type(e).__name__, str(e)[:300])
    finally:
        s.close()

with sync_playwright() as p:
    run(p, 15, "Abel P", "San Diego", True)
    run(p, 15, "Abel P", "San Diego", False)
