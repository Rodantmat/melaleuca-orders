"""lab: for each listed tab, fill the REAL cart with order set 1, then order set 2 (never pays, empties the cart after each),
   and print a PASS/FAIL line per fill. python lab_two_pass.py 6 7 8   (plans in feed/plans_sim1 and feed/plans_sim2)"""
import subprocess, sys, os, re, time, urllib.request, urllib.parse
# ---- PROXY SAFETY (added 2026-12-02 after a 13 GB / $15 burn): every fill costs real money ----
MAX_FILLS = int(os.environ.get("LAB_MAX_FILLS", "6"))      # hard cap of fills in one run (2 per tab, so 3 tabs)
FATAL = re.compile(r"407|TRAFFIC_EXHAUSTED|ERR_PROXY|Tunnel connection failed|could not sign in|sign-in attempt 2 failed|catalog not loading")
def proxy_ok():
    """one tiny request (about 1 KB) before anything else; no fill is started when the proxy refuses"""
    try:
        for ln in open(os.path.join(HERE, "credentials.env"), encoding="utf-8-sig"):
            if ln.startswith("PROXY_URL="):
                u = urllib.parse.urlparse(ln.split("=", 1)[1].strip().strip('"'))
                px = "http://%s:%s@%s:%s" % (urllib.parse.quote(urllib.parse.unquote(u.username or "") + "__cr.us", safe=""), urllib.parse.quote(urllib.parse.unquote(u.password or ""), safe=""), u.hostname, u.port or 823)
                op = urllib.request.build_opener(urllib.request.ProxyHandler({"http": px, "https": px}))
                op.open(urllib.request.Request("https://ipinfo.io/ip", headers={"User-Agent": "Mozilla/5.0"}), timeout=25).read(64)
                return True, "ok"
    except Exception as e:
        return False, str(e)[:150]
    return False, "no PROXY_URL"
HERE = os.path.dirname(os.path.abspath(__file__))
which = sys.argv[1:] or [str(i) for i in range(1, 18)]
BAD = re.compile(r"DIFFER|DIFFERENCE|PROBLEM|NOT ON THIS|AUTO-ADJUSTED|SKU CORRECTED|SUBSTITUTED|CHECK:|Traceback|REFUSED|NOT RESOLVED|could not|failed|FAILED|OVER THE 150")
KEEP = re.compile(r"proxy traffic|RESULT|DIFFERENCE|PROBLEM|NOT ON THIS|AUTO-ADJUSTED|SKU CORRECTED|SUBSTITUTED|CHECK:|Traceback|Error|REFUSED|signed in as|lab: emptied|every line|NOT RESOLVED|could not|failed|FAILED|OVER THE 150")
summary = []
fills = 0
ok_px, why = proxy_ok()
print("PROXY PREFLIGHT:", "OK" if ok_px else "REFUSED - " + why, flush=True)
if not ok_px:
    print("ABORTED: proxy is not usable, no fill was started (no traffic spent)"); sys.exit(3)
abort = False
for n in which:
    if abort: break
    for k in ("1", "2"):
        if abort: break
        if fills >= MAX_FILLS:
            print("ABORTED: fill cap %d reached (budget guard)" % MAX_FILLS, flush=True); abort = True; break
        f = "feed/plans_sim%s/cart_plan_%s.tsv" % (k, n)
        if not os.path.exists(os.path.join(HERE, f)):
            summary.append((n, k, "NO PLAN", [])); continue
        print("=" * 30, "tab", n, "set", k, time.strftime("%H:%M:%S"), flush=True)
        try:
            p = subprocess.run([sys.executable, "-u", "melaleuca_fill.py", n, "--lab", "--nofinal", "--plan=" + f], cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600, text=True, errors="replace")
            out, rc = p.stdout, p.returncode
        except subprocess.TimeoutExpired as e:
            so = e.stdout.decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
            out, rc = so + "\nTIMEOUT after 900 s", 99
        except Exception as e:
            out, rc = "EXC %s" % e, 99
        print(out, flush=True)
        fills += 1
        if FATAL.search(out) and not re.search(r"RESULT", out):
            print("ABORTED: proxy/sign-in problem - stopping at once so no more traffic is spent", flush=True); abort = True
        lines = [ln.strip()[:260] for ln in out.splitlines() if KEEP.search(ln)]
        res = [ln for ln in lines if "RESULT" in ln]
        ok = rc == 0 and bool(res) and all(("MATCH" in r and "DIFFER" not in r) or "not compared" in r for r in res) and not any(BAD.search(ln) for ln in lines if "RESULT" not in ln and "lab: emptied" not in ln and "every line" not in ln)
        summary.append((n, k, "PASS" if ok else "FAIL rc=%s" % rc, lines))
print("\n" + "#" * 30, "SUMMARY")
for n, k, st, lines in summary:
    print("TAB %s SET %s %s" % (n, k, st))
    for ln in lines:
        print("     ", ln)
