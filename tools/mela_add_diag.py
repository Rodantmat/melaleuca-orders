"""diagnose the Melaleuca cart add (read what the API answers), then undo it. Never places an order."""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "local"))
import melaleuca_scan as ms
from playwright.sync_api import sync_playwright

def short(x, n=700):
    return json.dumps(x)[:n] if not isinstance(x, str) else x[:n]

def run(p, n, tab, region, cfg):
    a = {"tab": tab, "user": os.environ["MELA_USER_%d" % n], "pass": os.environ["MELA_PASS_%d" % n], "region": region}
    print("=== account", n, tab, region); sys.stdout.flush()
    s = ms.Session(p, a, n, cfg, None)
    added = []
    try:
        s.login()
        print("signed in; summary:", s.summary(), "| urls seen:", {k: v[:110] for k, v in s.last.items()})
        cu = s.cart_url(); print("cart url:", cu[:140])
        r = s.fetch(cu); d = (r.get("json") or {}).get("Data") or {}
        print("GET cart:", r.get("status"), "keys:", list(d.keys())[:14], "| summary:", short(d.get("Summary"), 300))
        for sku, q in (("3003", 1), ("9208", 1)):
            r = s.fetch(cu, "POST", {"Sku": sku, "Quantity": q, "Configurations": [], "PromotionId": 0, "LineType": None, "LineId": None, "Position": None})
            print("POST add", sku, "->", r.get("status"), short(r.get("json") if "json" in r else r.get("text"), 900))
            try:
                added.append(r["json"]["Data"]["Item"]["Details"]["LineId"])
            except Exception:
                pass
            print("   summary after:", s.summary())
        r = s.fetch(cu); d = (r.get("json") or {}).get("Data") or {}
        print("GET cart after:", r.get("status"), short(d.get("Summary"), 300), "| items:", short(d.get("Items") or d.get("Lines") or [], 300))
    except Exception as e:
        print("ERROR", type(e).__name__, str(e)[:300])
    finally:
        for line in added:
            try: print("remove", line, s.remove_line(line).get("status"))
            except Exception as e: print("remove failed", e)
        try: print("end summary:", s.summary())
        except Exception as e: print("end summary failed", e)
        s.close()

def main():
    cfg = {"proxy": os.environ["PROXY_URL"], "sticky_base": 10000, "headless": True, "session_minutes": 120, "fast": True}
    with sync_playwright() as p:
        for n, tab, region in ((1, "David H", "Vancouver"), (15, "Abel P", "San Diego")):
            run(p, n, tab, region, cfg)

main()
