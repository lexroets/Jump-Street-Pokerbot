import json, glob, os, sys
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import handclass as B
A = defaultdict(lambda: [0, 0.0, 0]); D = []
for f in sorted(glob.glob('hands/sunday_s1_r0*.json')):
    h = json.load(open(f)); me = h['seat']; N = h['players']
    for hd in h['hands']:
        if str(me) not in hd['hole']: continue
        hole = hd['hole'][str(me)]; pot = 0; street = 'pre'; board = []; bets = defaultdict(int); cur = 0; inv = 0; res = hd['results'][me]
        my_bet = False; last_agg = None
        for e in hd['events']:
            if e[0] == 'post':
                pot += e[2]; bets[e[1]] += e[2]; cur = max(cur, bets[e[1]])
                if e[1] == me: inv += e[2]
            elif e[0] == 'board': street = e[1]; board = e[2]; bets = defaultdict(int); cur = 0; my_bet = False; last_agg = None
            elif e[0] == 'act':
                s, a, amt = e[1], e[2], e[3]
                tc = cur - bets[s]
                if s == me and street != 'pre' and tc > 0 and a in ('call', 'raise') and last_agg is not None:
                    hc = B.hclass(hole, board); x = tc / float(max(1, pot))
                    sz = 'small' if x < 0.4 else ('mid' if x < 0.75 else 'big')
                    spot = 'vs RAISE' if my_bet else 'vs bet'
                    grp = {'matcha mille crêpes cake': 'matcha', '85p': '85p', 'Joca': 'Joca'}.get(N[last_agg], N[last_agg][:9])
                    val = res + inv
                    for key in ((grp, B.NAMES[hc], spot, 'any', 'any'), ('ALL', B.NAMES[hc], spot, street, sz), ('TIGHT3' if grp in ('matcha', '85p', 'Joca') else 'OTHERS', B.NAMES[hc], spot, 'turn+river' if street != 'flop' else 'flop', sz)):
                        t = A[key]; t[0] += 1; t[1] += val; t[2] += tc
                if a in ('call', 'raise'):
                    pot += amt; bets[s] += amt
                    if s == me: inv += amt
                    if a == 'raise':
                        cur = max(cur, bets[s])
                        if s == me: my_bet = True
                        else: last_agg = s
def show(title, filt, minn=5):
    print(title)
    for k in sorted(A):
        if not filt(k) or A[k][0] < minn: continue
        n, v, tc = A[k]
        print("  %-9s %-18s %-8s %-10s %-5s n %3d  paid %5.1f bb avg  realised vs folding %+6.1f bb each  (total %+6.0f bb)" % (k + (n, tc / n / 20, v / n / 20, v / 20)))
show("== by aggressor (all streets/sizes)", lambda k: k[3] == 'any' and k[1] in ('weak pair', 'top pair/overpair', 'air'))
show("== tight three (matcha, 85p, Joca) vs the others, by spot", lambda k: k[0] in ('TIGHT3', 'OTHERS') and k[1] in ('weak pair', 'top pair/overpair'), 4)
