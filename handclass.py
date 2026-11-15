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
