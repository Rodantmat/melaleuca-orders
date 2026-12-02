"""lab: for each listed tab, fill the REAL cart with order set 1, then order set 2 (never pays, empties the cart after each),
   and print a PASS/FAIL line per fill. python lab_two_pass.py 6 7 8   (plans in feed/plans_sim1 and feed/plans_sim2)"""
import subprocess, sys, os, re, time
HERE = os.path.dirname(os.path.abspath(__file__))
which = sys.argv[1:] or [str(i) for i in range(1, 18)]
BAD = re.compile(r"DIFFER|DIFFERENCE|PROBLEM|NOT ON THIS|AUTO-ADJUSTED|SKU CORRECTED|SUBSTITUTED|CHECK:|Traceback|REFUSED|NOT RESOLVED|could not|failed|FAILED|OVER THE 150")
KEEP = re.compile(r"RESULT|DIFFERENCE|PROBLEM|NOT ON THIS|AUTO-ADJUSTED|SKU CORRECTED|SUBSTITUTED|CHECK:|Traceback|Error|REFUSED|signed in as|lab: emptied|every line|NOT RESOLVED|could not|failed|FAILED|OVER THE 150")
summary = []
for n in which:
    for k in ("1", "2"):
        f = "feed/plans_sim%s/cart_plan_%s.tsv" % (k, n)
        if not os.path.exists(os.path.join(HERE, f)):
            summary.append((n, k, "NO PLAN", [])); continue
        print("=" * 30, "tab", n, "set", k, time.strftime("%H:%M:%S"), flush=True)
        try:
            p = subprocess.run([sys.executable, "-u", "melaleuca_fill.py", n, "--lab", "--nofinal", "--plan=" + f], cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=900, text=True, errors="replace")
            out, rc = p.stdout, p.returncode
        except subprocess.TimeoutExpired as e:
            so = e.stdout.decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
            out, rc = so + "\nTIMEOUT after 900 s", 99
        except Exception as e:
            out, rc = "EXC %s" % e, 99
        print(out, flush=True)
        lines = [ln.strip()[:260] for ln in out.splitlines() if KEEP.search(ln)]
        res = [ln for ln in lines if "RESULT" in ln]
        ok = rc == 0 and bool(res) and all(("MATCH" in r and "DIFFER" not in r) or "not compared" in r for r in res) and not any(BAD.search(ln) for ln in lines if "RESULT" not in ln and "lab: emptied" not in ln and "every line" not in ln)
        summary.append((n, k, "PASS" if ok else "FAIL rc=%s" % rc, lines))
print("\n" + "#" * 30, "SUMMARY")
for n, k, st, lines in summary:
    print("TAB %s SET %s %s" % (n, k, st))
    for ln in lines:
        print("     ", ln)
