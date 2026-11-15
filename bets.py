import json, glob, sys
from collections import defaultdict
sys.path.insert(0, 'tools')
from evalcore import ev, cid
R = "23456789TJQKA"
def hclass(hole, board):
    v = ev([cid(c) for c in hole + board]) if len(board) >= 3 and len(hole + board) >= 5 else 0
    cat = v >> 20
    br = sorted([R.index(c[0]) for c in board], reverse=True); hr = [R.index(c[0]) for c in hole]
    bcnt = defaultdict(int)
    for c in board: bcnt[c[0]] += 1
    bpairs = sum(1 for k, v2 in bcnt.items() if v2 >= 2)
    if cat >= 4: return 3
    if cat == 3: return 3 if bpairs == 0 or (hr[0] == hr[1]) or any(bcnt[R[x]] >= 2 for x in hr) else 1
    if cat == 2:
        if bpairs >= 1:
            if hr[0] == hr[1] and hr[0] > br[0]: return 2
            if br[0] in hr and bcnt[R[br[0]]] == 1: return 2
            return 1 if (hr[0] == hr[1] or any(x in br for x in hr)) else 0
        return 3
    if cat == 1:
        if bpairs >= 1 and not (hr[0] == hr[1]) and not any(x in br for x in hr): return 0
        if hr[0] == hr[1] and hr[0] > br[0]: return 2
        if br[0] in hr: return 2
        return 1
    return 0
NAMES = {0: 'air', 1: 'weak pair', 2: 'top pair/overpair', 3: 'two pair+'}
A = defaultdict(lambda: [0, 0, 0.0, 0.0, 0.0])
files = sys.argv[1:] or sorted(glob.glob('hands/sunday_s1_r0*.json'))
for f in files:
    h = json.load(open(f)); me = h['seat']; N = h['players']
    for hd in h['hands']:
        if str(me) not in hd['hole']: continue
        hole = hd['hole'][str(me)]; pot = 0; street = 'pre'; board = []; live = set(range(len(N))); bets = defaultdict(int); cur = 0
        evs = hd['events']
        for idx, e in enumerate(evs):
            if e[0] == 'post': pot += e[2]
            elif e[0] == 'board': street = e[1]; board = e[2]; bets = defaultdict(int); cur = 0
            elif e[0] == 'act':
                s, a, amt = e[1], e[2], e[3]
                if a == 'fold': live.discard(s)
                if s == me and a == 'raise' and street != 'pre':
                    opps = [i for i in live if i != me]
                    frac = amt / float(max(1, pot)); b = 'S' if frac < 0.4 else ('M' if frac < 0.9 else 'L')
                    kind = 'raise' if cur > 0 else 'bet'
                    folded = True
                    for e2 in evs[idx + 1:]:
                        if e2[0] == 'board': break
                        if e2[0] == 'act' and e2[1] != me and e2[2] in ('call', 'raise'): folded = False; break
                    tgt = N[opps[0]][:9] if len(opps) == 1 else 'multiway'
                    hc = hclass(hole, board)
                    for key in ((NAMES[hc], street, b, kind, 'ALL'), (NAMES[hc], 'any', 'any', 'any', tgt), (NAMES[hc], street, b, kind, tgt)):
                        t = A[key]; t[0] += 1; t[1] += folded; t[2] += amt; t[3] += pot; t[4] += hd['results'][me]
                if a in ('call', 'raise'):
                    pot += amt; bets[s] += amt; cur = max(cur, bets[s])
def show(title, filt, minn=6):
    print(title)
    for k in sorted(A, key=lambda x: (x[0], x[1], x[2], x[3], x[4])):
        if not filt(k) or A[k][0] < minn: continue
        n, fo, amt, pot, res = A[k]; p = fo / n
        print("  %-18s %-5s %-3s %-5s %-9s n %3d  folds %3.0f%%  bet %4.1f bb into %4.1f bb  fold-EV %+5.1f bb  realised hand avg %+6.1f bb" % (k + (n, 100 * p, amt / n / 20, pot / n / 20, (p * pot / n - (1 - p) * amt / n) / 20, res / n / 20)))
show("== OUR BLUFFS (air / weak pair) by target, all streets", lambda k: k[1] == 'any' and k[0] in ('air', 'weak pair'))
show("== OUR BLUFFS by street and size, all targets", lambda k: k[4] == 'ALL' and k[0] in ('air', 'weak pair'))
show("== OUR BLUFFS vs matcha / 85p / Joca by street and size", lambda k: k[4][:5] in ('match', '85p', 'Joca') and k[1] != 'any' and k[0] in ('air', 'weak pair'), 4)
show("== OUR VALUE BETS by target", lambda k: k[1] == 'any' and k[0] in ('top pair/overpair', 'two pair+'))
