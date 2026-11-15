import json, sys
from collections import defaultdict
files = sys.argv[1:]
P = defaultdict(lambda: defaultdict(lambda: [0, 0.0])); ST = defaultdict(lambda: defaultdict(float))
TB = defaultdict(lambda: [0, 0, 0.0]); TBme = None
STEAL = defaultdict(lambda: [0, 0, 0.0])
for f in files:
    h = json.load(open(f)); N = h["players"]; n = len(N); me = h["seat"]
    for hd in h["hands"]:
        ev = hd["events"]; btn = hd["button"]; posts = [e for e in ev if e[0] == "post"]; sb, bb = posts[0][1], posts[1][1]
        for s in range(n):
            p = "BB" if s == bb else "SB" if s == sb else "BTN" if s == btn else "CO" if (s + 1) % n == btn else "early"
            P[N[s]][p][0] += 1; P[N[s]][p][1] += hd["results"][s]
        raises = 0; opener = None; tbet = None; vp = set(); pr = set(); folds_before_open = 0; opp3 = set(); pre = True; cont = False
        for e in ev:
            if e[0] == "board": pre = False; continue
            if e[0] != "act": continue
            s, a = e[1], e[2]
            if pre:
                if raises == 1 and s != opener: opp3.add(s)
                if a == "raise":
                    vp.add(s); pr.add(s); raises += 1
                    if raises == 1: opener = s
                    elif raises == 2: tbet = s
                elif a == "call": vp.add(s)
                if tbet is not None and s == opener and a in ("call", "raise") and raises >= 2 and s != tbet: cont = True
            else:
                if a == "raise": ST[N[s]]["agg"] += 1
                elif a == "call": ST[N[s]]["cal"] += 1
        for s in range(n):
            ST[N[s]]["h"] += 1; ST[N[s]]["vp"] += s in vp; ST[N[s]]["pf"] += s in pr; ST[N[s]]["tbo"] += s in opp3; ST[N[s]]["tb"] += (s == tbet)
        if tbet is not None:
            k = (N[opener][:10], "US" if tbet == me else "others")
            TB[k][0] += 1; TB[k][1] += (not cont); TB[k][2] += hd["results"][tbet]
        if opener is not None and opener in (btn, (btn - 1) % n) :
            k = N[opener]; STEAL[k][0] += 1; STEAL[k][1] += (raises == 1 and not any(e[0] == "board" for e in ev)); STEAL[k][2] += hd["results"][opener]
print("%-12s %7s | %7s %7s %7s %7s %7s | VPIP  PFR 3bet  AF | late-open: n  takes-blinds  bb/open" % ("", "total", "BB", "SB", "BTN", "CO", "early"))
tot = {k: sum(v[1] for v in P[k].values()) for k in P}
for k in sorted(tot, key=lambda x: -tot[x]):
    s = ST[k]; h = s["h"]; st = STEAL[k]
    print("%-12s %+7.1f | %s | %.2f %.2f %.2f %.2f | %4d  %3.0f%%  %+5.2f" % (k[:12], tot[k] / 20 / h * 100,
        " ".join("%+7.0f" % (P[k][p][1] / 20 / max(1, P[k][p][0]) * 100) for p in ("BB", "SB", "BTN", "CO", "early")),
        s["vp"] / h, s["pf"] / h, s["tb"] / max(1, s["tbo"]), s["agg"] / max(1, s["agg"] + s["cal"]), st[0], 100.0 * st[1] / max(1, st[0]), st[2] / 20 / max(1, st[0])))
print("3-BETS by opener (who 3-bet): n, opener gave up, 3-bettor avg bb")
for k in sorted(TB, key=lambda x: (x[0], x[1])):
    c, fo, v = TB[k]; print("  vs %-10s by %-6s %3d  fold %3.0f%%  avg %+5.1f bb" % (k[0], k[1], c, 100.0 * fo / c, v / 20 / c))
