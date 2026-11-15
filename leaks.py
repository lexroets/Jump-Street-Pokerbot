import json, sys, os
from collections import defaultdict
KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KIT, "tools"))
from evalcore import ev, cid

def hclass(hole, board):
    if not board:
        return -1
    v = ev([cid(c) for c in hole + board])
    cat = v >> 20
    bv = ev([cid(c) for c in board]) >> 20 if len(board) >= 5 else -1
    if cat >= 4:
        return 4
    if cat >= 2:
        return 3
    if cat == 1:
        hr = [ "23456789TJQKA".index(c[0]) for c in hole]
        br = sorted(["23456789TJQKA".index(c[0]) for c in board], reverse=True)
        if hr[0] == hr[1] and hr[0] > br[0]:
            return 2
        if br[0] in hr:
            return 2
        return 1
    return 0

def main(files):
    G = defaultdict(lambda: [0, 0.0])
    for f in files:
        d = json.load(open(f))
        me = d["seat"]
        names = d["players"]
        n = len(names)
        for h in d["hands"]:
            hole = h["hole"].get(str(me))
            if not hole:
                continue
            res = h["results"][me]
            board_all = h["board"]
            street = 0
            bets = [0] * n
            inv = [0] * n
            cur = 0
            pot = 0
            board = []
            raised_by_me_this_street = False
            for e in h["events"]:
                if e[0] == "post":
                    s, a = e[1], e[2]
                    bets[s] += a; inv[s] += a; pot += a; cur = max(cur, bets[s])
                elif e[0] == "board":
                    street += 1
                    board = e[2] if len(e) > 2 and isinstance(e[2], list) else board_all[:2 + street]
                    bets = [0] * n; cur = 0; raised_by_me_this_street = False
                elif e[0] == "act":
                    s, a, amt = e[1], e[2], e[3]
                    tc = cur - bets[s]
                    if s == me and a != "fold":
                        fold_val = -inv[me]
                        val = res - fold_val
                        x = tc / float(max(1, pot))
                        sz = "x0" if tc == 0 else ("S" if x < 0.4 else ("M" if x < 0.9 else ("L" if x < 1.6 else "XL")))
                        hc = hclass(hole, board_all[:[0, 3, 4, 5][street]]) if street else -1
                        kind = a + ("_vsR" if (tc > 0 and raised_by_me_this_street) else "")
                        key = (["pre", "flop", "turn", "river"][street], kind, sz, hc)
                        if tc > 0 or a == "raise":
                            G[key][0] += 1
                            G[key][1] += val
                    if a == "raise":
                        add = amt - bets[s]
                        bets[s] = amt; inv[s] += add; pot += add; cur = amt
                        if s == me:
                            raised_by_me_this_street = True
                    elif a == "call":
                        add = amt
                        bets[s] += add; inv[s] += add; pot += add
                elif e[0] == "refund":
                    pass
    return G

if __name__ == "__main__":
    G = main(sys.argv[1:])
    rows = sorted(G.items(), key=lambda kv: kv[1][1])
    print("%-6s %-10s %-3s %3s %5s %9s %8s" % ("street", "act", "sz", "hc", "n", "chips", "bb/dec"))
    for k, (c, v) in rows:
        if c >= 8:
            print("%-6s %-10s %-3s %3s %5d %+9.0f %+8.2f" % (k[0], k[1], k[2], k[3], c, v, v / 20 / c))
