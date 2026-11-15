import json, sys
from collections import defaultdict
files = sys.argv[1:]
tot = defaultdict(float); per = []
pos = defaultdict(lambda: [0, 0.0]); tb = defaultdict(lambda: [0, 0, 0.0]); opn = defaultdict(lambda: [0, 0])
vp = pf = nh = 0; big = []
for f in files:
    h = json.load(open(f)); me = h["seat"]; names = h["players"]; n = len(names); rt = defaultdict(float)
    for hd in h["hands"]:
        for i, v in enumerate(hd["results"]):
            rt[names[i]] += v; tot[names[i]] += v
        ev = hd["events"]; btn = hd["button"]
        posts = [e for e in ev if e[0] == "post"]
        sb, bbs = posts[0][1], posts[1][1]
        p = "BB" if me == bbs else "SB" if me == sb else "BTN" if me == btn else "CO" if (me + 1) % n == btn else "early"
        pos[p][0] += 1; pos[p][1] += hd["results"][me]
        nh += 1
        raises = 0; opener = None; my3 = False; did_v = did_r = False; folded3 = None
        for e in ev:
            if e[0] == "board": break
            if e[0] != "act": continue
            s, a = e[1], e[2]
            if s == me and a in ("call", "raise"): did_v = True
            if s == me and a == "raise": did_r = True
            if a == "raise":
                raises += 1
                if raises == 1: opener = s
                elif raises == 2 and s == me: my3 = True
            if my3 and s == opener and raises == 2 and a == "fold" and folded3 is None: folded3 = True
            if my3 and s == opener and a in ("call", "raise") and raises >= 2 and s != me and folded3 is None and e is not None and (a == "call" or raises > 2): folded3 = False
        vp += did_v; pf += did_r
        if opener is not None and opener != me:
            opn[names[opener]][0] += 1
        if my3:
            t = tb[names[opener]]; t[0] += 1; t[1] += bool(folded3); t[2] += hd["results"][me]
        if abs(hd["results"][me]) >= 800: big.append((f[-9:-5], hd["n"], p, hd["hole"].get(str(me)), hd["board"], hd["results"][me]))
    per.append((f, dict(rt)))
R = len(files)
print("TABLE after %d round(s)  (bb/100)" % R)
for k in sorted(tot, key=lambda x: -tot[x]):
    print("  %-26s %+8.0f chips  %+7.1f   per round: %s" % (k, tot[k], tot[k] / 20 / (1000 * R) * 100, " ".join("%+5.0f" % (p[1].get(k, 0) / 200) for p in per)))
print("OUR POSITIONS (bb/100 in that seat):")
for p in ("BB", "SB", "BTN", "CO", "early"):
    c, v = pos[p]
    if c: print("  %-6s hands %4d  %+7.1f bb/100   total %+6.0f chips" % (p, c, v / 20 / c * 100, v))
print("OUR STYLE: VPIP %.2f PFR %.2f" % (vp / nh, pf / nh))
print("OUR 3-BETS by opener: n, opener folded, our avg bb")
for k, (c, fo, v) in sorted(tb.items(), key=lambda x: -x[1][0]):
    print("  %-26s %3d  fold %3.0f%%  avg %+5.1f bb" % (k, c, 100.0 * fo / c, v / 20 / c))
print("BIG HANDS (|result| >= 40 bb):")
for b in big: print("  ", b)
