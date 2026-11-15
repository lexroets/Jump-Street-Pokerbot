import random
import time

_perf = time.perf_counter

PARAMS = {
    "mc_ms": 2.6,
    "mc_ms_pre": 1.8,
    "mc_max_iter": 2500,
    "mc_min_iter": 48,
    "mc_fixed_iter": 0,
    "cheap_iter": 60,
    "cheap_mode_s": 6.0,
    "pace_s": 6.5,
    "ipc_ms": 0.35,
    "pool_n": 90,
    "rank_k": 3,
    "open_pct": [0.0, 0.30, 0.36, 0.25, 0.19, 0.16, 0.14, 0.12, 0.11],
    "open_bb_early": 3.0,
    "open_bb_late": 2.5,
    "iso_pct": 0.13,
    "iso_ip_bonus": 0.04,
    "iso_bb": 3.5,
    "iso_per_limper": 1.0,
    "iso_oop_extra": 1.0,
    "overlimp_pct": 0.30,
    "sb_complete_pct": 0.45,
    "bb_raise_vs_limp_pct": 0.10,
    "premium_pct": 0.025,
    "steal_wide_mult": 1.5,
    "station_open_mult": 1.4,
    "station_open_extra": 0.5,
    "iso_caller_bonus": 0.08,
    "reraise_eq": 0.60,
    "real_vs_noise": 0.15,
    "reraise_eq_noise": 0.55,
    "real_ip": 0.92,
    "real_oop": 0.78,
    "behind_penalty": 0.025,
    "setmine_bonus": 0.14,
    "suited_bonus": 0.04,
    "threebet_ip": 3.0,
    "threebet_oop": 3.8,
    "fourbet_mult": 2.3,
    "threebet_caller_mult": 1.25,
    "shove_frac": 0.35,
    "pre_prune": 0.96,
    "prior_n": 20.0,
    "prior_vpip": 0.32,
    "prior_pfr": 0.16,
    "prior_3bet": 0.06,
    "prior_aggr": 0.30,
    "prior_fold_bet": 0.40,
    "prior_fold_pf": 0.55,
    "range_min": 0.025,
    "range_soft": 0.12,
    "range_soft_mult": 1.8,
    "call_range_mult": 1.0,
    "threebet_range_floor": 0.04,
    "fourbet_range": 0.03,
    "vb_thresh": [0.0, 0.60, 0.62, 0.60],
    "mw_tight": 1.25,
    "vb_min_edge": 0.03,
    "raise_thresh": [0.0, 0.76, 0.80, 0.84],
    "call_margin": [0.0, 1.10, 1.05, 1.0],
    "draw_disc": 0.82,
    "value_frac": [0.0, 0.62, 0.66, 0.72],
    "strong_bonus": 0.15,
    "station_size": 1.30,
    "max_bet_frac": 1.25,
    "raise_pot_frac": 0.70,
    "cbet_bluff": 0.55,
    "semibluff": 0.6,
    "river_bluff": 0.10,
    "bluff_frac": 0.5,
    "station_fold": 0.22,
    "tight_alpha": 1.3,
    "raise_weight": 1.6,
    "tight_call": 0.6,
    "fd_q": 0.6,
    "big_bet_frac": 0.70,
    "big_bet_w": 1.5,
    "small_bet_w": 0.6,
    "noise_open_extra": 2.0,
    "noise_3bet_mult": 1.3,
    "noise_size": 1.55,
    "noise_bluff": 1.0,
    "noise_bluff_frac": 0.3,
    "trap_margin": 0.12,
    "trap_aggr": 0.40,
    "trap_freq": 0.6,
    "outs_strong": 8,
}

STREET_I = {"preflop": 0, "flop": 1, "turn": 2, "river": 3}
RANKS = "23456789TJQKA"
SUITS = "cdhs"
CARD_INT = {r + s: i * 4 + j for i, r in enumerate(RANKS) for j, s in enumerate(SUITS)}

_FE_P5 = [5 ** _r for _r in range(13)]
_FE_CK = [(1 << (3 * (_c & 3))) | (_FE_P5[_c >> 2] << 12) for _c in range(52)]
_FE_RK = [_FE_P5[_c >> 2] for _c in range(52)]
_FE_BIT = [1 << (_c >> 2) for _c in range(52)]
_FE_STRAIGHTS = [(0x1F << (_t - 4), _t) for _t in range(12, 3, -1)] + [(0x100F, 3)]


def _fe_build():
    P5 = _FE_P5
    straights = _FE_STRAIGHTS
    fs = [-1] * 4096
    for k in range(4096):
        for s in range(4):
            if (k >> (3 * s)) & 7 >= 5:
                fs[k] = s
    ft = [0] * 8192
    for m in range(8192):
        if bin(m).count("1") < 5:
            continue
        v = 0
        for sm, hi in straights:
            if m & sm == sm:
                v = (8 << 20) | (hi << 16)
                break
        if not v:
            v = 5
            n = 0
            for r in range(12, -1, -1):
                if m >> r & 1:
                    v = (v << 4) | r
                    n += 1
                    if n == 5:
                        break
        ft[m] = v
    rt = {}
    smask = {}
    for sm, hi in straights:
        smask[sm] = hi
    for a in range(13):
        for b in range(a, 13):
            for c in range(b, 13):
                for d in range(c, 13):
                    for e in range(d, 13):
                        if a == e:
                            continue
                        cnt = {}
                        for r in (a, b, c, d, e):
                            cnt[r] = cnt.get(r, 0) + 1
                        g = sorted(((n, r) for r, n in cnt.items()), reverse=True)
                        n0 = g[0][0]
                        if n0 == 4:
                            v = (7 << 20) | (g[0][1] << 16) | (g[1][1] << 12)
                        elif n0 == 3 and g[1][0] == 2:
                            v = (6 << 20) | (g[0][1] << 16) | (g[1][1] << 12)
                        elif n0 == 3:
                            v = (3 << 20) | (g[0][1] << 16) | (g[1][1] << 12) | (g[2][1] << 8)
                        elif n0 == 2 and g[1][0] == 2:
                            v = (2 << 20) | (g[0][1] << 16) | (g[1][1] << 12) | (g[2][1] << 8)
                        elif n0 == 2:
                            v = (1 << 20) | (g[0][1] << 16) | (g[1][1] << 12) | (g[2][1] << 8) | (g[3][1] << 4)
                        else:
                            m = (1 << a) | (1 << b) | (1 << c) | (1 << d) | (1 << e)
                            if m in smask:
                                v = (4 << 20) | (smask[m] << 16)
                            else:
                                v = (e << 16) | (d << 12) | (c << 8) | (b << 4) | a
                        rt[P5[a] + P5[b] + P5[c] + P5[d] + P5[e]] = v
    prev = list(rt.items())
    for _size in (6, 7):
        nxt = {}
        get = nxt.get
        for k, v in prev:
            for r in range(13):
                p = P5[r]
                if (k // p) % 5 < 4:
                    k2 = k + p
                    if get(k2, -1) < v:
                        nxt[k2] = v
        rt.update(nxt)
        prev = list(nxt.items())
    return fs, ft, rt


_FE_FS, _FE_FT, _FE_RT = _fe_build()


def eval7(cards, CK=_FE_CK, FS=_FE_FS, RT=_FE_RT, FT=_FE_FT, BIT=_FE_BIT):
    k = 0
    for c in cards:
        k += CK[c]
    s = FS[k & 4095]
    if s < 0:
        return RT[k >> 12]
    m = 0
    for c in cards:
        if c & 3 == s:
            m |= BIT[c]
    return FT[m]


def hand_category(score):
    return score >> 20


def make_board_eval(board):
    RT = _FE_RT
    RK = _FE_RK
    BIT = _FE_BIT
    FT = _FE_FT
    b = 0
    sc = [0, 0, 0, 0]
    for c in board:
        b += RK[c]
        sc[c & 3] += 1
    fs = -1
    for s in range(4):
        if sc[s] >= 3:
            fs = s
    if fs < 0:
        def f(c1, c2):
            return RT[b + RK[c1] + RK[c2]]
        return f
    bm = 0
    for c in board:
        if c & 3 == fs:
            bm |= BIT[c]
    if sc[fs] == 5:
        def f(c1, c2):
            m = bm
            if c1 & 3 == fs:
                m |= BIT[c1]
            if c2 & 3 == fs:
                m |= BIT[c2]
            return FT[m]
        return f
    if sc[fs] == 4:
        def f(c1, c2):
            if c1 & 3 == fs:
                if c2 & 3 == fs:
                    return FT[bm | BIT[c1] | BIT[c2]]
                return FT[bm | BIT[c1]]
            if c2 & 3 == fs:
                return FT[bm | BIT[c2]]
            return RT[b + RK[c1] + RK[c2]]
        return f

    def f(c1, c2):
        if c1 & 3 == fs and c2 & 3 == fs:
            return FT[bm | BIT[c1] | BIT[c2]]
        return RT[b + RK[c1] + RK[c2]]
    return f


def make_board_table(board):
    RT = _FE_RT
    P5 = _FE_P5
    BIT = _FE_BIT
    FT = _FE_FT
    get = RT.get
    b = 0
    sc = [0, 0, 0, 0]
    for c in board:
        b += _FE_RK[c]
        sc[c & 3] += 1
    rows = []
    for r1 in range(13):
        b1 = b + P5[r1]
        rv = [get(b1 + P5[r2], 0) for r2 in range(13)]
        rows.append([rv[c2 >> 2] for c2 in range(52)])
    T = []
    for c1 in range(52):
        T += rows[c1 >> 2]
    fs = -1
    for s in range(4):
        if sc[s] >= 3:
            fs = s
    if fs >= 0:
        bm = 0
        for c in board:
            if c & 3 == fs:
                bm |= BIT[c]
        suited = range(fs, 52, 4)
        if sc[fs] == 5:
            T = [FT[bm]] * 2704
        if sc[fs] >= 4:
            for c1 in suited:
                v1 = FT[bm | BIT[c1]]
                base = c1 * 52
                for c2 in range(52):
                    if c2 & 3 == fs:
                        v = FT[bm | BIT[c1] | BIT[c2]]
                    else:
                        v = v1
                    T[base + c2] = v
                    T[c2 * 52 + c1] = v
        else:
            for c1 in suited:
                base = c1 * 52
                m1 = bm | BIT[c1]
                for c2 in suited:
                    T[base + c2] = FT[m1 | BIT[c2]]
    return T

PREFLOP_EQ = {
"AA":(.8519,.7341,.6371,.5573,.4911,.4345,.3864),
"AKs":(.6707,.5073,.4139,.3536,.3101,.2764,.2491),
"AKo":(.6533,.4824,.3859,.3234,.2782,.2439,.2158),
"AQs":(.6615,.4926,.3969,.3346,.2915,.2577,.2316),
"AQo":(.6453,.4695,.3697,.3053,.2597,.2251,.1976),
"AJs":(.6544,.4824,.3854,.3224,.2791,.2464,.2203),
"AJo":(.6361,.4551,.3535,.2891,.2439,.2099,.1831),
"ATs":(.6451,.4708,.3719,.3097,.2663,.2337,.2090),
"ATo":(.6278,.4436,.3400,.2752,.2302,.1971,.1713),
"A9s":(.6296,.4469,.3460,.2838,.2415,.2104,.1867),
"A9o":(.6091,.4165,.3102,.2460,.2027,.1710,.1469),
"A8s":(.6188,.4346,.3344,.2732,.2323,.2022,.1798),
"A8o":(.5982,.4040,.2989,.2349,.1922,.1614,.1379),
"A7s":(.6103,.4246,.3250,.2643,.2244,.1957,.1736),
"A7o":(.5877,.3922,.2870,.2243,.1824,.1529,.1308),
"A6s":(.5976,.4116,.3128,.2543,.2160,.1890,.1683),
"A6o":(.5774,.3797,.2755,.2146,.1748,.1462,.1248),
"A5s":(.5989,.4142,.3175,.2602,.2218,.1943,.1735),
"A5o":(.5779,.3834,.2812,.2205,.1811,.1533,.1319),
"A4s":(.5906,.4060,.3097,.2532,.2167,.1907,.1707),
"A4o":(.5679,.3726,.2718,.2129,.1746,.1477,.1273),
"A3s":(.5830,.3979,.3026,.2481,.2119,.1865,.1670),
"A3o":(.5603,.3641,.2639,.2065,.1696,.1437,.1242),
"A2s":(.5727,.3857,.2926,.2390,.2043,.1797,.1613),
"A2o":(.5488,.3533,.2553,.1994,.1637,.1382,.1194),
"KK":(.8247,.6894,.5830,.4987,.4301,.3750,.3292),
"KQs":(.6347,.4704,.3823,.3248,.2832,.2517,.2254),
"KQo":(.6153,.4445,.3521,.2934,.2510,.2178,.1917),
"KJs":(.6259,.4593,.3684,.3110,.2699,.2387,.2137),
"KJo":(.6059,.4311,.3370,.2771,.2345,.2022,.1765),
"KTs":(.6174,.4474,.3559,.2982,.2578,.2274,.2035),
"KTo":(.5977,.4202,.3246,.2645,.2227,.1913,.1666),
"K9s":(.5984,.4218,.3288,.2714,.2318,.2028,.1799),
"K9o":(.5788,.3931,.2957,.2356,.1949,.1647,.1419),
"K8s":(.5836,.4009,.3080,.2513,.2132,.1858,.1652),
"K8o":(.5619,.3705,.2721,.2136,.1744,.1461,.1249),
"K7s":(.5760,.3930,.2997,.2444,.2072,.1800,.1599),
"K7o":(.5525,.3597,.2618,.2042,.1660,.1385,.1179),
"K6s":(.5668,.3833,.2899,.2361,.2007,.1750,.1555),
"K6o":(.5430,.3508,.2531,.1960,.1589,.1327,.1132),
"K5s":(.5576,.3737,.2827,.2293,.1948,.1699,.1515),
"K5o":(.5332,.3401,.2448,.1891,.1535,.1279,.1090),
"K4s":(.5495,.3654,.2754,.2237,.1901,.1662,.1482),
"K4o":(.5223,.3286,.2349,.1818,.1474,.1231,.1048),
"K3s":(.5412,.3573,.2686,.2180,.1858,.1630,.1458),
"K3o":(.5142,.3208,.2292,.1769,.1435,.1202,.1027),
"K2s":(.5317,.3486,.2615,.2124,.1815,.1596,.1430),
"K2o":(.5040,.3107,.2203,.1699,.1383,.1161,.0993),
"QQ":(.7989,.6492,.5349,.4466,.3785,.3247,.2818),
"QJs":(.6019,.4413,.3563,.3014,.2619,.2319,.2075),
"QJo":(.5808,.4134,.3253,.2690,.2285,.1973,.1729),
"QTs":(.5958,.4316,.3451,.2911,.2526,.2229,.1998),
"QTo":(.5729,.4027,.3135,.2573,.2172,.1872,.1638),
"Q9s":(.5757,.4057,.3183,.2637,.2258,.1976,.1757),
"Q9o":(.5526,.3744,.2835,.2273,.1886,.1597,.1381),
"Q8s":(.5613,.3860,.2973,.2440,.2078,.1815,.1607),
"Q8o":(.5357,.3534,.2615,.2062,.1689,.1421,.1214),
"Q7s":(.5440,.3659,.2780,.2263,.1913,.1665,.1475),
"Q7o":(.5182,.3307,.2399,.1864,.1509,.1252,.1066),
"Q6s":(.5354,.3554,.2690,.2181,.1847,.1606,.1423),
"Q6o":(.5113,.3232,.2322,.1790,.1443,.1194,.1011),
"Q5s":(.5275,.3493,.2634,.2137,.1809,.1578,.1403),
"Q5o":(.5003,.3125,.2226,.1713,.1376,.1142,.0969),
"Q4s":(.5197,.3405,.2560,.2078,.1767,.1541,.1371),
"Q4o":(.4905,.3024,.2145,.1652,.1329,.1107,.0938),
"Q3s":(.5106,.3323,.2491,.2024,.1718,.1502,.1339),
"Q3o":(.4825,.2952,.2081,.1596,.1284,.1066,.0910),
"Q2s":(.5024,.3238,.2426,.1970,.1676,.1470,.1317),
"Q2o":(.4747,.2870,.2016,.1554,.1254,.1051,.0899),
"JJ":(.7747,.6114,.4917,.4029,.3359,.2850,.2462),
"JTs":(.5754,.4195,.3390,.2868,.2489,.2203,.1981),
"JTo":(.5521,.3913,.3076,.2542,.2157,.1863,.1631),
"J9s":(.5559,.3943,.3121,.2602,.2237,.1966,.1758),
"J9o":(.5330,.3635,.2782,.2243,.1869,.1592,.1386),
"J8s":(.5402,.3739,.2909,.2404,.2055,.1797,.1602),
"J8o":(.5145,.3407,.2553,.2030,.1669,.1407,.1210),
"J7s":(.5220,.3528,.2702,.2206,.1873,.1630,.1453),
"J7o":(.4973,.3193,.2335,.1825,.1484,.1236,.1056),
"J6s":(.5054,.3336,.2525,.2045,.1731,.1505,.1337),
"J6o":(.4791,.2984,.2141,.1644,.1322,.1091,.0923),
"J5s":(.5001,.3271,.2462,.1993,.1685,.1473,.1309),
"J5o":(.4735,.2925,.2079,.1599,.1286,.1061,.0897),
"J4s":(.4917,.3196,.2405,.1944,.1643,.1433,.1279),
"J4o":(.4613,.2810,.1991,.1522,.1222,.1012,.0857),
"J3s":(.4825,.3106,.2334,.1891,.1607,.1403,.1254),
"J3o":(.4519,.2730,.1924,.1467,.1176,.0975,.0828),
"J2s":(.4727,.3031,.2276,.1845,.1565,.1372,.1227),
"J2o":(.4440,.2645,.1851,.1415,.1141,.0948,.0806),
"TT":(.7498,.5761,.4523,.3641,.2997,.2525,.2172),
"T9s":(.5392,.3876,.3097,.2600,.2243,.1981,.1775),
"T9o":(.5140,.3556,.2757,.2248,.1890,.1619,.1413),
"T8s":(.5240,.3677,.2889,.2397,.2057,.1806,.1618),
"T8o":(.4955,.3325,.2525,.2028,.1688,.1434,.1247),
"T7s":(.5067,.3464,.2685,.2207,.1882,.1650,.1470),
"T7o":(.4813,.3133,.2330,.1846,.1510,.1275,.1098),
"T6s":(.4903,.3274,.2504,.2046,.1737,.1515,.1348),
"T6o":(.4615,.2910,.2109,.1641,.1326,.1104,.0943),
"T5s":(.4729,.3086,.2329,.1890,.1597,.1388,.1235),
"T5o":(.4423,.2709,.1931,.1487,.1195,.0991,.0841),
"T4s":(.4654,.3021,.2276,.1846,.1565,.1364,.1217),
"T4o":(.4357,.2643,.1876,.1436,.1152,.0952,.0807),
"T3s":(.4584,.2953,.2218,.1800,.1528,.1338,.1194),
"T3o":(.4250,.2555,.1800,.1371,.1094,.0910,.0774),
"T2s":(.4494,.2875,.2160,.1751,.1489,.1304,.1167),
"T2o":(.4148,.2463,.1726,.1320,.1060,.0882,.0755),
"99":(.7215,.5372,.4124,.3270,.2677,.2251,.1949),
"98s":(.5087,.3604,.2852,.2370,.2033,.1788,.1599),
"98o":(.4811,.3265,.2494,.2001,.1662,.1414,.1229),
"97s":(.4895,.3382,.2645,.2180,.1871,.1640,.1472),
"97o":(.4629,.3058,.2300,.1822,.1499,.1271,.1102),
"96s":(.4740,.3216,.2483,.2037,.1738,.1523,.1365),
"96o":(.4445,.2856,.2102,.1648,.1346,.1133,.0976),
"95s":(.4570,.3024,.2309,.1881,.1595,.1395,.1247),
"95o":(.4270,.2647,.1906,.1471,.1185,.0986,.0841),
"94s":(.4383,.2838,.2141,.1730,.1461,.1275,.1135),
"94o":(.4074,.2455,.1729,.1315,.1048,.0867,.0733),
"93s":(.4326,.2781,.2091,.1692,.1431,.1250,.1116),
"93o":(.3986,.2371,.1667,.1264,.1006,.0831,.0706),
"92s":(.4246,.2709,.2035,.1647,.1398,.1222,.1091),
"92o":(.3916,.2312,.1613,.1220,.0971,.0806,.0686),
"88":(.6921,.5004,.3768,.2949,.2405,.2030,.1774),
"87s":(.4792,.3378,.2655,.2200,.1887,.1663,.1497),
"87o":(.4502,.3030,.2297,.1835,.1523,.1298,.1135),
"86s":(.4620,.3194,.2494,.2058,.1766,.1557,.1404),
"86o":(.4323,.2845,.2119,.1680,.1384,.1179,.1028),
"85s":(.4461,.3010,.2320,.1910,.1634,.1443,.1298),
"85o":(.4141,.2634,.1922,.1502,.1230,.1040,.0902),
"84s":(.4286,.2835,.2162,.1761,.1498,.1315,.1181),
"84o":(.3963,.2447,.1755,.1352,.1086,.0906,.0779),
"83s":(.4088,.2631,.1977,.1598,.1359,.1191,.1065),
"83o":(.3747,.2240,.1571,.1190,.0951,.0787,.0670),
"82s":(.4019,.2575,.1932,.1565,.1331,.1167,.1048),
"82o":(.3682,.2181,.1513,.1141,.0909,.0755,.0645),
"77":(.6624,.4653,.3441,.2673,.2179,.1854,.1632),
"76s":(.4539,.3190,.2505,.2077,.1786,.1583,.1433),
"76o":(.4213,.2822,.2134,.1707,.1415,.1216,.1072),
"75s":(.4359,.3009,.2343,.1935,.1666,.1480,.1338),
"75o":(.4053,.2654,.1975,.1562,.1293,.1107,.0976),
"74s":(.4185,.2834,.2180,.1788,.1533,.1356,.1226),
"74o":(.3856,.2450,.1782,.1390,.1137,.0966,.0846),
"73s":(.3999,.2645,.2007,.1644,.1404,.1240,.1117),
"73o":(.3659,.2247,.1595,.1224,.0992,.0832,.0721),
"72s":(.3815,.2453,.1842,.1493,.1274,.1120,.1007),
"72o":(.3463,.2046,.1420,.1070,.0853,.0710,.0609),
"66":(.6341,.4325,.3163,.2456,.2018,.1733,.1542),
"65s":(.4319,.3027,.2368,.1966,.1695,.1509,.1373),
"65o":(.4008,.2674,.2000,.1595,.1333,.1153,.1020),
"64s":(.4128,.2846,.2208,.1827,.1576,.1408,.1280),
"64o":(.3799,.2474,.1823,.1443,.1202,.1037,.0918),
"63s":(.3951,.2665,.2045,.1685,.1455,.1296,.1177),
"63o":(.3607,.2274,.1643,.1279,.1052,.0903,.0793),
"62s":(.3766,.2486,.1888,.1545,.1327,.1179,.1067),
"62o":(.3407,.2081,.1474,.1126,.0915,.0775,.0676),
"55":(.6028,.4002,.2887,.2245,.1858,.1611,.1444),
"54s":(.4145,.2901,.2268,.1891,.1645,.1474,.1351),
"54o":(.3823,.2542,.1896,.1512,.1267,.1102,.0985),
"53s":(.3960,.2713,.2105,.1750,.1526,.1366,.1250),
"53o":(.3624,.2345,.1720,.1363,.1139,.0989,.0880),
"52s":(.3793,.2553,.1964,.1623,.1408,.1261,.1149),
"52o":(.3434,.2149,.1545,.1210,.1005,.0867,.0768),
"44":(.5702,.3660,.2624,.2050,.1721,.1516,.1380),
"43s":(.3866,.2641,.2041,.1697,.1475,.1324,.1212),
"43o":(.3519,.2256,.1643,.1288,.1074,.0929,.0828),
"42s":(.3678,.2462,.1883,.1562,.1360,.1219,.1113),
"42o":(.3322,.2067,.1476,.1154,.0955,.0825,.0734),
"33":(.5368,.3367,.2392,.1900,.1630,.1467,.1354),
"32s":(.3589,.2384,.1817,.1502,.1306,.1171,.1069),
"32o":(.3226,.1973,.1393,.1082,.0894,.0769,.0679),
"22":(.5030,.3055,.2191,.1767,.1547,.1414,.1321),
}


def hand_key(c1, c2, _R="23456789TJQKA"):
    r1 = c1 >> 2
    r2 = c2 >> 2
    if r1 == r2:
        return _R[r1] * 2
    if r1 < r2:
        r1, r2 = r2, r1
    return _R[r1] + _R[r2] + ("s" if (c1 & 3) == (c2 & 3) else "o")


def hk(a, b):
    ra, rb = a >> 2, b >> 2
    if ra < rb:
        ra, rb = rb, ra
    if ra == rb:
        return RANKS[ra] * 2
    return RANKS[ra] + RANKS[rb] + ("s" if (a & 3) == (b & 3) else "o")


def _chen_eq(key):
    hi = RANKS.index(key[0])
    lo = RANKS.index(key[1])
    if hi == lo:
        return 0.5 + hi / 26.0
    s = (hi + lo) / 30.0 + (0.05 if key[-1] == "s" else 0.0) - 0.02 * max(0, hi - lo - 1)
    return 0.25 + s * 0.5


def _build_tables():
    k = PARAMS["rank_k"]
    buckets = {}
    for a in range(52):
        for b in range(a + 1, 52):
            buckets.setdefault(hk(a, b), []).append((a, b))

    def strength(key):
        t = PREFLOP_EQ.get(key)
        if t:
            return t[min(k, len(t)) - 1]
        return _chen_eq(key)

    order = sorted(buckets, key=lambda h: -strength(h))
    pct = {}
    combos = []
    cum = 0
    for h in order:
        n = len(buckets[h])
        pct[h] = (cum + n / 2.0) / 1326.0
        cum += n
        combos.extend(buckets[h])
    return pct, combos


HAND_PCT, COMBOS = _build_tables()


def table_eq(key, k):
    t = PREFLOP_EQ.get(key)
    if t:
        return t[max(1, min(k, len(t))) - 1]
    e = _chen_eq(key)
    return e ** (0.6 + 0.4 * k) if k > 1 else e


OPP_PRIORS = {
    "vpip": (0.35, 20), "pfr": (0.15, 20), "rfi": (0.20, 15), "limp": (0.15, 15),
    "threebet": (0.08, 15), "pfcall": (0.25, 15), "f3bet": (0.50, 10), "fblind": (0.55, 10),
    "cbet": (0.55, 10), "fcbet": (0.45, 15),
    "fbet": (0.40, 20), "fbet_flop": (0.40, 15), "fbet_turn": (0.40, 15), "fbet_river": (0.40, 15),
    "aggr_flop": (0.28, 20), "aggr_turn": (0.25, 20), "aggr_river": (0.22, 20),
    "raise_any": (0.20, 20), "wtsd": (0.30, 15), "wsd": (0.50, 10),
    "allin": (0.04, 20), "shove": (0.02, 20),
    "size_flop": (0.60, 5), "size_turn": (0.65, 5), "size_river": (0.70, 5),
    "af": (1.5, 10),
    "sd_all": (0.35, 5), "sd_raise": (0.18, 5), "sd_call": (0.35, 5),
    "sd_big": (0.20, 4), "sd_small": (0.30, 4),
}

OPP_THRESH = {
    "min_hands": 15,
    "degen_min_hands": 6,
    "fold_vpip_max": 0.0,
    "fold_face_min": 0.9,
    "allin_rate": 0.75,
    "allin_shove": 0.35,
    "raise_rate": 0.85,
    "raise_min_actions": 8,
    "rand_min_faced": 20,
    "rand_lo": 0.18, "rand_hi": 0.50, "rand_vpip": 0.45,
    "maniac_vpip": 0.45, "maniac_pfr": 0.35, "maniac_aggr": 0.45,
    "station_vpip": 0.45, "station_fbet": 0.25, "station_pfr": 0.12,
    "fish_vpip": 0.35, "fish_ratio": 0.35,
    "nit_vpip": 0.17,
    "lag_vpip": 0.32, "lag_pfr": 0.18,
    "tag_ratio": 0.40,
    "big_frac": 0.75,
}

OPP_EXPLOIT = {
    "unknown":      dict(bluff_mult=1.0, value_thin=1.0, size_mult=1.0, calldown_mult=1.0, steal_mult=1.0, fold_to_aggr=1.0),
    "station":      dict(bluff_mult=0.0, value_thin=0.7, size_mult=1.3, calldown_mult=0.95, steal_mult=0.7, fold_to_aggr=1.3),
    "passive_fish": dict(bluff_mult=0.5, value_thin=0.8, size_mult=1.15, calldown_mult=0.9, steal_mult=0.9, fold_to_aggr=1.2),
    "maniac":       dict(bluff_mult=0.3, value_thin=0.8, size_mult=1.1, calldown_mult=1.5, steal_mult=0.7, fold_to_aggr=0.6),
    "random":       dict(bluff_mult=0.4, value_thin=0.75, size_mult=1.1, calldown_mult=1.7, steal_mult=0.8, fold_to_aggr=0.5),
    "always_raise": dict(bluff_mult=0.0, value_thin=0.7, size_mult=1.2, calldown_mult=1.8, steal_mult=0.5, fold_to_aggr=0.4),
    "always_allin": dict(bluff_mult=0.0, value_thin=0.8, size_mult=1.0, calldown_mult=1.8, steal_mult=0.4, fold_to_aggr=0.4),
    "always_fold":  dict(bluff_mult=2.0, value_thin=1.5, size_mult=0.5, calldown_mult=1.0, steal_mult=2.0, fold_to_aggr=2.0),
    "nit":          dict(bluff_mult=1.4, value_thin=1.2, size_mult=0.9, calldown_mult=0.7, steal_mult=1.5, fold_to_aggr=1.4),
    "tag":          dict(bluff_mult=1.0, value_thin=1.05, size_mult=1.0, calldown_mult=0.9, steal_mult=1.1, fold_to_aggr=1.15),
    "lag":          dict(bluff_mult=0.8, value_thin=0.9, size_mult=1.0, calldown_mult=1.2, steal_mult=0.9, fold_to_aggr=0.85),
}
_OPP_DEGEN = ("always_fold", "always_allin", "always_raise", "random")

_OPP_BETA = ("vpip", "pfr", "rfi", "limp", "threebet", "pfcall", "f3bet", "fblind", "cbet", "fcbet",
             "fbet", "fbet_flop", "fbet_turn", "fbet_river", "aggr_flop", "aggr_turn", "aggr_river",
             "raise_any", "wtsd", "wsd", "allin", "shove")
_OPP_MEAN = ("size_flop", "size_turn", "size_river", "sd_all", "sd_raise", "sd_call", "sd_big", "sd_small")
_OPP_STREET_IX = {"preflop": 0, "flop": 1, "turn": 2, "river": 3}


def _opp_new_seat():
    d = {k: [0, 0] for k in _OPP_BETA}
    for k in _OPP_MEAN:
        d[k] = [0.0, 0]
    d["hands"] = 0
    d["calls_post"] = 0
    d["raises_post"] = 0
    d["fc"] = [0, 0, 0]
    return d


def _opp_int(x, default=0):
    try:
        return int(x)
    except Exception:
        return default


class OppModel:
    def __init__(self, num_seats, my_seat, pct_fn=None, priors=None):
        self.num_seats = max(2, _opp_int(num_seats, 8))
        self.my_seat = my_seat
        self.pct_fn = pct_fn
        self.priors = dict(OPP_PRIORS)
        if priors:
            try:
                self.priors.update(priors)
            except Exception:
                pass
        self.start_stack = 2000
        self.max_seat = max(self.num_seats, 10)
        self.seats = {}
        self.version = 0
        self._gcache = {}
        self._acache = {}
        self._ecache = {}
        self.hands_seen = 0

    def _seat(self, s):
        d = self.seats.get(s)
        if d is None:
            d = _opp_new_seat()
            self.seats[s] = d
        return d

    def _valid_seat(self, s):
        return isinstance(s, int) and 0 <= s < self.max_seat

    def observe_hand(self, summary):
        try:
            self._observe(summary)
        except Exception:
            pass
        self.version += 1
        self._gcache = {}
        self._acache = {}
        self._ecache = {}

    def _observe(self, summary):
        if not isinstance(summary, dict):
            return
        hist = summary.get("history")
        if not isinstance(hist, list):
            return
        T = OPP_THRESH
        big_frac = T["big_frac"]
        start = self.start_stack
        contrib = {}
        sbet = {}
        current = 0
        street = "preflop"
        seats_in = set()
        folded = set()
        folded_pf = set()
        sb_seat = bb_seat = None
        pf_raises = 0
        pf_raisers = set()
        last_pf_raiser = None
        callers_since_raise = 0
        pf_acted = set()
        tb_opp = set()
        f3_opp = set()
        fb_opp = set()
        vp = set()
        pr = set()
        allin = set()
        shove = set()
        bet_tr = {}
        street_faced = set()
        cbet_state = 0
        cbet_responded = set()
        postflop_seen = False
        S = self._seat
        for e in hist:
            if not isinstance(e, dict):
                continue
            seat = e.get("seat")
            if not self._valid_seat(seat):
                continue
            st = e.get("street")
            if st not in _OPP_STREET_IX:
                continue
            a = e.get("action")
            amt = _opp_int(e.get("amount"), 0)
            if amt < 0:
                amt = 0
            if st != street:
                street = st
                sbet = {}
                current = 0
                street_faced = set()
                if st != "preflop":
                    postflop_seen = True
            seats_in.add(seat)
            d = S(seat)
            if a == "small_blind" or a == "big_blind":
                contrib[seat] = contrib.get(seat, 0) + amt
                sbet[seat] = sbet.get(seat, 0) + amt
                if sbet[seat] > current:
                    current = sbet[seat]
                if a == "small_blind":
                    sb_seat = seat
                else:
                    bb_seat = seat
                continue
            if a not in ("fold", "check", "call", "raise"):
                continue
            mine = sbet.get(seat, 0)
            to_call = current - mine
            facing = to_call > 0
            pot = 0
            for v in contrib.values():
                pot += v
            is_raise = a == "raise"
            ra = d["raise_any"]
            ra[1] += 1
            if is_raise:
                ra[0] += 1
            if facing:
                fc = d["fc"]
                if a == "fold":
                    fc[0] += 1
                elif is_raise:
                    fc[2] += 1
                else:
                    fc[1] += 1
            if street == "preflop":
                if seat not in pf_acted:
                    pf_acted.add(seat)
                    if pf_raises == 0 and not (seat == bb_seat and not facing):
                        d["rfi"][1] += 1
                        d["limp"][1] += 1
                        if is_raise:
                            d["rfi"][0] += 1
                        elif a == "call":
                            d["limp"][0] += 1
                    if (pf_raises == 1 and callers_since_raise == 0 and seat in (sb_seat, bb_seat)
                            and last_pf_raiser not in (sb_seat, bb_seat) and seat not in fb_opp):
                        fb_opp.add(seat)
                        d["fblind"][1] += 1
                        if a == "fold":
                            d["fblind"][0] += 1
                if pf_raises == 1 and seat not in tb_opp and seat not in pf_raisers:
                    tb_opp.add(seat)
                    d["threebet"][1] += 1
                    d["pfcall"][1] += 1
                    if is_raise:
                        d["threebet"][0] += 1
                    elif a == "call":
                        d["pfcall"][0] += 1
                if pf_raises >= 2 and seat in pf_raisers and seat not in f3_opp:
                    f3_opp.add(seat)
                    d["f3bet"][1] += 1
                    if a == "fold":
                        d["f3bet"][0] += 1
                if a == "call":
                    vp.add(seat)
                    callers_since_raise += 1
                elif is_raise:
                    vp.add(seat)
                    pr.add(seat)
                    pf_raises += 1
                    pf_raisers.add(seat)
                    last_pf_raiser = seat
                    callers_since_raise = 0
            else:
                sk = street
                ag = d["aggr_" + sk]
                ag[1] += 1
                if is_raise:
                    ag[0] += 1
                    d["raises_post"] += 1
                elif a == "call":
                    d["calls_post"] += 1
                if facing and seat not in street_faced:
                    street_faced.add(seat)
                    d["fbet"][1] += 1
                    d["fbet_" + sk][1] += 1
                    if a == "fold":
                        d["fbet"][0] += 1
                        d["fbet_" + sk][0] += 1
                if sk == "flop":
                    if cbet_state == 0:
                        if seat == last_pf_raiser:
                            if not facing:
                                d["cbet"][1] += 1
                                if is_raise:
                                    d["cbet"][0] += 1
                                    cbet_state = 1
                                else:
                                    cbet_state = 2
                            else:
                                cbet_state = 2
                        elif is_raise:
                            cbet_state = 2
                    elif cbet_state == 1:
                        if seat != last_pf_raiser and seat not in cbet_responded:
                            cbet_responded.add(seat)
                            d["fcbet"][1] += 1
                            if a == "fold":
                                d["fcbet"][0] += 1
                            if is_raise:
                                cbet_state = 2
                        else:
                            cbet_state = 2
                if is_raise:
                    inc = amt - current
                    base = pot + to_call
                    if base > 0 and inc > 0:
                        frac = inc / base
                        if frac > 5.0:
                            frac = 5.0
                        sz = d["size_" + sk]
                        sz[0] += frac
                        sz[1] += 1
                        if sk != "flop" and frac > bet_tr.get(seat, -1.0):
                            bet_tr[seat] = frac
            if a == "call":
                contrib[seat] = contrib.get(seat, 0) + amt
                sbet[seat] = mine + amt
            elif is_raise:
                add = amt - mine
                if add < 0:
                    add = 0
                contrib[seat] = contrib.get(seat, 0) + add
                sbet[seat] = mine + add
                if sbet[seat] > current:
                    current = sbet[seat]
            elif a == "fold":
                folded.add(seat)
                if street == "preflop":
                    folded_pf.add(seat)
            if contrib.get(seat, 0) >= start:
                allin.add(seat)
                if is_raise:
                    shove.add(seat)

        if not seats_in:
            return
        self.hands_seen += 1
        board = summary.get("board")
        saw_flop_all = postflop_seen or (isinstance(board, list) and len(board) >= 3)
        for s in seats_in:
            d = S(s)
            d["hands"] += 1
            for key, setx in (("vpip", vp), ("pfr", pr), ("allin", allin), ("shove", shove)):
                c = d[key]
                c[1] += 1
                if s in setx:
                    c[0] += 1
        shown = summary.get("shown")
        if not isinstance(shown, dict):
            shown = {}
        winners = summary.get("winners")
        won = set()
        if isinstance(winners, list):
            for w in winners:
                if isinstance(w, dict) and _opp_int(w.get("amount"), 0) > 0:
                    won.add(_opp_int(w.get("seat"), -1))
        sd_seats = set()
        for k, cards in shown.items():
            s = _opp_int(k, -1)
            if s in seats_in:
                sd_seats.add(s)
                d = S(s)
                d["wsd"][1] += 1
                if s in won:
                    d["wsd"][0] += 1
                if self.pct_fn is not None and isinstance(cards, (list, tuple)) and len(cards) == 2:
                    try:
                        p = float(self.pct_fn(str(cards[0]), str(cards[1])))
                    except Exception:
                        p = None
                    if p is not None and 0.0 <= p <= 1.0:
                        self._add_mean(d["sd_all"], p)
                        if s in pr:
                            self._add_mean(d["sd_raise"], p)
                        elif s in vp:
                            self._add_mean(d["sd_call"], p)
                        if s in bet_tr:
                            self._add_mean(d["sd_big"] if bet_tr[s] >= big_frac else d["sd_small"], p)
        if saw_flop_all:
            for s in seats_in:
                if s not in folded_pf:
                    w = S(s)["wtsd"]
                    w[1] += 1
                    if s in sd_seats:
                        w[0] += 1

    @staticmethod
    def _add_mean(m, v):
        if m[1] >= 200:
            m[0] *= 0.995
            m[1] = m[1] * 0.995
        m[0] += v
        m[1] += 1

    def get(self, seat):
        r = self._gcache.get(seat)
        if r is not None:
            return r
        try:
            r = self._compute(seat)
        except Exception:
            r = {k: v[0] for k, v in self.priors.items()}
            r["n"] = 0
        self._gcache[seat] = r
        return r

    def _compute(self, seat):
        d = self.seats.get(seat)
        P = self.priors
        r = {}
        if d is None:
            for k, v in P.items():
                r[k] = v[0]
            r["n"] = 0
            r["raw"] = None
            return r
        for k in _OPP_BETA:
            h, o = d[k]
            m, ps = P[k]
            r[k] = (h + m * ps) / (o + ps)
        for k in _OPP_MEAN:
            s, c = d[k]
            m, ps = P[k]
            r[k] = (s + m * ps) / (c + ps)
        m, ps = P["af"]
        r["af"] = (d["raises_post"] + m * ps) / (d["calls_post"] + ps)
        r["aggr_post"] = (r["aggr_flop"] + r["aggr_turn"] + r["aggr_river"]) / 3.0
        r["n"] = d["hands"]
        bg, sm = d["sd_big"], d["sd_small"]
        if bg[1] >= 3 and sm[1] >= 3:
            r["size_tell"] = (sm[0] / sm[1]) - (bg[0] / bg[1])
        else:
            r["size_tell"] = 0.05
        r["raw"] = d
        return r

    def archetype(self, seat):
        a = self._acache.get(seat)
        if a is not None:
            return a
        try:
            a = self._classify(seat)
        except Exception:
            a = "unknown"
        self._acache[seat] = a
        return a

    def _classify(self, seat):
        d = self.seats.get(seat)
        if d is None:
            return "unknown"
        T = OPP_THRESH
        n = d["hands"]
        if n >= T["degen_min_hands"]:
            vp_raw = d["vpip"][0] / max(1, d["vpip"][1])
            fc = d["fc"]
            nf = fc[0] + fc[1] + fc[2]
            ra = d["raise_any"]
            if (vp_raw <= T["fold_vpip_max"] and ra[0] == 0 and nf >= 3
                    and fc[0] >= T["fold_face_min"] * nf):
                return "always_fold"
            al = d["allin"][0] / max(1, d["allin"][1])
            sh = d["shove"][0] / max(1, d["shove"][1])
            if al >= T["allin_rate"] and sh >= T["allin_shove"]:
                return "always_allin"
            if ra[1] >= T["raise_min_actions"] and ra[0] >= T["raise_rate"] * ra[1]:
                return "always_raise"
            if nf >= T["rand_min_faced"] and vp_raw >= T["rand_vpip"]:
                lo, hi = T["rand_lo"] * nf, T["rand_hi"] * nf
                if lo <= fc[0] <= hi and lo <= fc[1] <= hi and lo <= fc[2] <= hi:
                    return "random"
        if n < T["min_hands"]:
            return "unknown"
        g = self.get(seat)
        vpip, pfr = g["vpip"], g["pfr"]
        if vpip >= T["maniac_vpip"] and (pfr >= T["maniac_pfr"] or g["aggr_post"] >= T["maniac_aggr"]):
            return "maniac"
        if vpip >= T["station_vpip"] and g["fbet"] <= T["station_fbet"] and pfr <= T["station_pfr"]:
            return "station"
        ratio = pfr / max(1e-9, vpip)
        if vpip >= T["fish_vpip"] and ratio < T["fish_ratio"]:
            return "passive_fish"
        if vpip < T["nit_vpip"]:
            return "nit"
        if vpip >= T["lag_vpip"] and pfr >= T["lag_pfr"]:
            return "lag"
        if ratio >= T["tag_ratio"]:
            return "tag"
        return "passive_fish" if vpip >= 0.28 else "nit"

    def fold_equity(self, seat, street="flop"):
        try:
            g = self.get(seat)
            arch = self.archetype(seat)
            if arch == "always_fold":
                return 0.97
            if arch in ("always_allin", "always_raise"):
                return 0.02
            if street == "flop":
                fe = 0.5 * g["fcbet"] + 0.5 * g["fbet_flop"]
            elif street in ("turn", "river"):
                fe = g["fbet_" + street]
            elif street == "preflop":
                fe = 1.0 - g["threebet"] - g["pfcall"]
            else:
                fe = g["fbet"]
            return min(0.98, max(0.0, fe))
        except Exception:
            return 0.4

    def exploit(self, seat):
        r = self._ecache.get(seat)
        if r is not None:
            return r
        try:
            arch = self.archetype(seat)
            base = OPP_EXPLOIT.get(arch, OPP_EXPLOIT["unknown"])
            g = self.get(seat)
            n = g["n"]
            conf = 1.0 if arch in _OPP_DEGEN else n / (n + 30.0)
            r = {}
            for k, v in base.items():
                r[k] = 1.0 + (v - 1.0) * conf
            fe = self.fold_equity(seat, "flop")
            if arch not in ("station", "always_allin", "always_raise"):
                r["bluff_mult"] *= min(1.6, max(0.3, fe / 0.45))
            r["cbet_fold_prob"] = fe
            r["archetype"] = arch
        except Exception:
            r = dict(OPP_EXPLOIT["unknown"])
            r["cbet_fold_prob"] = 0.45
            r["archetype"] = "unknown"
        self._ecache[seat] = r
        return r

    def range_pct(self, seat, history, street=None):
        try:
            return self._range(seat, history, street)
        except Exception:
            return 1.0

    def _range(self, seat, history, street):
        if not isinstance(history, list):
            return 1.0
        g = self.get(seat)
        arch = self.archetype(seat)
        loose = arch in ("random", "maniac", "always_raise", "always_allin")
        lim = _OPP_STREET_IX.get(street, 3)
        r = 1.0
        current = 0
        mine = 0
        pf_raises = 0
        cur_street = "preflop"
        bb_seat = None
        acted_pf = False
        pot = 0
        sbet = {}
        tell = g["size_tell"]
        big_factor = 1.0 - max(0.0, min(0.4, tell * 1.5))
        big_frac = OPP_THRESH["big_frac"]
        for e in history:
            if not isinstance(e, dict):
                continue
            st = e.get("street")
            si = _OPP_STREET_IX.get(st)
            if si is None or si > lim:
                continue
            if st != cur_street:
                cur_street = st
                sbet = {}
                current = 0
            s = e.get("seat")
            a = e.get("action")
            amt = _opp_int(e.get("amount"), 0)
            m = sbet.get(s, 0)
            to_call = current - m
            if a == "small_blind" or a == "big_blind":
                if a == "big_blind":
                    bb_seat = s
                sbet[s] = m + amt
                pot += amt
                if sbet[s] > current:
                    current = sbet[s]
                continue
            if s == seat:
                if st == "preflop":
                    if a == "raise":
                        if pf_raises == 0:
                            r = g["rfi"]
                        elif pf_raises == 1 and not acted_pf:
                            r = g["threebet"]
                        else:
                            r = r * max(0.08, (1.0 - g["f3bet"]) * 0.45) if acted_pf else g["threebet"] * 0.45
                    elif a == "call":
                        if not acted_pf:
                            if pf_raises == 0:
                                r = min(1.0, g["rfi"] + g["limp"]) if s != bb_seat else 1.0
                            else:
                                r = min(1.0, g["threebet"] + g["pfcall"], g["vpip"] * 1.2)
                        else:
                            r = r * max(0.15, 1.0 - g["f3bet"]) if pf_raises >= 2 else r * 0.75
                    acted_pf = True
                    if loose:
                        r = max(r, 0.5)
                else:
                    if a == "raise":
                        if loose:
                            t = 0.97
                        else:
                            ag = g["aggr_" + st]
                            t = 0.5 + (ag - 0.25) * 1.2
                            t = 0.3 if t < 0.3 else (0.95 if t > 0.95 else t)
                        if to_call > 0:
                            t = t ** 1.5
                        base = pot + to_call
                        if base > 0 and (amt - current) / base >= big_frac and not loose:
                            t *= big_factor
                        r *= t
                    elif a == "call":
                        if not loose:
                            r *= 1.0 - 0.5 * g["fbet_" + st]
            if a == "call":
                sbet[s] = m + amt
                pot += amt
            elif a == "raise":
                add = amt - m
                if add > 0:
                    sbet[s] = m + add
                    pot += add
                if sbet.get(s, 0) > current:
                    current = sbet[s]
                if st == "preflop":
                    pf_raises += 1
        if r < 0.02:
            return 0.02
        return 1.0 if r > 1.0 else r

    def table_summary(self, seats):
        try:
            fes = []
            maxag = 0.0
            maniacs = stations = 0
            prod = 1.0
            for s in seats:
                if s == self.my_seat:
                    continue
                fe = self.fold_equity(s, "flop")
                fes.append(fe)
                prod *= fe
                g = self.get(s)
                ag = g["aggr_post"]
                if ag > maxag:
                    maxag = ag
                a = self.archetype(s)
                if a in ("maniac", "random", "always_raise", "always_allin"):
                    maniacs += 1
                elif a in ("station", "passive_fish"):
                    stations += 1
            return {
                "min_fold_equity": min(fes) if fes else 0.45,
                "all_fold_prob": prod if fes else 0.45,
                "max_aggr": maxag,
                "any_maniac": maniacs > 0,
                "any_station": stations > 0,
                "n_maniacs": maniacs,
                "n_stations": stations,
                "n": len(fes),
            }
        except Exception:
            return {"min_fold_equity": 0.4, "all_fold_prob": 0.3, "max_aggr": 0.3, "any_maniac": False,
                    "any_station": False, "n_maniacs": 0, "n_stations": 0, "n": 0}


def _pct_fn(a, b):
    return HAND_PCT.get(hk(CARD_INT[a], CARD_INT[b]), 0.5)


NOISE_ARCH = ("random", "always_raise", "always_allin")
CALLER_ARCH = ("station", "passive_fish", "random", "always_raise", "always_allin", "maniac")


class Stats:
    def __init__(self, n, me):
        self.n = n
        self.me = me
        self.m = OppModel(n, me, pct_fn=_pct_fn)

    def observe(self, summary):
        self.m.observe_hand(summary)

    def g(self, s):
        return self.m.get(s)

    def arch(self, s):
        return self.m.archetype(s)

    def ex(self, s):
        return self.m.exploit(s)

    def vpip(self, s):
        return self.g(s)["vpip"]

    def pfr(self, s):
        return self.g(s)["pfr"]

    def threebet(self, s):
        return self.g(s)["threebet"]

    def fold_pf(self, s):
        if self.arch(s) == "always_fold":
            return 0.99
        return 1.0 - self.g(s)["vpip"]

    def aggr(self, s):
        g = self.g(s)
        v = g.get("aggr_post")
        if v is None:
            v = (g.get("aggr_flop", 0.28) + g.get("aggr_turn", 0.25) + g.get("aggr_river", 0.22)) / 3.0
        return v

    def fold_bet(self, s):
        a = self.arch(s)
        if a == "always_fold":
            return 0.97
        if a in ("always_allin", "always_raise"):
            return 0.02
        return self.g(s)["fbet"]

    def is_station(self, s):
        a = self.arch(s)
        if a in ("station", "always_raise", "always_allin"):
            return True
        return self.fold_bet(s) < PARAMS["station_fold"] and self.vpip(s) > 0.45

    def is_caller(self, s):
        return self.arch(s) in CALLER_ARCH or self.fold_bet(s) < PARAMS["station_fold"]

    def noise(self, s):
        return self.arch(s) in NOISE_ARCH

    def alpha(self, s):
        if self.noise(s):
            return 0.0
        a = self.aggr(s)
        f = (1.0 - a) ** 2 * 2.0
        if self.arch(s) == "maniac":
            f *= 0.4
        return PARAMS["tight_alpha"] * max(0.08, min(1.8, f))

    def call_alpha(self, s):
        if self.noise(s):
            return 0.0
        return PARAMS["tight_call"] * self.fold_bet(s)


def _range_pool(pct, dead, rnd, n):
    top = max(2, int(pct * 1326))
    soft_top = min(1326, int(top * PARAMS["range_soft_mult"]) + 1)
    soft = PARAMS["range_soft"]
    pool = []
    tries = 0
    lim_tries = n * 5
    combos = COMBOS
    while len(pool) < n and tries < lim_tries:
        tries += 1
        lim = soft_top if rnd() < soft else top
        a, b = combos[int(rnd() * lim)]
        if a in dead or b in dead:
            continue
        pool.append((a, b))
    if not pool:
        for a, b in combos:
            if a not in dead and b not in dead:
                pool.append((a, b))
                if len(pool) >= n:
                    break
    return pool


def _weights(pool, board, expo):
    m = len(pool)
    fb = make_board_eval(board)
    scores = [fb(a, b) for a, b in pool]
    order = sorted(range(m), key=scores.__getitem__)
    q = [0.0] * m
    for rank, i in enumerate(order):
        q[i] = (rank + 1.0) / m
    if len(board) < 5:
        sc = [0, 0, 0, 0]
        for c in board:
            sc[c & 3] += 1
        fdq = PARAMS["fd_q"]
        for i, (a, b) in enumerate(pool):
            sa, sb = a & 3, b & 3
            if (sa == sb and sc[sa] == 2) or (sc[sa] == 3 and sa != sb) or (sc[sb] == 3 and sa != sb):
                if q[i] < fdq:
                    q[i] = fdq
    cw = []
    tot = 0.0
    for x in q:
        w = x ** expo
        if w < 0.01:
            w = 0.01
        tot += w
        cw.append(tot)
    return cw


def mc_equity(hero, board, vspecs, rng, budget_s, max_iter):
    rnd = rng.random
    choices = rng.choices
    dead = set(hero)
    dead.update(board)
    pools = []
    pn = PARAMS["pool_n"]
    for pct, expo in vspecs:
        pool = _range_pool(pct, dead, rnd, pn)
        cw = _weights(pool, board, expo) if (board and expo > 0.05) else None
        pools.append((pool, cw))
    deck = [c for c in range(52) if c not in dead]
    nd = len(deck)
    nb = 5 - len(board)
    h1, h2 = hero
    t_end = _perf() + budget_s
    min_iter = PARAMS["mc_min_iter"]
    f = None
    hs = None
    if nb == 0:
        f = make_board_eval(board)
        hs = f(h1, h2)
    wins = 0.0
    done = 0
    it = 0
    while it < max_iter:
        if (it & 15) == 0 and it >= min_iter and _perf() > t_end:
            break
        it += 1
        used = set()
        vh = []
        ok = True
        for pool, cw in pools:
            for _t in range(8):
                if cw is None:
                    c = pool[int(rnd() * len(pool))]
                else:
                    c = choices(pool, cum_weights=cw)[0]
                if c[0] not in used and c[1] not in used:
                    break
            else:
                ok = False
                break
            used.add(c[0])
            used.add(c[1])
            vh.append(c)
        if not ok:
            continue
        if nb:
            run = []
            while len(run) < nb:
                c = deck[int(rnd() * nd)]
                if c in used:
                    continue
                used.add(c)
                run.append(c)
            full = board + run
            hs = eval7(full + [h1, h2])
            best = None
            ties = 0
            for a, b in vh:
                v = eval7(full + [a, b])
                if best is None or v > best:
                    best = v
                    ties = 1 if v == hs else 0
                elif v == best and v == hs:
                    ties += 1
        else:
            best = None
            ties = 0
            for a, b in vh:
                v = f(a, b)
                if best is None or v > best:
                    best = v
                    ties = 1 if v == hs else 0
                elif v == best and v == hs:
                    ties += 1
        done += 1
        if hs > best:
            wins += 1.0
        elif hs == best:
            wins += 1.0 / (ties + 1)
    if done == 0:
        return 0.5 / max(1, len(vspecs))
    return wins / done


def hero_outs(hole, board):
    if len(board) >= 5 or len(board) < 3:
        return 0
    cards = list(hole) + list(board)
    outs = 0
    sc = [0, 0, 0, 0]
    for c in cards:
        sc[c & 3] += 1
    for s in range(4):
        if sc[s] == 4 and ((hole[0] & 3) == s or (hole[1] & 3) == s):
            outs += 9
            break
    mask = 0
    for c in cards:
        mask |= 1 << (c >> 2)
    if mask & (1 << 12):
        mask |= 1 << 13
    m = ((mask & ((1 << 13) - 1)) << 1) | (1 if mask & (1 << 12) else 0)
    hole_bits = 0
    for c in hole:
        r = (c >> 2) + 1
        hole_bits |= 1 << r
        if r == 13:
            hole_bits |= 1
    best = 0
    for lo in range(0, 10):
        w = (m >> lo) & 0b11111
        cnt = bin(w).count("1")
        if cnt == 4 and (hole_bits >> lo) & 0b11111:
            if w in (0b01111, 0b11110) and lo + 4 <= 13 and lo >= 0:
                best = max(best, 8 if (w == 0b01111 and lo + 4 < 13) or (w == 0b11110 and lo > 0) else 4)
            else:
                best = max(best, 4)
    if (m & 0b1111) == 0b1111 and best == 8 and False:
        best = 4
    straight_now = False
    for lo in range(0, 10):
        if (m >> lo) & 0b11111 == 0b11111:
            straight_now = True
    if not straight_now:
        outs += best
    return outs


class Agent:
    def __init__(self):
        self.rng = random.Random()
        self.seat = None
        self.n = None
        self.stats = None
        self.think = 0.0
        self.decisions = 0
        self.hand_no = 0

    def on_table_start(self, info):
        try:
            self.seat = int(info.get("seat", 0))
            self.n = int(info.get("num_players", 8))
            self.stats = Stats(self.n, self.seat)
        except Exception:
            self.stats = None

    def on_hand_end(self, summary):
        try:
            if self.stats is not None:
                self.stats.observe(summary)
        except Exception:
            pass

    def act(self, state):
        t0 = _perf()
        try:
            out = self._legalize(self._decide(state), state)
        except Exception:
            out = self._fallback(state)
        self.decisions += 1
        self.think += _perf() - t0 + PARAMS["ipc_ms"] / 1000.0
        return out

    @staticmethod
    def _fallback(state):
        try:
            legal = state.get("legal_actions") or []
            if "check" in legal:
                return {"action": "check"}
            return {"action": "fold"}
        except Exception:
            return {"action": "fold"}

    def _legalize(self, d, state):
        legal = state.get("legal_actions") or []
        to_call = state.get("to_call") or 0
        if not isinstance(d, dict):
            return self._fallback(state)
        a = d.get("action")
        if a in ("raise", "all_in"):
            if ("raise" in legal and state.get("min_raise_to") is not None
                    and state.get("max_raise_to") is not None):
                lo = int(state["min_raise_to"])
                hi = int(state["max_raise_to"])
                if a == "all_in":
                    amt = hi
                else:
                    try:
                        amt = int(d.get("amount"))
                    except (TypeError, ValueError, OverflowError):
                        amt = lo
                amt = max(lo, min(hi, amt))
                return {"action": "raise", "amount": amt}
            a = "call"
        if a == "call":
            if to_call > 0 and "call" in legal:
                return {"action": "call"}
            if "check" in legal:
                return {"action": "check"}
            return {"action": "fold"}
        if a == "check":
            if "check" in legal:
                return {"action": "check"}
            return {"action": "fold"}
        if a == "fold":
            if "check" in legal:
                return {"action": "check"}
            return {"action": "fold"}
        return self._fallback(state)

    def _budget(self, pre):
        if PARAMS["mc_fixed_iter"]:
            return 10.0, PARAMS["mc_fixed_iter"]
        base = (PARAMS["mc_ms_pre"] if pre else PARAMS["mc_ms"]) / 1000.0
        if self.think > PARAMS["cheap_mode_s"]:
            return 0.0003, PARAMS["cheap_iter"]
        hn = max(1, self.hand_no)
        allowed = PARAMS["pace_s"] * hn / 1000.0 + 0.8
        if self.think > allowed:
            base *= 0.5
        return base, PARAMS["mc_max_iter"]

    def _context(self, state):
        n = len(state["stacks"])
        seat = state["seat"]
        button = state["button"]
        hist = state.get("history") or []
        sb_seat = bb_seat = None
        for h in hist:
            if h.get("action") == "small_blind":
                sb_seat = h["seat"]
            elif h.get("action") == "big_blind":
                bb_seat = h["seat"]
        if bb_seat is None:
            bb_seat = (button + 2) % n if n > 2 else (button + 1) % n
        if sb_seat is None:
            sb_seat = (button + 1) % n if n > 2 else button
        ctx = {"n": n, "seat": seat, "button": button, "sb": sb_seat, "bb": bb_seat, "hist": hist}
        pf = []
        for h in hist:
            if h.get("street") == "preflop" and h.get("action") not in ("small_blind", "big_blind"):
                pf.append(h)
        raises = [h for h in pf if h["action"] == "raise"]
        ctx["pf_raises"] = raises
        limpers = []
        for h in pf:
            if h["action"] == "raise":
                break
            if h["action"] == "call":
                limpers.append(h["seat"])
        ctx["limpers"] = limpers
        role = {}
        lvl = 0
        for h in pf:
            s = h["seat"]
            if h["action"] == "raise":
                lvl += 1
                role[s] = ("raise", lvl, h.get("amount") or 0)
            elif h["action"] == "call":
                role[s] = ("call", lvl, h.get("amount") or 0)
            elif h["action"] == "check":
                role[s] = ("check", lvl, 0)
        ctx["role"] = role
        ctx["pf_aggr"] = raises[-1]["seat"] if raises else None
        sizes = {}
        pot = 0
        sb = {}
        street = "preflop"
        for h in hist:
            st_ = h.get("street")
            if st_ != street:
                street = st_
                sb = {}
            s_ = h.get("seat")
            a = h.get("action")
            amt = h.get("amount") or 0
            if a in ("small_blind", "big_blind", "call"):
                sb[s_] = sb.get(s_, 0) + amt
                pot += amt
            elif a == "raise":
                prev_max = max(sb.values()) if sb else 0
                add = amt - sb.get(s_, 0)
                if street != "preflop" and pot > 0:
                    sizes.setdefault(s_, []).append((amt - prev_max) / float(pot + prev_max - sb.get(s_, 0)))
                sb[s_] = amt
                pot += max(0, add)
        ctx["sizes"] = sizes
        return ctx

    def _postorder(self, s, ctx):
        return (s - ctx["button"] - 1) % ctx["n"]

    def _pf_range(self, s, ctx):
        st = self.stats
        r = ctx["role"].get(s)
        if r is None:
            return 1.0
        kind, lvl, amt = r
        if st is not None and st.noise(s):
            return 1.0
        if kind == "raise":
            if lvl <= 1:
                p = st.pfr(s) if st else PARAMS["prior_pfr"]
            elif lvl == 2:
                p = max(PARAMS["threebet_range_floor"], st.threebet(s) if st else PARAMS["prior_3bet"])
                if st:
                    p = max(p, st.pfr(s) * 0.35)
            else:
                p = PARAMS["fourbet_range"]
                if st:
                    p = max(p, st.pfr(s) * 0.2)
            if st and amt >= 1800:
                p = max(p, st.g(s)["shove"] * 0.9)
        elif kind == "call":
            v = st.vpip(s) if st else PARAMS["prior_vpip"]
            p = v * PARAMS["call_range_mult"]
            if lvl >= 2:
                p *= 0.5
        else:
            p = 1.0
        return max(PARAMS["range_min"], min(1.0, p))

    def _post_expo(self, s, ctx, street):
        st = self.stats
        aggr = 0.0
        calls = 0
        for h in ctx["hist"]:
            if h.get("seat") != s or h.get("street") == "preflop":
                continue
            if h.get("action") == "call":
                calls += 1
        big = PARAMS["big_bet_frac"]
        for f in ctx.get("sizes", {}).get(s, ()):
            aggr += PARAMS["big_bet_w"] if f >= big else PARAMS["small_bet_w"]
        alpha = st.alpha(s) if st else PARAMS["tight_alpha"]
        calpha = st.call_alpha(s) if st else PARAMS["tight_call"] * PARAMS["prior_fold_bet"]
        return alpha * aggr + calpha * calls

    def _decide(self, state):
        self.hand_no = state.get("hand_number", self.hand_no) or self.hand_no
        if self.stats is None or self.stats.n != len(state["stacks"]):
            self.n = len(state["stacks"])
            self.seat = state["seat"]
            self.stats = Stats(self.n, self.seat)
        hole = [CARD_INT[c] for c in state["hole_cards"]]
        board = [CARD_INT[c] for c in state["board"]]
        ctx = self._context(state)
        if state["street"] == "preflop":
            return self._preflop(state, hole, ctx)
        return self._postflop(state, hole, board, ctx)

    @staticmethod
    def _raise(state, to):
        to = int(to)
        hi = state.get("max_raise_to")
        if hi is not None:
            my_total = state["bets"][state["seat"]] + state["stacks"][state["seat"]]
            if to >= my_total * PARAMS["shove_frac"] and to >= hi * PARAMS["shove_frac"]:
                if to >= my_total * 0.6:
                    return {"action": "raise", "amount": hi}
        return {"action": "raise", "amount": to}

    def _preflop(self, state, hole, ctx):
        legal = state["legal_actions"]
        bb = state["big_blind"]
        seat = state["seat"]
        n = ctx["n"]
        key = hk(hole[0], hole[1])
        pct = HAND_PCT.get(key, 1.0)
        to_call = state["to_call"]
        pot = state["pot"]
        raises = ctx["pf_raises"]
        limpers = ctx["limpers"]
        can_raise = "raise" in legal
        st = self.stats
        first = (ctx["bb"] + 1) % n
        idx = (seat - first) % n
        behind = n - 1 - idx
        behind_seats = [(seat + i) % n for i in range(1, behind + 1)]
        behind_seats = [s for s in behind_seats if not state["folded"][s]]
        my_order = self._postorder(seat, ctx)

        if not raises:
            if not limpers and seat != ctx["bb"]:
                op = PARAMS["open_pct"]
                thr = op[min(len(op) - 1, max(1, behind))]
                if st and behind_seats:
                    folds = min(st.fold_pf(s) for s in behind_seats)
                    if folds > 0.75:
                        thr *= PARAMS["steal_wide_mult"]
                    elif any(st.is_caller(s) for s in behind_seats):
                        thr *= PARAMS["station_open_mult"]
                if pct <= thr and can_raise:
                    size = PARAMS["open_bb_late"] if behind <= 3 else PARAMS["open_bb_early"]
                    if seat == ctx["sb"]:
                        size = PARAMS["open_bb_early"]
                    if st:
                        size += PARAMS["station_open_extra"] * sum(1 for s in behind_seats if st.is_station(s))
                        size += PARAMS["noise_open_extra"] * sum(1 for s in behind_seats if st.noise(s))
                    return self._raise(state, size * bb)
                if seat == ctx["sb"] and pct <= PARAMS["sb_complete_pct"] * 0.5:
                    return {"action": "call"}
                return {"action": "fold"}
            nl = len(limpers)
            if to_call == 0:
                if can_raise and pct <= PARAMS["bb_raise_vs_limp_pct"]:
                    return self._raise(state, (PARAMS["iso_bb"] + PARAMS["iso_per_limper"] * nl
                                               + PARAMS["iso_oop_extra"]) * bb)
                return {"action": "check"}
            ip = behind <= 2 and seat not in (ctx["sb"], ctx["bb"])
            thr = PARAMS["iso_pct"] + (PARAMS["iso_ip_bonus"] if ip else 0.0)
            if st and all(st.is_caller(s) for s in limpers):
                thr += PARAMS["iso_caller_bonus"]
            if can_raise and pct <= thr:
                size = PARAMS["iso_bb"] + PARAMS["iso_per_limper"] * nl
                if not ip:
                    size += PARAMS["iso_oop_extra"]
                if st:
                    size += PARAMS["noise_open_extra"] * sum(1 for s in set(limpers) | set(behind_seats) if st.noise(s))
                return self._raise(state, size * bb)
            if seat == ctx["sb"] and pct <= PARAMS["sb_complete_pct"]:
                return {"action": "call"}
            spec = (hole[0] >> 2) == (hole[1] >> 2) or (hole[0] & 3) == (hole[1] & 3)
            if pct <= PARAMS["overlimp_pct"] and (spec or pct <= PARAMS["overlimp_pct"] * 0.6):
                return {"action": "call"}
            return {"action": "fold"}

        aggr = raises[-1]["seat"]
        lvl = len(raises)
        in_seats = [s for s in range(n) if s != seat and not state["folded"][s]
                    and s in ctx["role"] and ctx["role"][s][0] in ("raise", "call")]
        if aggr not in in_seats:
            in_seats.append(aggr)
        k = max(1, len(in_seats))
        my_total = state["bets"][seat] + state["stacks"][seat]
        allin_call = to_call >= state["stacks"][seat]
        ip = my_order > self._postorder(aggr, ctx) and seat not in (ctx["sb"], ctx["bb"])
        R = PARAMS["real_ip"] if ip else PARAMS["real_oop"]
        R -= PARAMS["behind_penalty"] * len(behind_seats)
        is_pair = (hole[0] >> 2) == (hole[1] >> 2)
        suited = (hole[0] & 3) == (hole[1] & 3)
        if is_pair and to_call <= 0.07 * my_total:
            R += PARAMS["setmine_bonus"]
        elif suited and to_call <= 0.05 * my_total:
            R += PARAMS["suited_bonus"]
        noise_aggr = st is not None and (st.noise(aggr) or st.arch(aggr) == "maniac")
        if noise_aggr:
            R += PARAMS["real_vs_noise"]
        if allin_call or to_call >= 0.5 * my_total:
            R = 1.0
        R = max(0.4, min(1.15, R))
        need = to_call
        win_pot = pot + to_call
        premium = pct <= PARAMS["premium_pct"]
        teq = table_eq(key, k)
        if not premium and teq * R * win_pot < need * PARAMS["pre_prune"]:
            return {"action": "fold"}
        vspecs = [(self._pf_range(s, ctx), 0.0) for s in in_seats]
        budget, max_it = self._budget(True)
        eq = mc_equity(hole, [], vspecs, self.rng, budget, max_it)
        share = 1.0 / (k + 1)
        rre = PARAMS["reraise_eq_noise"] if noise_aggr else PARAMS["reraise_eq"]
        rr_t = share + (rre - 0.5) * 2 * (1 - share) * (1.0 if k == 1 else PARAMS["mw_tight"])
        if can_raise and (premium or eq >= rr_t):
            cur = max(state["bets"])
            if lvl == 1:
                mult = PARAMS["threebet_ip"] if ip else PARAMS["threebet_oop"]
                if st is not None and st.noise(aggr):
                    mult *= PARAMS["noise_3bet_mult"]
                elif st is not None and st.is_caller(aggr):
                    mult *= PARAMS["threebet_caller_mult"]
                to = cur * mult + (k - 1) * cur
            else:
                to = cur * PARAMS["fourbet_mult"]
            if lvl >= 3 or to >= my_total * PARAMS["shove_frac"]:
                if premium or eq >= rr_t + 0.05:
                    return {"action": "all_in"}
            else:
                return self._raise(state, to)
        if eq * R * win_pot >= need:
            return {"action": "call"}
        return {"action": "fold"}

    def _postflop(self, state, hole, board, ctx):
        legal = state["legal_actions"]
        seat = state["seat"]
        n = ctx["n"]
        si = STREET_I[state["street"]]
        pot = state["pot"]
        to_call = state["to_call"]
        bets = state["bets"]
        cur = max(bets)
        can_raise = "raise" in legal
        st = self.stats
        villains = [s for s in range(n) if s != seat and not state["folded"][s]]
        k = max(1, len(villains))
        vspecs = []
        for s in villains:
            vspecs.append((self._pf_range(s, ctx), self._post_expo(s, ctx, si)))
        budget, max_it = self._budget(False)
        eq = mc_equity(hole, board, vspecs, self.rng, budget, max_it)
        outs = hero_outs(hole, board)
        share = 1.0 / (k + 1)
        mwf = 1.0 if k == 1 else PARAMS["mw_tight"]

        def thr(t):
            return share + (t - 0.5) * 2 * (1 - share) * mwf

        stations = st is not None and all(st.is_station(s) for s in villains)
        any_station = st is not None and any(st.is_station(s) for s in villains)
        fe = 1.0
        if st is not None:
            fe = 1.0
            for s in villains:
                fe *= st.fold_bet(s)
        my_total = bets[seat] + state["stacks"][seat]

        callers = st is not None and all(st.is_caller(s) for s in villains)
        fb_avg = (sum(st.fold_bet(s) for s in villains) / k) if st is not None else PARAMS["prior_fold_bet"]
        fold_scale = max(0.0, min(1.0, fb_avg / 0.4))
        edge = PARAMS["vb_min_edge"]

        def thr2(t):
            t_hu = 0.5 + edge + (t - 0.5 - edge) * fold_scale
            m = 1.0 if (k == 1 or callers) else PARAMS["mw_tight"]
            return share + (t_hu - 0.5) * 2 * (1 - share) * m

        if to_call == 0:
            vb = thr2(PARAMS["vb_thresh"][si])
            if k == 1 and st is not None and si < 3 and eq >= vb + PARAMS["trap_margin"]:
                v = villains[0]
                if (self._postorder(v, ctx) > self._postorder(seat, ctx)
                        and (st.noise(v) or st.arch(v) in ("maniac", "lag"))
                        and st.aggr(v) >= PARAMS["trap_aggr"]
                        and self.rng.random() < PARAMS["trap_freq"]):
                    return {"action": "check"}
            if can_raise and eq >= vb:
                frac = PARAMS["value_frac"][si]
                if eq >= vb + 0.15:
                    frac += PARAMS["strong_bonus"]
                if any_station:
                    frac *= PARAMS["station_size"]
                elif st is not None and any(st.noise(s) for s in villains):
                    frac *= PARAMS["noise_size"]
                frac = min(frac, PARAMS["max_bet_frac"])
                return self._raise(state, cur + frac * pot)
            if (can_raise and k == 1 and st is not None and st.arch(villains[0]) == "random"
                    and self.rng.random() < PARAMS["noise_bluff"]):
                return self._raise(state, cur + PARAMS["noise_bluff_frac"] * pot)
            if can_raise and not any_station:
                rnd = self.rng.random()
                hist = ctx["hist"]
                if si == 1 and ctx["pf_aggr"] == seat and k == 1:
                    if rnd < PARAMS["cbet_bluff"] * min(1.6, fe / 0.4):
                        return self._raise(state, cur + PARAMS["bluff_frac"] * pot)
                if si < 3 and outs >= PARAMS["outs_strong"] and k <= 2:
                    if rnd < PARAMS["semibluff"] * min(1.5, fe / 0.35):
                        return self._raise(state, cur + 0.6 * pot)
                if si == 3 and k == 1 and eq < 0.2:
                    v = villains[0]
                    checked = any(h.get("seat") == v and h.get("street") == "river"
                                  and h.get("action") == "check" for h in hist)
                    if checked and rnd < PARAMS["river_bluff"] * min(2.0, fe / 0.4):
                        return self._raise(state, cur + 0.6 * pot)
            return {"action": "check"}

        pot_odds = to_call / float(pot + to_call)
        req = pot_odds * PARAMS["call_margin"][si]
        if outs >= PARAMS["outs_strong"] and si < 3 and to_call < state["stacks"][seat]:
            req *= PARAMS["draw_disc"]
        rt = thr2(PARAMS["raise_thresh"][si])
        if can_raise and eq >= rt:
            to = cur + (pot + to_call) * PARAMS["raise_pot_frac"]
            if any_station:
                to = cur + (pot + to_call) * PARAMS["raise_pot_frac"] * PARAMS["station_size"]
            return self._raise(state, to)
        if eq >= req:
            return {"action": "call"}
        return {"action": "fold"}


try:
    import gc as _gc
    _gc.collect()
    _gc.freeze()
except Exception:
    pass
