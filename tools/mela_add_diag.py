"""diagnose 6: which products can really be added? Never places an order."""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "local"))
import melaleuca_scan as ms
from playwright.sync_api import sync_playwright

SKUS = ["3840", "3620", "184", "42999", "1436", "3604", "63982", "74439", "44113", "33984"]

def run(p, n, tab, region):
    cfg = {"proxy": os.environ["PROXY_URL"], "sticky_base": 10000, "headless": True, "session_minutes": 120, "fast": True}
    a = {"tab": tab, "user": os.environ["MELA_USER_%d" % n], "pass": os.environ["MELA_PASS_%d" % n], "region": region}
    print("=== account", n, tab, region); sys.stdout.flush()
    s = ms.Session(p, a, n, cfg, None)
    added = []
    try:
        s.login()
        cu = s.cart_url()
        for sku in SKUS:
            r = s.fetch(cu, "POST", {"Sku": sku, "Quantity": 1, "Configurations": [], "PromotionId": 0, "LineType": None, "LineId": None, "Position": None})
            item = ((r.get("json") or {}).get("Data") or {}).get("Item") or {}
            val = [v.get("ValidationCode") for v in (item.get("Validation") or [])]
            det = item.get("Details") or {}
            lid = det.get("LineId")
            if lid not in (None, "0", 0):
                added.append(lid)
            print("sku", sku, "| status", r.get("status"), "| validation", val, "| LineId", lid, "| pts", det.get("Points"), "|", (det.get("Title") or "")[:35], "| cart", s.summary())
        r = s.fetch(cu); d = (r.get("json") or {}).get("Data") or {}
        for it in d.get("Items") or []:
            lid = (it.get("Details") or it).get("LineId")
            if lid not in added: added.append(lid)
    except Exception as e:
        print("ERROR", type(e).__name__, str(e)[:300])
    finally:
        for lid in added:
            try: print("remove", lid, s.remove_line(lid).get("status"))
            except Exception as e: print("remove failed", e)
        try: print("end cart:", s.summary())
        except Exception: pass
        s.close()

with sync_playwright() as p:
    run(p, 15, "Abel P", "San Diego")
    run(p, 1, "David H", "Vancouver")
