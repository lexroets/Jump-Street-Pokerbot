import random
import time
from math import log as _log

DEBUG = False

PARAMS = {
    "mc_budget": 0.0018,
    "mc_min": 0.0002,
    "mc_hard_max": 0.0030,
    "mc_max_iters": 4000,
    "compute_cap": 1.8,
    "mc_dec_prior": 1.0,
    "prior_vpip": (0.35, 10),
    "prior_pfr": (0.15, 10),
    "prior_fold_pre": (0.55, 8),
    "prior_fold_post": (0.45, 8),
    "prior_aggr": (0.30, 10),
    "prior_bluff": (0.30, 3),
    "prior_weakcall": (0.35, 3),
    "open_tight": {"EP": 0.11, "MP": 0.15, "CO": 0.24, "BTN": 0.38, "SB": 0.30},
    "open_loose": {"EP": 0.38, "MP": 0.42, "CO": 0.48, "BTN": 0.55, "SB": 0.48},
    "loose_vpip": (0.22, 0.55),
    "steal_fold": (0.55, 0.85),
    "open_bb": 2.5,
    "open_sb_bb": 3.0,
    "limper_bb": 1.0,
    "bb_iso": (0.08, 0.30),
    "sb_complete_pct": 0.50,
    "raiser_width": (0.03, 1.0),
    "call_mult": [(3.5, 1.0), (8.0, 0.75), (25.0, 0.5), (1e9, 0.4)],
    "call_pct": (0.03, 0.55),
    "bb_defend_bonus": 0.10,
    "threebet_mult": 0.35,
    "threebet_pct": (0.025, 0.18),
    "threebet_ip_x": 3.0,
    "threebet_oop_x": 4.0,
    "reraise_shrink": 0.45,
    "fourbet_mult": 0.40,
    "call3b_mult": 0.90,
    "call3b_stack_frac": 0.35,
    "pre_mc_call_bb": 12,
    "pre_call_margin": 0.03,
    "pre_jam_eq": 0.62,
    "bet_fracs": (0.5, 0.8, 1.2),
    "raise_fracs": (0.75, 1.1),
    "fold_scale": (0.75, 0.375),
    "raise_fold_scale": 0.85,
    "eqc_shrink": 0.4,
    "raise_eqc_shrink": 0.6,
    "oop_realize": 0.90,
    "ip_realize": 1.0,
    "bet_margin": 0.02,
    "call_margin": {"flop": 0.01, "turn": 0.01, "river": 0.0},
    "big_put_frac": 0.40,
    "commit_min_eqc": 0.52,
    "cond_call_scale": 0.7,
    "station_vpip": 0.50,
    "station_aggr": 0.18,
    "maniac_aggr": 0.40,
    "nit_vpip": 0.15,
    "min_hands_type": 30,
    "commit_frac": 0.75,
    "ucb_on": True,
    "ucb_c": 1.0,
    "ucb_clip_bb": 1000.0,
    "ucb_prior_n": 4.0,
}

RANKS = "23456789TJQKA"
SUITS = "cdhs"
CARD = {r + s: i * 4 + j for i, r in enumerate(RANKS) for j, s in enumerate(SUITS)}

STRAIGHT = [0] * 8192
TOP2 = [0] * 8192
TOP3 = [0] * 8192
TOP5 = [0] * 8192


def _build_tables():
    for m in range(8192):
        mm = (m << 1) | (1 if m & 4096 else 0)
        for top in range(13, 3, -1):
            if (mm >> (top - 4)) & 31 == 31:
                STRAIGHT[m] = top
                break
        bits = [r for r in range(12, -1, -1) if (m >> r) & 1]
        for k, tab in ((2, TOP2), (3, TOP3), (5, TOP5)):
            v = 0
            for i in range(k):
                v = (v << 4) | (bits[i] if i < len(bits) else 0)
            tab[m] = v


_build_tables()


def _score(s0, s1, s2, s3, m1, m2, m3, m4):
    f = 0
    if s0.bit_count() > 4:
        f = s0
    elif s1.bit_count() > 4:
        f = s1
    elif s2.bit_count() > 4:
        f = s2
    elif s3.bit_count() > 4:
        f = s3
    if f:
        st = STRAIGHT[f]
        if st:
            return 0x800000 | st
        return 0x500000 | TOP5[f]
    if m4:
        r = m4.bit_length() - 1
        return 0x700000 | (r << 16) | (((m1 ^ (1 << r)).bit_length() - 1) << 12)
    if m3:
        r = m3.bit_length() - 1
        rest = m2 ^ (1 << r)
        if rest:
            return 0x600000 | (r << 16) | ((rest.bit_length() - 1) << 12)
    st = STRAIGHT[m1]
    if st:
        return 0x400000 | st
    if m3:
        return 0x300000 | (r << 16) | (TOP2[m1 ^ (1 << r)] << 8)
    if m2:
        r = m2.bit_length() - 1
        rest = m2 ^ (1 << r)
        if rest:
            r2 = rest.bit_length() - 1
            k = (m1 ^ (1 << r) ^ (1 << r2)).bit_length() - 1
            return 0x200000 | (r << 16) | (r2 << 12) | (k << 8)
        return 0x100000 | (r << 16) | (TOP3[m1 ^ (1 << r)] << 4)
    return TOP5[m1]


def _masks(cards):
    s = [0, 0, 0, 0]
    m1 = m2 = m3 = m4 = 0
    for c in cards:
        x = 1 << (c >> 2)
        s[c & 3] |= x
        if m1 & x:
            if m2 & x:
                if m3 & x:
                    m4 |= x
                else:
                    m3 |= x
            else:
                m2 |= x
        else:
            m1 |= x
    return s[0], s[1], s[2], s[3], m1, m2, m3, m4


def _ev2(a, b, s0, s1, s2, s3, m1, m2, m3, m4):
    for c in (a, b):
        x = 1 << (c >> 2)
        t = c & 3
        if t == 0:
            s0 |= x
        elif t == 1:
            s1 |= x
        elif t == 2:
            s2 |= x
        else:
            s3 |= x
        if m1 & x:
            if m2 & x:
                if m3 & x:
                    m4 |= x
                else:
                    m3 |= x
            else:
                m2 |= x
        else:
            m1 |= x
    return _score(s0, s1, s2, s3, m1, m2, m3, m4)


def evaluate(cards):
    return _score(*_masks(cards))


PREFLOP_EQ = {
    "AA": (0.8513, 0.7349, 0.6368, 0.5563, 0.4893, 0.4336, 0.3861), "AKs": (0.6716, 0.5084, 0.4147, 0.3538, 0.3103, 0.2768, 0.2493),
    "AKo": (0.6551, 0.4842, 0.3866, 0.3247, 0.2801, 0.2452, 0.2163), "AQs": (0.6604, 0.4922, 0.3977, 0.3356, 0.2924, 0.2605, 0.2337),
    "AQo": (0.6458, 0.4684, 0.3697, 0.3071, 0.2614, 0.2265, 0.1990), "AJs": (0.6542, 0.4826, 0.3860, 0.3242, 0.2810, 0.2481, 0.2216),
    "AJo": (0.6328, 0.4536, 0.3510, 0.2871, 0.2436, 0.2107, 0.1832), "ATs": (0.6466, 0.4710, 0.3711, 0.3087, 0.2653, 0.2346, 0.2107),
    "ATo": (0.6276, 0.4412, 0.3397, 0.2753, 0.2307, 0.1967, 0.1715), "A9s": (0.6273, 0.4438, 0.3443, 0.2824, 0.2398, 0.2093, 0.1859),
    "A9o": (0.6050, 0.4135, 0.3091, 0.2450, 0.2028, 0.1707, 0.1470), "A8s": (0.6206, 0.4354, 0.3347, 0.2738, 0.2313, 0.2018, 0.1794),
    "A8o": (0.5983, 0.4034, 0.2990, 0.2353, 0.1914, 0.1604, 0.1367), "A7s": (0.6099, 0.4266, 0.3269, 0.2657, 0.2243, 0.1954, 0.1743),
    "A7o": (0.5891, 0.3937, 0.2882, 0.2259, 0.1835, 0.1533, 0.1309), "A6s": (0.5998, 0.4108, 0.3130, 0.2537, 0.2153, 0.1882, 0.1675),
    "A6o": (0.5778, 0.3774, 0.2749, 0.2137, 0.1737, 0.1470, 0.1257), "A5s": (0.6019, 0.4159, 0.3183, 0.2604, 0.2221, 0.1946, 0.1736),
    "A5o": (0.5772, 0.3801, 0.2784, 0.2200, 0.1799, 0.1525, 0.1318), "A4s": (0.5913, 0.4069, 0.3121, 0.2570, 0.2196, 0.1929, 0.1726),
    "A4o": (0.5682, 0.3723, 0.2719, 0.2126, 0.1739, 0.1468, 0.1273), "A3s": (0.5852, 0.3987, 0.3043, 0.2496, 0.2141, 0.1880, 0.1687),
    "A3o": (0.5575, 0.3614, 0.2624, 0.2051, 0.1678, 0.1415, 0.1218), "A2s": (0.5746, 0.3877, 0.2962, 0.2418, 0.2072, 0.1822, 0.1635),
    "A2o": (0.5485, 0.3528, 0.2557, 0.1995, 0.1637, 0.1381, 0.1189), "KK": (0.8263, 0.6908, 0.5851, 0.5017, 0.4335, 0.3771, 0.3319),
    "KQs": (0.6320, 0.4680, 0.3787, 0.3215, 0.2811, 0.2497, 0.2245), "KQo": (0.6159, 0.4440, 0.3519, 0.2928, 0.2495, 0.2171, 0.1902),
    "KJs": (0.6255, 0.4568, 0.3660, 0.3101, 0.2693, 0.2379, 0.2129), "KJo": (0.6052, 0.4309, 0.3368, 0.2771, 0.2355, 0.2029, 0.1778),
    "KTs": (0.6190, 0.4496, 0.3583, 0.3008, 0.2601, 0.2291, 0.2051), "KTo": (0.5983, 0.4178, 0.3235, 0.2643, 0.2219, 0.1911, 0.1667),
    "K9s": (0.6000, 0.4250, 0.3321, 0.2739, 0.2346, 0.2058, 0.1826), "K9o": (0.5787, 0.3924, 0.2955, 0.2346, 0.1943, 0.1645, 0.1404),
    "K8s": (0.5829, 0.4018, 0.3083, 0.2520, 0.2147, 0.1868, 0.1651), "K8o": (0.5605, 0.3671, 0.2696, 0.2125, 0.1740, 0.1453, 0.1234),
    "K7s": (0.5789, 0.3962, 0.3012, 0.2445, 0.2079, 0.1823, 0.1614), "K7o": (0.5514, 0.3581, 0.2598, 0.2027, 0.1649, 0.1379, 0.1169),
    "K6s": (0.5646, 0.3821, 0.2896, 0.2352, 0.1993, 0.1736, 0.1539), "K6o": (0.5416, 0.3479, 0.2522, 0.1962, 0.1584, 0.1320, 0.1123),
    "K5s": (0.5579, 0.3734, 0.2827, 0.2302, 0.1953, 0.1704, 0.1517), "K5o": (0.5344, 0.3397, 0.2436, 0.1889, 0.1535, 0.1277, 0.1083),
    "K4s": (0.5484, 0.3651, 0.2761, 0.2230, 0.1895, 0.1657, 0.1478), "K4o": (0.5219, 0.3289, 0.2351, 0.1817, 0.1477, 0.1234, 0.1051),
    "K3s": (0.5397, 0.3554, 0.2679, 0.2189, 0.1867, 0.1634, 0.1460), "K3o": (0.5162, 0.3226, 0.2283, 0.1768, 0.1437, 0.1205, 0.1034),
    "K2s": (0.5306, 0.3477, 0.2615, 0.2128, 0.1810, 0.1592, 0.1428), "K2o": (0.5019, 0.3082, 0.2202, 0.1700, 0.1380, 0.1160, 0.0996),
    "QQ": (0.7980, 0.6487, 0.5352, 0.4476, 0.3790, 0.3261, 0.2843), "QJs": (0.6028, 0.4420, 0.3577, 0.3029, 0.2628, 0.2325, 0.2087),
    "QJo": (0.5821, 0.4151, 0.3285, 0.2716, 0.2294, 0.1977, 0.1726), "QTs": (0.5957, 0.4330, 0.3473, 0.2915, 0.2515, 0.2222, 0.1994),
    "QTo": (0.5750, 0.4036, 0.3146, 0.2585, 0.2181, 0.1882, 0.1649), "Q9s": (0.5755, 0.4063, 0.3199, 0.2659, 0.2273, 0.1990, 0.1776),
    "Q9o": (0.5549, 0.3749, 0.2836, 0.2287, 0.1886, 0.1602, 0.1384), "Q8s": (0.5581, 0.3842, 0.2957, 0.2418, 0.2068, 0.1811, 0.1612),
    "Q8o": (0.5352, 0.3530, 0.2599, 0.2046, 0.1685, 0.1412, 0.1208), "Q7s": (0.5468, 0.3676, 0.2795, 0.2275, 0.1927, 0.1673, 0.1483),
    "Q7o": (0.5126, 0.3263, 0.2355, 0.1829, 0.1481, 0.1238, 0.1049), "Q6s": (0.5376, 0.3576, 0.2705, 0.2204, 0.1865, 0.1628, 0.1447),
    "Q6o": (0.5096, 0.3225, 0.2317, 0.1796, 0.1444, 0.1198, 0.1015), "Q5s": (0.5265, 0.3479, 0.2625, 0.2131, 0.1804, 0.1573, 0.1398),
    "Q5o": (0.4994, 0.3115, 0.2227, 0.1714, 0.1377, 0.1144, 0.0971), "Q4s": (0.5172, 0.3403, 0.2551, 0.2072, 0.1756, 0.1532, 0.1372),
    "Q4o": (0.4910, 0.3025, 0.2145, 0.1643, 0.1331, 0.1109, 0.0938), "Q3s": (0.5097, 0.3301, 0.2478, 0.2009, 0.1704, 0.1493, 0.1334),
    "Q3o": (0.4808, 0.2942, 0.2074, 0.1596, 0.1291, 0.1072, 0.0908), "Q2s": (0.5001, 0.3222, 0.2422, 0.1972, 0.1682, 0.1479, 0.1326),
    "Q2o": (0.4728, 0.2879, 0.2018, 0.1548, 0.1252, 0.1045, 0.0894), "JJ": (0.7747, 0.6119, 0.4919, 0.4025, 0.3348, 0.2839, 0.2451),
    "JTs": (0.5747, 0.4205, 0.3389, 0.2871, 0.2503, 0.2209, 0.1991), "JTo": (0.5532, 0.3908, 0.3068, 0.2536, 0.2162, 0.1868, 0.1642),
    "J9s": (0.5572, 0.3945, 0.3131, 0.2618, 0.2254, 0.1985, 0.1774), "J9o": (0.5312, 0.3626, 0.2772, 0.2234, 0.1871, 0.1590, 0.1381),
    "J8s": (0.5373, 0.3730, 0.2902, 0.2382, 0.2036, 0.1778, 0.1581), "J8o": (0.5119, 0.3391, 0.2533, 0.2024, 0.1672, 0.1412, 0.1221),
    "J7s": (0.5196, 0.3514, 0.2684, 0.2192, 0.1863, 0.1616, 0.1434), "J7o": (0.4960, 0.3190, 0.2326, 0.1818, 0.1481, 0.1240, 0.1053),
    "J6s": (0.5078, 0.3343, 0.2534, 0.2065, 0.1739, 0.1509, 0.1341), "J6o": (0.4805, 0.2999, 0.2148, 0.1647, 0.1317, 0.1085, 0.0913),
    "J5s": (0.4971, 0.3249, 0.2451, 0.1979, 0.1670, 0.1463, 0.1295), "J5o": (0.4692, 0.2897, 0.2057, 0.1584, 0.1271, 0.1058, 0.0896),
    "J4s": (0.4880, 0.3187, 0.2402, 0.1943, 0.1643, 0.1428, 0.1265), "J4o": (0.4639, 0.2843, 0.1998, 0.1528, 0.1227, 0.1016, 0.0869),
    "J3s": (0.4833, 0.3133, 0.2347, 0.1904, 0.1616, 0.1409, 0.1249), "J3o": (0.4526, 0.2720, 0.1916, 0.1454, 0.1166, 0.0975, 0.0831),
    "J2s": (0.4722, 0.3036, 0.2267, 0.1833, 0.1569, 0.1381, 0.1236), "J2o": (0.4435, 0.2665, 0.1885, 0.1449, 0.1162, 0.0970, 0.0825),
    "TT": (0.7504, 0.5745, 0.4509, 0.3630, 0.2999, 0.2534, 0.2181), "T9s": (0.5420, 0.3882, 0.3102, 0.2601, 0.2244, 0.1983, 0.1784),
    "T9o": (0.5166, 0.3596, 0.2792, 0.2275, 0.1907, 0.1638, 0.1433), "T8s": (0.5230, 0.3665, 0.2890, 0.2398, 0.2058, 0.1811, 0.1625),
    "T8o": (0.4968, 0.3335, 0.2536, 0.2031, 0.1693, 0.1435, 0.1253), "T7s": (0.5068, 0.3479, 0.2701, 0.2213, 0.1892, 0.1651, 0.1475),
    "T7o": (0.4786, 0.3116, 0.2310, 0.1832, 0.1494, 0.1262, 0.1097), "T6s": (0.4893, 0.3273, 0.2500, 0.2039, 0.1732, 0.1515, 0.1350),
    "T6o": (0.4620, 0.2921, 0.2131, 0.1652, 0.1336, 0.1112, 0.0954), "T5s": (0.4694, 0.3061, 0.2319, 0.1873, 0.1584, 0.1382, 0.1236),
    "T5o": (0.4410, 0.2694, 0.1921, 0.1464, 0.1178, 0.0976, 0.0828), "T4s": (0.4623, 0.3002, 0.2275, 0.1841, 0.1553, 0.1357, 0.1208),
    "T4o": (0.4369, 0.2637, 0.1860, 0.1416, 0.1140, 0.0946, 0.0802), "T3s": (0.4584, 0.2953, 0.2213, 0.1796, 0.1523, 0.1336, 0.1198),
    "T3o": (0.4272, 0.2565, 0.1805, 0.1382, 0.1113, 0.0926, 0.0787), "T2s": (0.4475, 0.2862, 0.2137, 0.1738, 0.1476, 0.1287, 0.1154),
    "T2o": (0.4152, 0.2473, 0.1732, 0.1316, 0.1057, 0.0876, 0.0749), "99": (0.7194, 0.5334, 0.4103, 0.3241, 0.2653, 0.2226, 0.1929),
    "98s": (0.5080, 0.3593, 0.2835, 0.2354, 0.2014, 0.1771, 0.1585), "98o": (0.4810, 0.3268, 0.2494, 0.2000, 0.1663, 0.1412, 0.1230),
    "97s": (0.4897, 0.3391, 0.2650, 0.2198, 0.1871, 0.1641, 0.1470), "97o": (0.4636, 0.3068, 0.2310, 0.1837, 0.1513, 0.1289, 0.1121),
    "96s": (0.4747, 0.3226, 0.2507, 0.2042, 0.1732, 0.1520, 0.1363), "96o": (0.4452, 0.2862, 0.2105, 0.1635, 0.1336, 0.1128, 0.0971),
    "95s": (0.4582, 0.3023, 0.2301, 0.1874, 0.1587, 0.1395, 0.1249), "95o": (0.4264, 0.2660, 0.1930, 0.1493, 0.1197, 0.1000, 0.0850),
    "94s": (0.4363, 0.2810, 0.2100, 0.1702, 0.1434, 0.1246, 0.1116), "94o": (0.4076, 0.2461, 0.1739, 0.1312, 0.1043, 0.0863, 0.0729),
    "93s": (0.4322, 0.2768, 0.2072, 0.1670, 0.1412, 0.1231, 0.1101), "93o": (0.4028, 0.2394, 0.1672, 0.1268, 0.1005, 0.0839, 0.0710),
    "92s": (0.4252, 0.2710, 0.2032, 0.1637, 0.1399, 0.1220, 0.1090), "92o": (0.3912, 0.2286, 0.1598, 0.1207, 0.0973, 0.0802, 0.0688),
    "88": (0.6927, 0.5024, 0.3780, 0.2981, 0.2428, 0.2044, 0.1776), "87s": (0.4783, 0.3368, 0.2650, 0.2200, 0.1898, 0.1681, 0.1518),
    "87o": (0.4490, 0.3037, 0.2309, 0.1837, 0.1520, 0.1294, 0.1133), "86s": (0.4634, 0.3193, 0.2501, 0.2060, 0.1765, 0.1560, 0.1410),
    "86o": (0.4298, 0.2829, 0.2108, 0.1678, 0.1388, 0.1182, 0.1029), "85s": (0.4474, 0.3013, 0.2332, 0.1918, 0.1644, 0.1449, 0.1309),
    "85o": (0.4150, 0.2654, 0.1945, 0.1513, 0.1240, 0.1053, 0.0903), "84s": (0.4277, 0.2823, 0.2146, 0.1747, 0.1484, 0.1303, 0.1175),
    "84o": (0.3947, 0.2448, 0.1758, 0.1354, 0.1090, 0.0910, 0.0783), "83s": (0.4090, 0.2644, 0.1990, 0.1611, 0.1368, 0.1200, 0.1075),
    "83o": (0.3745, 0.2238, 0.1566, 0.1190, 0.0949, 0.0783, 0.0667), "82s": (0.4042, 0.2583, 0.1942, 0.1580, 0.1338, 0.1174, 0.1054),
    "82o": (0.3686, 0.2202, 0.1512, 0.1146, 0.0916, 0.0762, 0.0648), "77": (0.6633, 0.4637, 0.3435, 0.2671, 0.2174, 0.1861, 0.1634),
    "76s": (0.4554, 0.3221, 0.2543, 0.2100, 0.1814, 0.1613, 0.1463), "76o": (0.4245, 0.2850, 0.2150, 0.1714, 0.1423, 0.1220, 0.1074),
    "75s": (0.4393, 0.3007, 0.2333, 0.1920, 0.1649, 0.1463, 0.1323), "75o": (0.4037, 0.2625, 0.1934, 0.1541, 0.1265, 0.1087, 0.0960),
    "74s": (0.4194, 0.2839, 0.2179, 0.1790, 0.1531, 0.1357, 0.1230), "74o": (0.3844, 0.2443, 0.1775, 0.1385, 0.1132, 0.0960, 0.0843),
    "73s": (0.4018, 0.2647, 0.2013, 0.1636, 0.1404, 0.1249, 0.1123), "73o": (0.3646, 0.2235, 0.1586, 0.1216, 0.0984, 0.0829, 0.0720),
    "72s": (0.3814, 0.2458, 0.1842, 0.1499, 0.1274, 0.1119, 0.1009), "72o": (0.3464, 0.2054, 0.1423, 0.1077, 0.0869, 0.0725, 0.0625),
    "66": (0.6319, 0.4304, 0.3147, 0.2442, 0.2006, 0.1728, 0.1535), "65s": (0.4312, 0.3018, 0.2357, 0.1959, 0.1690, 0.1508, 0.1379),
    "65o": (0.3998, 0.2675, 0.2003, 0.1606, 0.1343, 0.1154, 0.1026), "64s": (0.4133, 0.2838, 0.2203, 0.1835, 0.1591, 0.1421, 0.1289),
    "64o": (0.3766, 0.2440, 0.1801, 0.1425, 0.1181, 0.1023, 0.0908), "63s": (0.3955, 0.2663, 0.2030, 0.1671, 0.1443, 0.1287, 0.1170),
    "63o": (0.3609, 0.2279, 0.1655, 0.1292, 0.1067, 0.0906, 0.0797), "62s": (0.3779, 0.2480, 0.1876, 0.1528, 0.1314, 0.1166, 0.1055),
    "62o": (0.3395, 0.2058, 0.1452, 0.1113, 0.0906, 0.0767, 0.0672), "55": (0.6024, 0.3984, 0.2889, 0.2240, 0.1847, 0.1606, 0.1442),
    "54s": (0.4172, 0.2925, 0.2291, 0.1915, 0.1667, 0.1499, 0.1376), "54o": (0.3822, 0.2525, 0.1884, 0.1495, 0.1261, 0.1096, 0.0982),
    "53s": (0.4014, 0.2759, 0.2145, 0.1784, 0.1555, 0.1397, 0.1275), "53o": (0.3622, 0.2341, 0.1719, 0.1364, 0.1144, 0.0990, 0.0886),
    "52s": (0.3779, 0.2551, 0.1958, 0.1614, 0.1406, 0.1256, 0.1146), "52o": (0.3462, 0.2176, 0.1566, 0.1228, 0.1021, 0.0884, 0.0784),
    "44": (0.5696, 0.3660, 0.2599, 0.2034, 0.1703, 0.1505, 0.1367), "43s": (0.3857, 0.2640, 0.2035, 0.1684, 0.1468, 0.1317, 0.1199),
    "43o": (0.3580, 0.2293, 0.1675, 0.1319, 0.1094, 0.0951, 0.0845), "42s": (0.3690, 0.2474, 0.1885, 0.1566, 0.1364, 0.1223, 0.1120),
    "42o": (0.3324, 0.2060, 0.1473, 0.1144, 0.0955, 0.0823, 0.0732), "33": (0.5355, 0.3366, 0.2402, 0.1911, 0.1638, 0.1467, 0.1360),
    "32s": (0.3609, 0.2389, 0.1824, 0.1515, 0.1311, 0.1180, 0.1077), "32o": (0.3212, 0.1940, 0.1374, 0.1060, 0.0875, 0.0753, 0.0666),
    "22": (0.5024, 0.3066, 0.2191, 0.1769, 0.1547, 0.1411, 0.1319),
}


def hand_class(r1, r2, suited):
    hi, lo = (r1, r2) if r1 >= r2 else (r2, r1)
    if hi == lo:
        return RANKS[hi] * 2
    return RANKS[hi] + RANKS[lo] + ("s" if suited else "o")


def _fallback_eq(cls, k):
    hi, lo = RANKS.index(cls[0]), RANKS.index(cls[1])
    base = (hi + lo) / 24.0 * 0.5 + 0.25
    if hi == lo:
        base += 0.15 + hi / 60.0
    elif cls[2] == "s":
        base += 0.03
    return max(0.05, min(0.95, base ** (0.6 + 0.4 * k)))


def _percentiles(idx):
    def combos(c):
        return 6 if len(c) == 2 else (4 if c[2] == "s" else 12)
    classes = [hand_class(a, b, s) for a in range(13) for b in range(a + 1) for s in (True, False)
               if not (a == b and s)]
    classes = sorted(set(classes), key=lambda c: -(PREFLOP_EQ.get(c) or [_fallback_eq(c, i + 1) for i in range(7)])[idx])
    out, cum = {}, 0
    for c in classes:
        cum += combos(c)
        out[c] = cum / 1326.0
    return out


PCT_MULTI = _percentiles(1)
PCT_HU = _percentiles(0)


def _combo_list():
    out = []
    for a in range(52):
        for b in range(a):
            out.append((PCT_MULTI.get(hand_class(a >> 2, b >> 2, (a & 3) == (b & 3)), 1.0), a, b))
    out.sort()
    return [(a, b) for _, a, b in out]


COMBOS = _combo_list()
NCOMBOS = len(COMBOS)

STAT_KEYS = ("hands", "vpip", "pfr", "pre_faced", "pre_fold", "post_faced", "post_fold",
             "post_aggr", "post_acts", "sd_aggr", "sd_aggr_weak", "sd_call", "sd_call_weak")


def _clamp(x, lo, hi):
    return lo if x < lo else (hi if x > hi else x)


def _lerp_frac(x, lo_hi):
    lo, hi = lo_hi
    return _clamp((x - lo) / (hi - lo), 0.0, 1.0)


STYLE_OVERRIDES = {
    "tight": {
        "open_tight": {"EP": 0.08, "MP": 0.11, "CO": 0.18, "BTN": 0.28, "SB": 0.22},
        "open_loose": {"EP": 0.20, "MP": 0.24, "CO": 0.30, "BTN": 0.38, "SB": 0.32},
        "call_pct": (0.03, 0.35),
        "threebet_pct": (0.02, 0.10),
        "call_margin": {"flop": 0.04, "turn": 0.03, "river": 0.02},
        "commit_min_eqc": 0.58,
    },
    "loose": {
        "open_tight": {"EP": 0.18, "MP": 0.22, "CO": 0.32, "BTN": 0.45, "SB": 0.38},
        "open_loose": {"EP": 0.48, "MP": 0.52, "CO": 0.58, "BTN": 0.65, "SB": 0.56},
        "call_pct": (0.05, 0.65),
        "bb_defend_bonus": 0.15,
        "call_margin": {"flop": 0.0, "turn": 0.0, "river": 0.0},
    },
    "value": {
        "bet_fracs": (0.66, 1.0, 1.5),
        "eqc_shrink": 0.3,
        "fold_scale": (0.6, 0.3),
        "bet_margin": 0.01,
    },
    "aggressive": {
        "fold_scale": (0.85, 0.45),
        "prior_fold_post": (0.50, 8),
        "threebet_mult": 0.50,
        "threebet_pct": (0.04, 0.25),
        "raise_fracs": (1.0, 1.5),
        "bet_margin": 0.0,
    },
}


def _make_styles():
    return {name: dict(PARAMS, **over) for name, over in STYLE_OVERRIDES.items()}


class Agent:
    def __init__(self):
        self.rng = random.Random()
        self.seat = None
        self.n = 8
        self.hands_total = 1000
        self.compute_used = 0.0
        self.mc_decisions = 0
        self.hands_seen = 0
        self.st = [dict.fromkeys(STAT_KEYS, 0) for _ in range(10)]
        self.start_stack = 2000
        self.bb = 20
        self.P = PARAMS
        self.styles = {}
        self.style = None
        self.arm_n = {}
        self.arm_sum = {}
        self.rew_n = 0
        self.rew_sum = 0.0
        self.rew_sq = 0.0
        try:
            if PARAMS.get("ucb_on"):
                self.styles = _make_styles()
                self.arm_n = dict.fromkeys(self.styles, 0)
                self.arm_sum = dict.fromkeys(self.styles, 0.0)
                self._choose_style()
        except Exception:
            self.styles, self.style, self.P = {}, None, PARAMS

    def on_table_start(self, info):
        try:
            self.seat = info.get("seat")
            self.hands_total = int(info.get("hands") or 1000)
            n = int(info.get("num_players") or 8)
            self.n = n
            self.st = [dict.fromkeys(STAT_KEYS, 0) for _ in range(max(n, 10))]
            self.start_stack = int(info.get("starting_stack") or 2000)
            self.bb = int(info.get("big_blind") or 20)
        except Exception:
            pass

    def on_hand_end(self, summary):
        try:
            self.hands_seen += 1
            self._update_stats(summary)
        except Exception:
            if DEBUG:
                import traceback
                traceback.print_exc()
        try:
            if self.styles:
                self._credit_style(summary)
                self._choose_style()
        except Exception:
            self.styles, self.style, self.P = {}, None, PARAMS

    def _choose_style(self):
        P = PARAMS
        n0 = P["ucb_prior_n"]
        total = sum(self.arm_n.values()) + n0 * len(self.arm_n)
        if self.rew_n >= 10:
            m = self.rew_sum / self.rew_n
            sd = max(1.0, (max(0.0, self.rew_sq / self.rew_n - m * m)) ** 0.5)
        else:
            sd = 10.0
        best, best_v = None, None
        for name, k in self.arm_n.items():
            nk = k + n0
            v = self.arm_sum[name] / nk + P["ucb_c"] * sd * (2.0 * _log(total) / nk) ** 0.5
            v += self.rng.random() * 1e-6
            if best_v is None or v > best_v:
                best, best_v = name, v
        self.style = best
        self.P = self.styles[best]

    def _credit_style(self, summary):
        if self.style is None or self.seat is None:
            return
        stacks = summary.get("stacks") or []
        if self.seat >= len(stacks):
            return
        clip = PARAMS["ucb_clip_bb"]
        r = _clamp((stacks[self.seat] - self.start_stack) / float(self.bb or 20), -clip, clip)
        self.arm_n[self.style] += 1
        self.arm_sum[self.style] += r
        self.rew_n += 1
        self.rew_sum += r
        self.rew_sq += r * r

    def act(self, state):
        t0 = time.perf_counter()
        try:
            out = self._act(state)
            out = self._legalise(state, out)
        except Exception:
            if DEBUG:
                import traceback
                traceback.print_exc()
            out = self._safe(state)
        self.compute_used += time.perf_counter() - t0
        return out

    def _update_stats(self, summary):
        hist = summary.get("history") or []
        st = self.st
        seen, vp, pr, faced, folded_pre = set(), set(), set(), set(), set()
        aggr_post, call_post = set(), set()
        raised = False
        street, bet_open = None, False
        for h in hist:
            s, a, sname = h["seat"], h["action"], h["street"]
            if s >= len(st):
                continue
            seen.add(s)
            if sname == "preflop":
                if a in ("small_blind", "big_blind"):
                    continue
                if raised:
                    faced.add(s)
                    if a == "fold":
                        folded_pre.add(s)
                if a == "call":
                    vp.add(s)
                elif a == "raise":
                    vp.add(s)
                    pr.add(s)
                    raised = True
            else:
                if sname != street:
                    street, bet_open = sname, False
                S = st[s]
                S["post_acts"] += 1
                if bet_open:
                    S["post_faced"] += 1
                    if a == "fold":
                        S["post_fold"] += 1
                    elif a == "call":
                        call_post.add(s)
                if a == "raise":
                    S["post_aggr"] += 1
                    bet_open = True
                    aggr_post.add(s)
        for s in seen:
            S = st[s]
            S["hands"] += 1
            S["vpip"] += s in vp
            S["pfr"] += s in pr
            S["pre_faced"] += s in faced
            S["pre_fold"] += s in folded_pre
        board = summary.get("board") or []
        shown = summary.get("shown") or {}
        if len(board) == 5 and shown:
            bints = [CARD[c] for c in board]
            bcat = evaluate(bints) >> 20
            for key, cards in shown.items():
                s = int(key)
                if s >= len(st) or s == self.seat:
                    continue
                weak = (evaluate([CARD[c] for c in cards] + bints) >> 20) <= bcat
                if s in aggr_post:
                    st[s]["sd_aggr"] += 1
                    st[s]["sd_aggr_weak"] += weak
                elif s in call_post:
                    st[s]["sd_call"] += 1
                    st[s]["sd_call_weak"] += weak

    def _rate(self, s, num, den, pkey):
        S = self.st[s]
        p, w = self.P[pkey]
        return (S[num] + p * w) / (S[den] + w)

    def vpip(self, s):
        return self._rate(s, "vpip", "hands", "prior_vpip")

    def pfr(self, s):
        return self._rate(s, "pfr", "hands", "prior_pfr")

    def fold_pre(self, s):
        return self._rate(s, "pre_fold", "pre_faced", "prior_fold_pre")

    def fold_post(self, s):
        return self._rate(s, "post_fold", "post_faced", "prior_fold_post")

    def aggr(self, s):
        return self._rate(s, "post_aggr", "post_acts", "prior_aggr")

    def bluff(self, s):
        return self._rate(s, "sd_aggr_weak", "sd_aggr", "prior_bluff")

    def weakcall(self, s):
        return self._rate(s, "sd_call_weak", "sd_call", "prior_weakcall")

    def archetype(self, s):
        P = self.P
        if self.st[s]["hands"] < P["min_hands_type"]:
            return "unknown"
        v, ag = self.vpip(s), self.aggr(s)
        if v >= P["station_vpip"] and ag <= P["station_aggr"]:
            return "station"
        if ag >= P["maniac_aggr"] and v >= 0.35:
            return "maniac"
        if v <= P["nit_vpip"]:
            return "nit"
        return "regular"

    def raiser_width(self, s, nth):
        p, v = self.pfr(s), self.vpip(s)
        lo, hi = self.P["raiser_width"]
        w = _clamp(max(p, 0.5 * (p + v)), lo, hi)
        return max(lo, w * self.P["reraise_shrink"] ** max(0, nth - 1))

    @staticmethod
    def _safe(state):
        try:
            legal = state.get("legal_actions") or []
            if "check" in legal:
                return {"action": "check"}
            to_call = state.get("to_call") or 0
            pot = state.get("pot") or 0
            if "call" in legal and to_call <= 0.25 * pot:
                return {"action": "call"}
            return {"action": "fold"}
        except Exception:
            return {"action": "fold"}

    def _legalise(self, state, out):
        legal = state["legal_actions"]
        a = out.get("action")
        if a == "raise":
            if "raise" not in legal:
                return {"action": "call"} if "call" in legal else {"action": "check"}
            lo, hi = state["min_raise_to"], state["max_raise_to"]
            amt = int(out.get("amount") or lo)
            return {"action": "raise", "amount": max(lo, min(hi, amt))}
        if a == "check" and "check" not in legal:
            return self._safe(state)
        if a == "call" and "call" not in legal:
            return {"action": "check"}
        if a == "fold" and "check" in legal:
            return {"action": "check"}
        if a in ("fold", "check", "call"):
            return {"action": a}
        return self._safe(state)

    def _clamp_to(self, state, total):
        if "raise" not in state["legal_actions"]:
            return None
        lo, hi = state["min_raise_to"], state["max_raise_to"]
        me = state["seat"]
        all_in_to = state["bets"][me] + state["stacks"][me]
        amt = max(lo, min(hi, int(total)))
        if hi == all_in_to and amt >= self.P["commit_frac"] * all_in_to:
            amt = hi
        return amt

    def _raise_to(self, state, total):
        amt = self._clamp_to(state, total)
        if amt is None:
            return self._call_or_check(state)
        return {"action": "raise", "amount": amt}

    def _call_or_check(self, state):
        return {"action": "call"} if state["to_call"] > 0 else {"action": "check"}

    def _fold(self, state):
        return {"action": "check"} if "check" in state["legal_actions"] else {"action": "fold"}

    def _mc_budget(self, state):
        P = self.P
        hn = state.get("hand_number") or 1
        hands_left = max(1, self.hands_total - hn + 1)
        rate = P["mc_dec_prior"]
        if self.hands_seen >= 50:
            rate = max(0.4, self.mc_decisions / float(self.hands_seen))
        remaining = P["compute_cap"] - self.compute_used
        per = remaining / (hands_left * rate + 1.0)
        self.mc_decisions += 1
        return max(P["mc_min"], min(P["mc_budget"], P["mc_hard_max"], per))

    def _act(self, state):
        if state.get("betting") not in ("no_limit", "pot_limit", "fixed_limit"):
            return self._safe(state)
        hole = [CARD[c] for c in state["hole_cards"]]
        board = [CARD[c] for c in state["board"]]
        if state["street"] == "preflop":
            return self._preflop(state, hole)
        return self._postflop(state, hole, board)

    def _read_hand(self, state):
        nth, pre_call, post_aggr, post_call = {}, set(), set(), set()
        raises = 0
        street, bet_open = None, False
        bb_seat = None
        for h in state["history"]:
            s, a, sn = h["seat"], h["action"], h["street"]
            if sn == "preflop":
                if a == "big_blind":
                    bb_seat = s
                elif a == "raise":
                    raises += 1
                    nth[s] = raises
                elif a == "call":
                    pre_call.add(s)
            else:
                if sn != street:
                    street, bet_open = sn, False
                if a == "raise":
                    post_aggr.add(s)
                    bet_open = True
                elif a == "call" and bet_open:
                    post_call.add(s)
        return nth, pre_call, post_aggr, post_call, bb_seat

    def _opp_models(self, state, only_involved=False):
        me = state["seat"]
        nth, pre_call, post_aggr, post_call, _ = self._read_hand(state)
        has_board = bool(state["board"])
        out = []
        for i, f in enumerate(state["folded"]):
            if f or i == me or i >= len(self.st):
                continue
            if i in nth:
                w = self.raiser_width(i, nth[i])
            elif i in pre_call:
                w = _clamp(self.vpip(i), 0.05, 1.0)
            else:
                if only_involved:
                    continue
                w = 1.0
            cond = 0.0
            if has_board:
                if i in post_aggr:
                    cond = 1.0 - self.bluff(i)
                elif i in post_call:
                    cond = (1.0 - self.weakcall(i)) * self.P["cond_call_scale"]
            out.append((i, w, cond, self.fold_post(i)))
        return out

    def _equity(self, hole, board, opps, budget):
        rnd = self.rng.random
        used0 = 0
        for c in hole + board:
            used0 |= 1 << c
        deck = [c for c in range(52) if not (used0 >> c) & 1]
        nd = len(deck)
        need = 5 - len(board)
        if len(board) >= 3:
            cbm = _masks(board)
            bcat = _score(*cbm) >> 20
        else:
            cbm, bcat = None, 0
        specs = []
        for (_, w, cond, _) in opps:
            specs.append((max(24, min(NCOMBOS, int(w * NCOMBOS))), cond if cbm else 0.0))
        h0, h1 = hole
        clock = time.perf_counter
        t_end = clock() + budget
        max_it = self.P["mc_max_iters"]
        combos = COMBOS
        win = 0.0
        n = 0
        while True:
            used = used0
            hands = []
            for nw, cond in specs:
                a = b = -1
                for t in range(10):
                    a, b = combos[int(rnd() * nw)]
                    if (used >> a) & 1 or (used >> b) & 1:
                        a = -1
                        continue
                    if cond and t < 7 and rnd() < cond and (_ev2(a, b, *cbm) >> 20) <= bcat:
                        a = -1
                        continue
                    break
                if a < 0:
                    while True:
                        a = deck[int(rnd() * nd)]
                        b = deck[int(rnd() * nd)]
                        if a != b and not (used >> a) & 1 and not (used >> b) & 1:
                            break
                used |= (1 << a) | (1 << b)
                hands.append((a, b))
            full = list(board)
            while len(full) < 5:
                c = deck[int(rnd() * nd)]
                if not (used >> c) & 1:
                    used |= 1 << c
                    full.append(c)
            bm = _masks(full)
            my = _ev2(h0, h1, *bm)
            best = -1
            cnt = 0
            for a, b in hands:
                s = _ev2(a, b, *bm)
                if s > best:
                    best = s
                    cnt = 1
                    if s > my:
                        break
                elif s == best:
                    cnt += 1
            if my > best:
                win += 1.0
            elif my == best:
                win += 1.0 / (cnt + 1)
            n += 1
            if (n & 7) == 0 and (clock() > t_end or n >= max_it):
                break
        return win / n

    def _position(self, state):
        n = len(state["stacks"])
        d = (state["seat"] - state["button"]) % n
        if n == 2:
            return "SB" if d == 0 else "BB"
        if d == 0:
            return "BTN"
        if d == 1:
            return "SB"
        if d == 2:
            return "BB"
        if d == n - 1:
            return "CO"
        if d == n - 2:
            return "MP"
        return "EP"

    def _preflop(self, state, hole):
        P = self.P
        bb = state["big_blind"] or 20
        me = state["seat"]
        n = len(state["stacks"])
        cls = hand_class(hole[0] >> 2, hole[1] >> 2, (hole[0] & 3) == (hole[1] & 3))
        pct = PCT_MULTI.get(cls, 1.0)
        pct_hu = PCT_HU.get(cls, 1.0)
        pos = self._position(state)
        to_call = state["to_call"]
        stack_total = state["bets"][me] + state["stacks"][me]
        nth, pre_call, _, _, bb_seat = self._read_hand(state)
        raises = len(nth) and max(nth.values())
        limpers, callers_after, last_raiser = [], 0, None
        seen_raise = False
        for h in state["history"]:
            if h["street"] != "preflop":
                continue
            if h["action"] == "raise":
                seen_raise = True
                last_raiser = h["seat"]
                callers_after = 0
            elif h["action"] == "call":
                if seen_raise:
                    callers_after += 1
                else:
                    limpers.append(h["seat"])
        cur = max(state["bets"])

        if raises == 0:
            if bb_seat is None:
                bb_seat = (state["button"] + 2) % n
            idx = lambda s: (s - bb_seat - 1) % n
            behind = [s for s, f in enumerate(state["folded"])
                      if not f and s != me and idx(s) > idx(me) and s < len(self.st)]
            pool = behind + [s for s in limpers if s < len(self.st)]
            if pool:
                loose = _lerp_frac(sum(self.vpip(s) for s in pool) / len(pool), P["loose_vpip"])
            else:
                loose = 1.0
            steal = (_lerp_frac(sum(self.fold_pre(s) for s in behind) / len(behind), P["steal_fold"])
                     if behind else 1.0)
            mix = max(loose, steal)
            if pos == "BB":
                lo, hi = P["bb_iso"]
                if limpers and pct <= lo + (hi - lo) * loose:
                    return self._raise_to(state, cur + (P["open_bb"] + P["limper_bb"] * len(limpers)) * bb)
                return self._fold(state)
            t, l = P["open_tight"].get(pos, 0.11), P["open_loose"].get(pos, 0.38)
            if pct <= t + (l - t) * mix:
                size = P["open_sb_bb"] if pos == "SB" else P["open_bb"]
                return self._raise_to(state, (size + P["limper_bb"] * len(limpers)) * bb)
            if pos == "SB" and pct <= P["sb_complete_pct"] and to_call <= bb:
                return {"action": "call"}
            return self._fold(state)

        if to_call >= P["pre_mc_call_bb"] * bb:
            opps = self._opp_models(state, only_involved=True)
            if not opps:
                return self._fold(state)
            eq = self._equity(hole, [], opps, self._mc_budget(state))
            pot = state["pot"]
            need = to_call / float(pot + to_call)
            all_in_call = to_call >= state["stacks"][me]
            if not all_in_call:
                need += P["pre_call_margin"]
            hs = eq ** (1.0 / len(opps))
            if hs >= P["pre_jam_eq"] and "raise" in state["legal_actions"] and not all_in_call:
                return self._raise_to(state, stack_total)
            if eq >= need:
                return {"action": "call"}
            return self._fold(state)

        rw = self.raiser_width(last_raiser, raises) if last_raiser is not None else 0.2
        size_bb = cur / bb
        if raises == 1:
            ip = pos in ("BTN", "CO") or (pos == "MP" and size_bb <= 4)
            lo, hi = P["threebet_pct"]
            tb = _clamp(rw * P["threebet_mult"], lo, hi)
            if pct_hu <= tb or pct <= tb * 0.8:
                mult = P["threebet_ip_x"] if ip else P["threebet_oop_x"]
                return self._raise_to(state, cur * mult + callers_after * cur)
            m = P["call_mult"][-1][1]
            for lim, mm in P["call_mult"]:
                if size_bb <= lim:
                    m = mm
                    break
            lo, hi = P["call_pct"]
            cp = _clamp(rw * m, lo, hi)
            if pos == "BB" and size_bb <= P["call_mult"][0][0]:
                cp += P["bb_defend_bonus"]
            strength = pct_hu if size_bb > 8 else pct
            if strength <= cp:
                return {"action": "call"}
            return self._fold(state)

        if pct_hu <= rw * P["fourbet_mult"] or pct_hu <= 0.012:
            return self._raise_to(state, cur * 2.5)
        if pct <= rw * P["call3b_mult"] and to_call <= P["call3b_stack_frac"] * stack_total:
            return {"action": "call"}
        return self._fold(state)

    def _in_position(self, state):
        me, n, btn = state["seat"], len(state["stacks"]), state["button"]
        order = lambda s: (s - btn - 1) % n
        mine = order(me)
        for i, f in enumerate(state["folded"]):
            if not f and i != me and state["stacks"][i] > 0 and order(i) > mine:
                return False
        return True

    def _postflop(self, state, hole, board):
        P = self.P
        me = state["seat"]
        street = state["street"]
        opps = self._opp_models(state)
        if not opps:
            return self._fold(state)
        eq = self._equity(hole, board, opps, self._mc_budget(state))
        to_call = state["to_call"]
        pot = state["pot"]
        my_bet = state["bets"][me]
        stack_total = my_bet + state["stacks"][me]
        cur = max(state["bets"])
        realize = 1.0 if street == "river" else (P["ip_realize"] if self._in_position(state) else P["oop_realize"])
        folds = [o[3] for o in opps]
        avgf = sum(folds) / len(folds)
        F = 1.0
        for f in folds:
            F *= f
        a_fs, b_fs = P["fold_scale"]
        big_put = P["big_put_frac"] * stack_total
        jitter = self.rng.random() * 0.01 * pot

        if to_call == 0:
            best_ev = eq * realize * pot
            best = {"action": "check"}
            eqc = eq * (1.0 - P["eqc_shrink"] * avgf)
            seen = set()
            for frac in P["bet_fracs"]:
                amt = self._clamp_to(state, cur + frac * pot)
                if amt is None or amt in seen:
                    continue
                seen.add(amt)
                B = amt - my_bet
                if amt >= big_put and eqc < P["commit_min_eqc"]:
                    continue
                Fb = min(0.95, F * (a_fs + b_fs * B / max(1.0, pot)))
                ev = Fb * pot + (1.0 - Fb) * (eqc * realize * (pot + 2 * B) - B)
                if ev > best_ev + P["bet_margin"] * pot + jitter * (frac == P["bet_fracs"][1]):
                    best_ev, best = ev, {"action": "raise", "amount": amt}
            return best

        all_in_call = to_call >= state["stacks"][me]
        need = to_call / float(pot + to_call) + P["call_margin"].get(street, 0.02)
        ev_call = eq * realize * (pot + to_call) - to_call
        best_ev, best = 0.0, {"action": "fold"}
        if eq * realize >= need:
            best_ev, best = ev_call, {"action": "call"}
        if not all_in_call and "raise" in state["legal_actions"]:
            Fr = 1.0
            for f in folds:
                Fr *= f * P["raise_fold_scale"]
            eqc = eq * (1.0 - P["raise_eqc_shrink"] * avgf)
            seen = set()
            for frac in tuple(P["raise_fracs"]) + (None,):
                total = stack_total if frac is None else cur + frac * (pot + to_call)
                amt = self._clamp_to(state, total)
                if amt is None or amt in seen:
                    continue
                seen.add(amt)
                extra = amt - my_bet
                if amt >= big_put and eqc < P["commit_min_eqc"]:
                    continue
                ev = Fr * pot + (1.0 - Fr) * (eqc * realize * (pot + extra + (amt - cur)) - extra)
                if ev > best_ev + P["bet_margin"] * pot + jitter:
                    best_ev, best = ev, {"action": "raise", "amount": amt}
        return best
