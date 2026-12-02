"""probe_receipt (LAB, read only): shape of the full order receipt of the newest order. Prints only item / money / points lines (no names or addresses).
usage: python melaleuca_probe_receipt.py 7"""
import os, sys, json, re
HERE = os.path.dirname(os.path.abspath(__file__))
FEED = os.path.join(HERE, "feed")
sys.path.insert(0, HERE)
import melaleuca_run as mr
import melaleuca_scan as ms
from playwright.sync_api import sync_playwright

OK_LINE = re.compile(r"\$|point|qty|quantity|item|order|total|subtotal|shipping|tax|discount|loyalty|savings", re.I)
PII = re.compile(r"[\w.+-]+@|\b\d{3}[-. ]\d{3}[-. ]\d{4}\b|street|ave\b|avenue|blvd|road|\bapt\b", re.I)

def main():
    env = mr.read_env(os.path.join(HERE, "credentials.env"))
    tabs = {}
    for ln in open(os.path.join(FEED, "mel_tabs.txt"), encoding="utf-8-sig"):
        p = ln.rstrip("\r\n").split("\t")
        if len(p) >= 3 and p[0].strip().isdigit(): tabs[int(p[0])] = (p[1], p[3].strip().lower() if len(p) > 3 else "")
    an = int(sys.argv[1])
    name, colour = tabs[an]
    region = env.get("REGION_%d" % an, "").strip().lower() or {"orange": "vancouver", "yellow": "toronto"}.get(colour, "socal")
    acct = {"tab": name, "n": an, "user": env["MELA_USER_%d" % an], "pass": env["MELA_PASS_%d" % an], "region": region}
    cfg = {"proxy": env.get("PROXY_URL", ""), "sticky_base": 10000, "headless": True, "channel": "", "session_minutes": 120, "debug_dir": os.path.join(FEED, "debug"), "fast": True, "early_route": True}
    with sync_playwright() as p:
        s = ms.Session(p, acct, an, cfg, None); s.login()
        pg = s.page
        pg.goto(ms.BASE + "/my-account/order-history", wait_until="domcontentloaded", timeout=60000); s.settle(8000)
        hdr = pg.evaluate("""() => [...document.querySelectorAll('ul.m-po__header')].slice(0,2).map(u => u.innerText.replace(/\\s+/g,' ').trim().slice(0,200))""")
        print("HEADERS:", json.dumps([re.sub(r"[\w.+-]+@\S+", "<email>", h) for h in hdr]))
        n0 = len(s.json_log)
        rec = pg.locator("a", has_text=re.compile(r"See Full Order Receipt", re.I)).first
        rec.click(timeout=15000); s.settle(9000)
        print("RECEIPT URL PATH:", re.sub(r"\d", "#", pg.url.split("melaleuca.com")[-1])[:100])
        txt = pg.inner_text("main")
        lines = [re.sub(r"\s+", " ", l).strip() for l in txt.split("\n")]
        keep = [l for l in lines if l and OK_LINE.search(l) and not PII.search(l)]
        print("RECEIPT LINES (%d of %d):" % (len(keep), len(lines)))
        for l in keep[:140]: print("  |", l[:150])
        for u, m, js in s.json_log[n0:]:
            if re.search(r"order|receipt", u, re.I):
                print("API", m, re.sub(r"\d{6,}", "#", u)[:150])
                def walk(o, d=0, k=""):
                    if d > 5: return
                    if isinstance(o, dict):
                        for a, b in list(o.items())[:60]:
                            if isinstance(b, (dict, list)): print("  " * d, a, "->", type(b).__name__, (len(b) if isinstance(b, list) else ""));  walk(b, d + 1, a)
                            elif not re.search(r"name|address|street|phone|email|zip|postal|city|state|line|attention", a, re.I): print("  " * d, a, "=", str(b)[:60])
                    elif isinstance(o, list) and o: walk(o[0], d, k)
                walk(js)
        s.close()
main()
