import gc
import random
import time

RANKS = "23456789TJQKA"
SUITS = "cdhs"
CI = {r + s: RANKS.index(r) * 4 + SUITS.index(s) for r in RANKS for s in SUITS}
RK = [5 ** (c >> 2) for c in range(52)]
SK = [8 ** (c & 3) for c in range(52)]

FS = [-1] * 4096
for _i in range(4096):
    for _s in range(4):
        if (_i >> (3 * _s)) & 7 >= 5:
            FS[_i] = _s


def _sh(mask):
    m = (mask << 1) | (mask >> 12 & 1)
    for top in range(13, 3, -1):
        if (m >> (top - 4)) & 31 == 31:
            return top - 1
    return -1


def _fl(mask):
    sh = _sh(mask)
    if sh >= 0:
        return (8 << 20) | (sh << 16)
    v = 5
    k = 0
    for r in range(12, -1, -1):
        if mask >> r & 1:
            v = (v << 4) | r
            k += 1
            if k == 5:
                break
    return v


FL = [(_fl(m) if bin(m).count("1") >= 5 else 0) for m in range(8192)]
HR = {}


def _slow(cards):
    counts = [0] * 13
    mask = 0
    for c in cards:
        counts[c >> 2] += 1
        mask |= 1 << (c >> 2)
    g = sorted(((n, r) for r, n in enumerate(counts) if n), reverse=True)
    tn, tr = g[0]
    if tn == 4:
        k = max(r for r in range(13) if counts[r] and r != tr)
        return (7 << 20) | (tr << 16) | (k << 12)
    if tn == 3 and len(g) > 1 and g[1][0] >= 2:
        return (6 << 20) | (tr << 16) | (g[1][1] << 12)
    sh = _sh(mask)
    if sh >= 0:
        return (4 << 20) | (sh << 16)
    if tn == 3:
        s = [r for n, r in g if n == 1]
        return (3 << 20) | (tr << 16) | (s[0] << 12) | (s[1] << 8)
    if tn == 2:
        p = [r for n, r in g if n == 2]
        if len(p) >= 2:
            k = max(r for r in range(13) if counts[r] and r != p[0] and r != p[1])
            return (2 << 20) | (p[0] << 16) | (p[1] << 12) | (k << 8)
        s = [r for n, r in g if n == 1]
        return (1 << 20) | (tr << 16) | (s[0] << 12) | (s[1] << 8) | (s[2] << 4)
    s = [r for n, r in g]
    return (s[0] << 16) | (s[1] << 12) | (s[2] << 8) | (s[3] << 4) | s[4]


def ev(cards):
    k = 0
    s = 0
    for c in cards:
        k += RK[c]
        s += SK[c]
    v = HR.get(k)
    if v is None:
        v = HR[k] = _slow(cards)
    fs = FS[s]
    if fs >= 0:
        m = 0
        for c in cards:
            if c & 3 == fs:
                m |= 1 << (c >> 2)
        f = FL[m]
        if f > v:
            return f
    return v


QG = [0.02, 0.04, 0.07, 0.11, 0.16, 0.24, 0.35, 0.5, 0.75, 1.0]
_TBL = "AA 801 830 842 855 859 862 854 858 854 854;KK 647 687 696 720 724 744 772 803 811 829;QQ 499 569 624 670 679 697 717 741 772 791;JJ 344 483 554 615 633 659 677 716 739 772;TT 207 417 489 576 595 633 648 676 719 746;AKs 404 460 562 606 637 649 665 677 671 665;99 185 333 449 517 563 591 619 641 684 717;AKo 381 433 535 587 614 627 650 648 652 650;AQs 369 366 467 555 593 612 637 650 658 660;AQo 327 331 432 528 571 599 617 628 636 643;AJs 326 335 385 496 546 592 614 641 650 653;88 187 314 403 480 533 570 599 606 658 703;ATs 305 328 345 437 506 566 592 618 625 639;AJo 294 299 357 464 522 568 593 605 629 632;77 186 315 379 451 496 549 565 579 616 664;ATo 267 284 294 416 482 536 570 592 611 629;A9s 290 293 312 392 468 522 561 583 609 629;66 197 313 385 426 478 530 543 568 588 629;A8s 288 299 303 366 443 497 533 576 604 616;KQs 336 337 364 410 443 478 533 580 616 638;A9o 259 252 280 357 438 481 533 562 588 608;KQo 298 306 325 378 411 454 512 561 599 615;KJs 304 332 352 380 409 448 516 562 604 627;A7s 296 294 308 358 410 471 522 556 598 608;55 192 313 379 409 452 498 518 546 558 602;A8o 254 261 257 326 400 469 514 546 574 597;KTs 266 312 353 375 392 439 507 548 593 620;A6s 299 303 314 353 391 444 505 545 577 595;A5s 302 314 325 368 396 450 493 534 564 597;KJo 265 290 322 341 378 418 496 541 590 606;A4s 314 319 316 357 390 436 493 534 572 590;A7o 266 263 270 322 373 445 498 531 562 590;A3s 301 309 312 348 385 427 488 525 558 576;KTo 233 278 324 334 365 399 466 525 578 599;QJs 280 341 348 380 392 419 465 514 580 599;44 190 305 378 418 430 475 501 515 536 567;A5o 271 280 282 325 362 422 465 517 557 576;A2s 295 306 306 348 388 425 470 517 542 575;K9s 260 289 339 350 370 408 466 520 573 597;A6o 256 258 270 317 362 421 475 509 552 578;QTs 239 324 345 373 393 405 451 504 556 592;33 186 314 367 407 427 454 484 495 509 528;K8s 265 277 314 344 354 382 437 503 550 582;A3o 267 264 269 324 346 400 457 497 531 550;A4o 273 273 280 321 360 409 459 503 536 569;QJo 242 303 309 335 359 391 442 485 542 590;K7s 268 285 322 346 348 386 428 484 548 578;A2o 265 261 274 308 354 394 450 493 521 557;K9o 219 242 306 317 339 366 442 503 545 578;JTs 224 317 342 373 390 419 428 468 526 571;Q9s 242 290 337 350 380 391 422 468 529 574;K6s 260 274 332 340 353 385 419 463 536 567;QTo 206 286 319 339 365 377 419 481 549 565;22 177 302 366 391 423 443 468 478 491 502;J9s 217 293 325 356 382 395 401 453 509 558;K8o 220 237 289 309 314 353 415 473 530 558;T9s 202 287 338 357 384 405 410 438 493 542;Q8s 230 300 317 342 368 375 401 455 520 559;K5s 258 280 324 343 340 377 405 452 519 557;JTo 176 282 311 344 366 387 400 437 505 549;K4s 253 284 324 336 338 362 411 451 508 551;K3s 259 277 323 329 344 356 399 448 511 537;K7o 220 242 281 306 312 352 398 446 525 553;Q9o 198 256 295 312 342 361 380 443 515 553;98s 209 270 327 352 378 401 412 415 465 505;K6o 218 247 289 308 314 336 387 452 507 537;K2s 247 272 320 327 340 364 385 440 496 532;J8s 218 291 313 350 362 381 398 431 492 539;T8s 194 287 320 352 379 392 396 419 465 522;Q6s 228 284 307 338 352 366 383 421 493 533;J9o 189 254 285 323 349 365 374 414 488 533;Q7s 230 270 311 332 350 367 381 421 498 546;T7s 186 274 310 339 358 371 379 403 456 503;87s 213 279 320 349 363 392 393 403 432 474;K5o 224 250 282 306 300 332 382 436 489 529;Q5s 220 283 312 329 339 358 387 420 484 515;J7s 201 281 306 338 349 376 380 405 475 529;Q4s 221 282 302 329 340 352 365 406 468 528;T9o 158 255 305 320 349 369 382 392 465 512;Q8o 196 246 275 308 324 342 369 417 489 528;97s 199 264 323 348 357 388 402 394 438 490;T6s 175 271 302 328 341 368 380 386 435 497;J6s 193 270 285 328 338 357 364 396 455 505;Q3s 226 267 300 317 341 340 362 388 465 514;Q2s 216 265 301 320 327 343 359 404 454 502;K4o 224 240 282 304 301 328 373 429 487 529;J5s 200 267 290 319 341 352 377 387 446 501;J8o 170 239 274 320 337 342 361 388 466 518;K3o 210 235 266 291 311 317 356 420 482 514;K2o 210 242 271 288 310 326 355 413 462 502;J4s 188 270 291 327 339 336 357 382 432 494;T8o 158 247 277 315 335 360 363 384 439 499;96s 185 257 312 325 353 370 376 384 420 477;Q7o 178 242 263 290 303 334 352 391 475 521;86s 205 271 307 337 362 379 383 393 407 461;76s 225 276 317 348 362 385 385 400 409 458;98o 165 234 295 317 344 376 371 378 428 476;Q6o 192 246 272 294 316 332 348 388 466 509;Q5o 176 250 264 291 303 314 342 388 457 497;J3s 193 259 285 318 337 339 358 380 430 478;85s 194 256 298 322 342 363 370 369 394 440;T5s 160 246 287 310 333 348 359 378 413 471;J7o 158 239 260 301 316 335 340 368 443 488;65s 220 285 323 338 345 368 383 397 403 428;J2s 187 255 278 313 329 340 361 374 420 468;95s 182 251 295 315 329 347 369 372 402 457;75s 212 276 306 337 347 373 377 388 398 435;T7o 145 236 278 304 325 346 352 366 424 476;97o 163 231 276 306 317 352 354 360 413 467;T4s 166 253 291 318 336 340 355 360 396 461;Q4o 188 232 269 282 303 318 338 372 436 493;J6o 146 238 249 283 297 322 326 361 419 476;87o 176 235 284 319 319 365 357 364 399 449;Q2o 181 230 257 282 298 298 323 358 424 469;T3s 161 246 286 306 324 339 351 363 404 458;J5o 154 231 255 284 293 320 333 356 423 480;T2s 157 240 281 307 333 337 345 356 395 449;54s 217 289 314 342 354 364 378 391 392 413;Q3o 177 240 261 277 298 306 330 374 435 490;86o 169 229 277 299 328 350 351 356 388 438;94s 163 228 274 302 317 341 348 354 392 435;76o 175 246 287 308 326 342 362 366 382 427;64s 204 272 312 334 345 360 374 379 386 413;84s 180 244 285 308 323 345 350 362 382 431;T6o 138 222 261 289 313 330 343 351 405 457;74s 193 260 298 320 335 358 361 365 384 420;96o 154 214 272 289 310 340 339 359 387 452;93s 161 234 280 302 315 337 351 362 380 423;92s 159 233 289 296 317 337 338 347 376 425;J4o 152 228 253 283 298 308 326 352 406 470;53s 204 270 310 330 335 357 363 372 380 392;T5o 124 216 258 280 293 315 320 337 380 444;43s 203 270 303 319 331 337 357 362 370 386;63s 189 252 293 311 322 338 355 363 372 396;J3o 147 224 238 289 288 298 310 334 394 452;82s 168 234 273 294 310 329 340 345 363 405;95o 139 203 261 277 292 316 321 333 374 425;65o 189 252 287 300 318 339 348 356 360 399;J2o 145 219 243 281 291 308 310 330 393 442;83s 160 230 273 298 314 327 343 341 377 410;85o 156 230 263 285 302 329 331 340 366 416;52s 185 253 284 318 329 343 350 347 356 382;T4o 124 219 255 275 295 311 320 333 371 440;73s 174 249 285 302 308 333 348 349 364 397;75o 169 235 275 292 315 333 339 351 359 403;T3o 115 208 254 277 293 293 311 315 375 433;54o 181 252 286 299 309 332 344 350 355 380;62s 177 247 278 305 317 330 343 341 349 380;T2o 115 206 247 266 286 307 307 322 363 420;72s 162 225 265 287 302 318 332 336 351 384;64o 172 234 272 288 304 319 329 341 350 389;94o 115 190 247 265 283 301 304 320 351 408;84o 138 204 243 273 292 306 319 327 346 395;42s 188 253 288 307 321 328 347 349 358 365;32s 180 250 291 302 315 328 338 334 359 359;74o 153 218 261 287 298 318 329 334 345 391;93o 123 187 238 265 291 293 313 322 348 398;53o 167 234 269 282 305 311 329 335 344 371;92o 116 187 238 259 278 294 296 309 340 395;63o 147 217 253 282 299 309 315 318 333 355;82o 122 191 233 262 274 294 294 304 321 366;83o 117 200 226 262 281 295 303 303 329 375;43o 161 231 267 285 296 311 323 336 332 358;73o 135 208 243 268 274 293 310 322 326 356;52o 152 224 255 272 281 305 309 317 327 341;42o 138 213 249 265 279 293 310 306 328 325;62o 130 198 250 268 284 290 292 307 317 340;72o 116 193 223 255 260 285 297 294 309 349;32o 139 207 247 262 284 284 296 304 314 321"

ORDER = []
EQR = {}
PCT = {}
COMBOS = []


def _cls(a, b):
    ra, rb = a >> 2, b >> 2
    if ra < rb:
        ra, rb = rb, ra
    if ra == rb:
        return RANKS[ra] + RANKS[rb]
    return RANKS[ra] + RANKS[rb] + ("s" if (a & 3) == (b & 3) else "o")


def _init_tables():
    by = {}
    for a in range(52):
        for b in range(a + 1, 52):
            by.setdefault(_cls(a, b), []).append((a, b))
    if "@" in _TBL:
        def sc(c):
            a, b = RANKS.index(c[0]), RANKS.index(c[1])
            if a == b:
                return 30 + a * 3
            return a * 2 + b + (4 if c[2] == "s" else 0) - max(0, a - b - 3)
        for c in sorted(by, key=sc, reverse=True):
            ORDER.append(c)
            EQR[c] = None
    else:
        for item in _TBL.split(";"):
            parts = item.split()
            ORDER.append(parts[0])
            EQR[parts[0]] = [int(x) / 1000.0 for x in parts[1:]]
    cum = 0
    for c in ORDER:
        n = len(by[c])
        PCT[c] = (cum + n / 2.0) / 1326.0
        cum += n
        COMBOS.extend(by[c])


_init_tables()


def _warm(budget=0.3):
    rng = random.Random(12345)
    t_end = time.perf_counter() + budget
    deck = list(range(52))
    k = 0
    while True:
        cards = rng.sample(deck, 9)
        ev(cards[:7])
        ev(cards[2:9])
        ev(cards[:5])
        ev(cards[:6])
        k += 1
        if k % 400 == 0 and time.perf_counter() > t_end:
            break


try:
    _warm()
except Exception:
    pass
gc.collect()
try:
    gc.freeze()
except Exception:
    pass
gc.disable()


def eqr(cls, q):
    t = EQR[cls]
    if t is None:
        return max(0.2, min(0.85, 0.5 + (q * 0.6 - PCT[cls]) * 0.6))
    if q <= QG[0]:
        return t[0]
    for i in range(1, 10):
        if q <= QG[i]:
            w = (q - QG[i - 1]) / (QG[i] - QG[i - 1])
            return t[i - 1] * (1 - w) + t[i] * w
    return t[9]


SI = {"preflop": 0, "flop": 1, "turn": 2, "river": 3}


def parse(history, n):
    bets = [0] * n
    pot = 0
    cur = 0
    st = "preflop"
    raises = 0
    out = []
    for h in history:
        s = h["seat"]
        a = h["action"]
        amt = h["amount"] or 0
        if h["street"] != st:
            st = h["street"]
            bets = [0] * n
            cur = 0
            raises = 0
        if a == "small_blind" or a == "big_blind":
            bets[s] += amt
            pot += amt
            if bets[s] > cur:
                cur = bets[s]
            continue
        tc = cur - bets[s]
        if a == "raise":
            x = (amt - cur) / float(max(1, pot + tc))
            out.append((s, SI[st], "r", tc, pot, x, raises, amt))
            pot += amt - bets[s]
            bets[s] = amt
            cur = amt
            raises += 1
        elif a == "call":
            out.append((s, SI[st], "c", tc, pot, tc / float(max(1, pot)), raises, amt))
            bets[s] += amt
            pot += amt
        elif a == "fold":
            out.append((s, SI[st], "f", tc, pot, tc / float(max(1, pot)), raises, 0))
        else:
            out.append((s, SI[st], "k", 0, pot, 0.0, raises, 0))
    return out


class Opp(object):
    def __init__(self):
        self.vp = 0
        self.pfr = 0
        self.tb = 0
        self.tbo = 0
        self.sh = 0
        self.fo = [0, 0, 0]
        self.f3 = [0, 0]
        self.f3o = [0, 0]
        self.f4 = [0, 0]
        self.fr = [0, 0]
        self.pf = [[0, 0, 0], [0, 0, 0], [0, 0, 0]]
        self.ff = [[[0, 0], [0, 0], [0, 0]] for _ in range(3)]
        self.fdev = [0.0, 0]
        self.fres = [[0.0, 0], [0.0, 0], [0.0, 0]]
        self.fra = [0.0, 0]
        self.bk = [0, 0]
        self.sd = {"C": [0, 0.0], "R": [0, 0.0], "3": [0, 0.0], "S": [0, 0.0]}


FP = [0.38, 0.56, 0.66]
FPS = [[0.50, 0.66, 0.70], [0.32, 0.52, 0.58], [0.11, 0.14, 0.20]]
FPS2 = [[0.46, 0.68, 0.82], [0.30, 0.56, 0.80], [0.37, 0.57, 0.85]]


class Agent:
    OPEN_SCALE = 1.0
    STEAL = 1
    STEAL_EDGE = 8.0
    ISO_THR = 0.30
    TB_FRAC = 0.20
    CALL_EQ = 0.41
    BLUFF_PEN = 0.05
    BLUFF_PEN_B = 0.04
    BET_EDGE = 0.03
    CALL_MARGIN = 0.035
    RIVER_MARGIN = 0.02
    RAISE_E = 0.62
    STICKY_C = 0.8
    STICKY_R = 0.6
    BLUFF_MAXX = 1.05
    CBETA = 0.4
    DRAW_RANK = 1
    QS_OPEN = 2.3
    QS_3BET = 1.8
    QS_SHOVE = 3.0
    QS_CALL = 1.6
    SD_MULT = 2.2
    FDEV_W = 8.0
    FRA_W = 3.0
    FRS_W = 6.0
    SO_M = 0.03
    SO_M_TIGHT = 0.03
    SO_QT = 0.15
    SO_MIN_EQ = 0.0
    BIGCALL_M = 0.03
    BIGCALL_ANY = 0
    COMMIT_EC = 0.0
    PAIR_M = 0.15
    PAIR_T = 800
    NEWFP = 1
    CHK_R = 0.85
    RAISE_AF = 2.0
    BIGBET_AF = 0.7
    OVERBET_E = 0.0
    JAM_E = 0.0
    BIGCALL_T = 800
    NSCALE = 1.0
    FOLD_MODEL = 2
    TBB_F = 0.66
    TBB_N = 3
    TBB_P = 1.0
    TBB_IP = 3.5
    TBB_OOP = 4.0
    TBB_EDGE = 10.0
    FBB_F = 0.75
    FBB_N = 3
    FBB_P = 1.0
    FBB_X = 2.2
    BR_F = 0.0
    BR_N = 3
    BR_X = 0.6
    BR_EDGE = 0.10
    BR_PW = 4.0
    SEATP = 1

    def __init__(self):
        self.rng = random.Random()
        self.n = 8
        self.seat = 0
        self.hands = 0
        self.opp = [Opp() for _ in range(10)]
        self.spent = 0.0
        self.bank = 10.0
        self.nhands = 1000
        self.scale = 1.0
        gc.disable()

    def on_table_start(self, info):
        try:
            self.seat = int(info.get("seat", 0) or 0)
            self.n = int(info.get("num_players", 8) or 8)
            self.nhands = int(info.get("hands", 1000) or 1000)
        except Exception:
            self.n = 8
        self.opp = [Opp() for _ in range(max(self.n, 10))]
        try:
            if self.SEATP and self.n == 8 and self.seat == 4:
                pri = {0: ([2, 3], [1, 3], [3, 3]), 1: ([3, 3], [6, 0.5], [6, 1]), 2: ([5, 1.5], [2, 2], [4, 2]), 3: ([6, 1.5], [1, 4], [3, 3]),
                       5: ([3, 3], [0, 6], [4, 3]), 6: ([4, 2], [3, 2], [2, 4]), 7: ([7, 1], [4, 1], [0, 5])}
                for s_, (a_, b_, c_) in pri.items():
                    o = self.opp[s_]
                    o.f3o = list(a_); o.f4 = list(b_); o.fr = list(c_)
        except Exception:
            pass

    def fold_3bet_o(self, i):
        o = self.opp[i]
        return (o.f3o[0] + 0.62 * 5) / (sum(o.f3o) + 5.0)

    def fold_4bet(self, i):
        o = self.opp[i]
        return (o.f4[0] + 0.55 * 4) / (sum(o.f4) + 4.0)

    def vpip(self, i):
        o = self.opp[i]
        return (o.vp + 2.5) / (self.hands + 10.0)

    def rho(self, i):
        return max(0.1, min(0.95, 1.25 - 1.5 * self.vpip(i)))

    def _sdq(self, i, line, q):
        n, s = self.opp[i].sd[line]
        if n >= 3:
            w = n / (n + 6.0)
            q2 = min(1.0, self.SD_MULT * s / n)
            if q2 > q or n >= 6:
                q = (1 - w) * q + w * q2
        return min(1.0, q)

    def q_open(self, i):
        o = self.opp[i]
        return self._sdq(i, "R", min(1.0, self.QS_OPEN * max(0.04, (o.pfr + 1.7) / (self.hands + 12.0))))

    def q_3bet(self, i):
        o = self.opp[i]
        return self._sdq(i, "3", min(1.0, self.QS_3BET * max(0.015, (o.tb + 0.9) / (o.tbo + 15.0))))

    def q_shove(self, i):
        o = self.opp[i]
        return self._sdq(i, "S", min(1.0, self.QS_SHOVE * max(0.012, (o.sh + 0.5) / (self.hands + 25.0))))

    def fold_open(self, i):
        o = self.opp[i]
        return (o.fo[0] + 0.8 * 8) / (sum(o.fo) + 8.0)

    def fold_3bet(self, i):
        o = self.opp[i]
        return (o.f3[0] + 0.55 * 6) / (sum(o.f3) + 6.0)

    def fold_p(self, i, x):
        o = self.opp[i]
        b = 0 if x < 0.4 else (1 if x < 0.9 else 2)
        t = o.pf[b]
        tot = t[0] + t[1] + t[2]
        allf = sum(r[0] for r in o.pf)
        alln = sum(sum(r) for r in o.pf)
        base = FP[b]
        if alln >= 6:
            exp = sum(FP[k] * sum(o.pf[k]) for k in range(3)) / alln
            base = max(0.02, min(0.95, base + (allf / float(alln) - exp) * alln / (alln + 10.0)))
        f = (t[0] + base * 5) / (tot + 5.0)
        if x > 1.6:
            f = f + (0.92 - f) * 0.25 * self.rho(i)
        return max(0.0, min(0.95, f))

    @staticmethod
    def fprior(state, b, pfr, street):
        f = FPS2[state][b]
        if state == 0:
            if pfr:
                f *= 0.7
            elif street >= 2:
                f += (1 - f) * (0.37 if street == 2 else 0.57)
        return f

    def fold_s(self, i, x, state, pfr, street):
        o = self.opp[i]
        b = 0 if x < 0.4 else (1 if x < 0.9 else 2)
        if self.FOLD_MODEL == 2:
            ra, na = o.fra
            d_all = ra / (na + self.FRA_W)
            rs, ns = o.fres[state]
            d = (rs + d_all * self.FRS_W) / (ns + self.FRS_W)
            f = self.fprior(state, b, pfr, street) + d
            if x > 1.6:
                f = f + (0.92 - f) * 0.25 * self.rho(i)
            return max(0.02, min(0.95, f))
        new = self.NEWFP
        base = (FPS2 if new else FPS)[state][b]
        dn = o.fdev[1]
        if dn:
            base = max(0.02, min(0.95, base + o.fdev[0] / dn * dn / (dn + self.FDEV_W)))
        c = o.ff[state][b]
        f = (c[0] + base * 5) / (c[1] + 5.0)
        if state == 0:
            if pfr:
                f *= 0.7 if new else 0.5
            elif street >= 2:
                f += (1 - f) * ((0.37 if street == 2 else 0.57) if new else 0.3)
        if x > 1.6:
            f = f + (0.92 - f) * 0.25 * self.rho(i)
        return max(0.0, min(0.95, f))

    @staticmethod
    def hand_ctx(evs, upto=None):
        state = {}
        pfr = None
        for e in evs:
            if e[1] == 0:
                if e[2] == "r":
                    pfr = e[0]
            elif e[2] == "r":
                state[e[0]] = 2
            elif e[2] == "c" and e[3] > 0 and state.get(e[0], 0) < 2:
                state[e[0]] = 1
        return state, pfr

    def agg_bet(self, i):
        o = self.opp[i]
        return (o.bk[0] + 0.35 * 8) / (o.bk[0] + o.bk[1] + 8.0)

    def agg_raise(self, i):
        o = self.opp[i]
        r = sum(t[2] for t in o.pf)
        n = sum(sum(t) for t in o.pf)
        return (r + 0.08 * 12) / (n + 12.0)

    def on_hand_end(self, summary):
        try:
            self._learn(summary)
        except Exception:
            pass
        self.hands += 1

    def _learn(self, summary):
        n = self.n
        evs = parse(summary["history"], n)
        vp = set()
        pfr = set()
        line = {}
        raised = set()
        faced_open = set()
        tbo = set()
        cstate = {}
        pfr_s = None
        curb = 0
        bet_st = {}
        for (s, st, a, tc, pot, x, raises, amt) in evs:
            o = self.opp[s]
            if st == 0 and tc > 0 and s in raised and curb < 800 and a in "fcr":
                if raises == 2:
                    o.f3o[0 if a == "f" else 1] += 1
                elif raises >= 3:
                    o.f4[0 if a == "f" else 1] += 1
            if st == 0 and a == "r":
                pfr_s = s
                curb = amt
            if st > 0:
                if tc > 0 and a in "fcr" and bet_st.get(s) == st:
                    o.fr[0 if a == "f" else 1] += 1
                if a == "r":
                    bet_st[s] = st
                if tc > 0 and a in "fcr":
                    xx = tc / float(max(1, pot))
                    bb_ = 0 if xx < 0.4 else (1 if xx < 0.9 else 2)
                    k_ = cstate.get(s, 0)
                    res_ = (1.0 if a == "f" else 0.0) - self.fprior(k_, bb_, s == pfr_s, st)
                    o.fres[k_][0] += res_
                    o.fres[k_][1] += 1
                    o.fra[0] += res_
                    o.fra[1] += 1
                    c_ = o.ff[k_][bb_]
                    c_[1] += 1
                    if a == "f":
                        c_[0] += 1
                    o.fdev[0] += (1.0 if a == "f" else 0.0) - (FPS2 if self.NEWFP else FPS)[k_][bb_]
                    o.fdev[1] += 1
                if a == "r":
                    cstate[s] = 2
                elif a == "c" and tc > 0 and cstate.get(s, 0) < 2:
                    cstate[s] = 1
            if st == 0:
                if a in "cr" and not (a == "c" and tc == 0):
                    vp.add(s)
                if a == "r":
                    pfr.add(s)
                    lv = "S" if amt >= 1000 else ("3" if raises >= 1 else "R")
                    if lv == "S":
                        o.sh += 1
                    if raises >= 1:
                        o.tb += 1
                    old = line.get(s, "C")
                    if "CR3S".index(lv) > "CR3S".index(old):
                        line[s] = lv
                if raises >= 1 and tc > 0:
                    if s in raised:
                        o.f3[0 if a == "f" else 1] += 1
                    elif raises == 1 and s not in faced_open:
                        faced_open.add(s)
                        o.fo["fcr".index(a)] += 1
                    if s not in tbo:
                        tbo.add(s)
                        o.tbo += 1
                if a == "r":
                    raised.add(s)
            else:
                if tc > 0:
                    if a in "fcr":
                        b = 0 if x < 0.4 else (1 if x < 0.9 else 2)
                        if a == "r":
                            b = 0 if tc / float(max(1, pot)) < 0.4 else (1 if tc / float(max(1, pot)) < 0.9 else 2)
                        o.pf[b]["fcr".index(a)] += 1
                elif a == "r":
                    o.bk[0] += 1
                elif a == "k":
                    o.bk[1] += 1
        for s in vp:
            self.opp[s].vp += 1
        for s in pfr:
            self.opp[s].pfr += 1
        for s, cards in (summary.get("shown") or {}).items():
            s = int(s)
            if s == self.seat or len(cards) != 2:
                continue
            c = _cls(CI[cards[0]], CI[cards[1]])
            d = self.opp[s].sd[line.get(s, "C")]
            d[0] += 1
            d[1] += PCT[c]

    def act(self, state):
        t0 = time.perf_counter()
        try:
            if state["street"] == "preflop":
                r = self.preflop(state)
            else:
                r = self.postflop(state)
        except Exception:
            r = None
        if r is None:
            r = {"action": "check"} if "check" in state["legal_actions"] else {"action": "fold"}
        try:
            r = self._legal(state, r)
        except Exception:
            r = {"action": "check"} if "check" in state["legal_actions"] else {"action": "fold"}
        dt = time.perf_counter() - t0
        self.spent += dt
        if dt > 0.0035:
            self.scale = max(0.5, self.scale * 0.75)
        elif dt > 0.0003 and dt < 0.0015 and self.scale < 1.0:
            self.scale = min(1.0, self.scale * 1.03)
        return r

    @staticmethod
    def _legal(st, r):
        legal = st["legal_actions"]
        a = r.get("action") if isinstance(r, dict) else None
        if a == "raise" or a == "all_in":
            if "raise" not in legal:
                return {"action": "call"} if "call" in legal else {"action": "check"}
            lo, hi = st["min_raise_to"], st["max_raise_to"]
            if a == "all_in":
                return {"action": "raise", "amount": int(hi)}
            try:
                amt = int(r.get("amount"))
            except Exception:
                amt = lo
            return {"action": "raise", "amount": int(max(lo, min(hi, amt)))}
        if a == "call":
            return {"action": "call"} if "call" in legal else {"action": "check"}
        if a == "fold" and "check" in legal:
            return {"action": "check"}
        if a == "check" and "check" not in legal:
            return {"action": "fold"}
        if a in ("check", "fold"):
            return {"action": a}
        return {"action": "check"} if "check" in legal else {"action": "fold"}

    def _raise(self, st, amt):
        legal = st["legal_actions"]
        if "raise" not in legal:
            return {"action": "call"} if "call" in legal else {"action": "check"}
        lo, hi = st["min_raise_to"], st["max_raise_to"]
        amt = int(amt)
        if amt >= hi * 0.8:
            amt = hi
        return {"action": "raise", "amount": max(lo, min(hi, amt))}

    def _passive(self, st):
        return {"action": "check"} if "check" in st["legal_actions"] else {"action": "fold"}

    def _preq(self, s, evs):
        q = 1.0
        vol = False
        for (t, stn, a, tc, pot, x, raises, amt) in evs:
            if t != s or stn != 0:
                continue
            if a == "r":
                vol = True
                if raises == 0:
                    qq = self.q_open(s)
                elif raises == 1:
                    qq = self.q_3bet(s)
                else:
                    qq = self.q_3bet(s) * 0.5
                if amt >= 1000:
                    qs = self.q_shove(s)
                    qq = min(qq, qs) if raises >= 1 else qs
                q = min(q, qq)
            elif a == "c" and tc > 0:
                vol = True
                v = min(1.0, self.vpip(s) * self.QS_CALL)
                if raises == 0:
                    qq = v
                elif raises == 1 and tc < 300:
                    qq = min(v, max(0.40, v * 0.7))
                elif tc < 600:
                    qq = min(v, max(0.16, v * 0.4))
                else:
                    qq = min(v, max(0.08, self.q_shove(s) * 2, v * 0.25))
                q = min(q, qq)
        return max(0.012, q)

    def preflop(self, st):
        me = st["seat"]
        n = len(st["stacks"])
        legal = st["legal_actions"]
        bb = st["big_blind"]
        h0, h1 = CI[st["hole_cards"][0]], CI[st["hole_cards"][1]]
        cls = _cls(h0, h1)
        p = PCT[cls]
        tc = st["to_call"]
        pot = st["pot"]
        bets = st["bets"]
        folded = st["folded"]
        stacks = st["stacks"]
        mystack = stacks[me]
        evs = parse(st["history"], n)
        raises = st["raises_this_street"]
        acted = set(e[0] for e in evs)
        behind = [i for i in range(n) if i != me and not folded[i] and i not in acted]
        live = [i for i in range(n) if i != me and not folded[i]]
        cur = max(bets)
        button = st["button"]
        myrank = (me - button - 1) % n
        rnd = self.rng.random

        if raises == 0:
            limpers = [e[0] for e in evs if e[2] == "c"]
            whale = any(self.vpip(i) > 0.5 for i in limpers)
            if tc == 0:
                if p < 0.10 or (whale and p < 0.28):
                    return self._raise(st, 4 * bb + bb * len(limpers))
                return {"action": "check"}
            nb = len(behind)
            thr = [0.5, 0.45, 0.42, 0.27, 0.20, 0.16, 0.13, 0.11, 0.10, 0.10][min(nb, 9)] * self.OPEN_SCALE
            fb = 1.0
            for i in behind:
                fb *= self.fold_open(i)
            adj = fb / (0.8 ** nb) if nb else 1.0
            thr *= max(0.7, min(1.6, adj ** 1.5))
            if limpers:
                thr *= 0.85
                if whale:
                    thr = max(thr, self.ISO_THR)
            thr = min(thr, 0.65)
            steal = False
            if self.STEAL and not limpers and 1 <= nb <= 3 and p >= thr:
                sz = 2.2 * bb
                if fb * pot - (1 - fb) * 0.6 * sz > self.STEAL_EDGE:
                    steal = True
            if steal:
                return self._raise(st, 2.2 * bb)
            if p < thr:
                size = 2.5 * bb + bb * len(limpers)
                if bets[me] > 0:
                    size += bb // 2
                if whale or any(self.vpip(i) > 0.5 for i in behind):
                    size += bb
                return self._raise(st, size)
            if limpers and tc <= bb and p < 0.45 and (cls[0] == cls[1] or cls.endswith("s")):
                return {"action": "call"}
            if bets[me] > 0 and tc <= bb // 2 and limpers and p < 0.6:
                return {"action": "call"}
            return {"action": "fold"}

        agg = None
        for e in evs:
            if e[2] == "r":
                agg = e[0]
        if agg is None or agg == me and tc == 0:
            return self._passive(st)
        q = self._preq(agg, evs)
        others = [i for i in live if i != agg and bets[i] >= cur * 0.99]
        for i in others:
            q = min(q, max(self._preq(i, evs), q * 0.6))
        eq = eqr(cls, q) - 0.04 * len(others)
        odds = tc / float(pot + tc)
        ip = myrank > (agg - button - 1) % n
        rf = 0.70 + 0.22 * (1 - p) - (0.0 if ip else 0.05)
        allin_spot = tc >= 0.35 * (mystack + bets[me]) or stacks[agg] == 0 or cur >= 800

        if allin_spot:
            if eq >= 0.60 and "raise" in legal and stacks[agg] > 0:
                return {"action": "all_in"}
            m = self.SO_M if q >= self.SO_QT else self.SO_M_TIGHT
            if eq >= odds + m and (eq >= self.SO_MIN_EQ or p < 0.04):
                return {"action": "call"}
            return {"action": "fold"}

        if raises == 1:
            dead = pot - cur
            if p < max(0.028, q * self.TB_FRAC) or eq >= 0.62:
                mult = 3.0 if ip else 3.6
                if self.rho(agg) < 0.5:
                    mult += 1.0
                return self._raise(st, cur * mult + dead * 0.5)
            if self.fold_3bet(agg) > 0.68 and p < q * 0.5 and rnd() < 0.4 and len(others) == 0:
                return self._raise(st, cur * (3.0 if ip else 3.6))
            closing = len(behind) == 0
            if tc <= 0.12 * 2000 and eq * rf >= odds + 0.02 and (closing or eq >= self.CALL_EQ + 0.015 * len(behind)):
                return {"action": "call"}
            if self.TBB_F and len(others) == 0 and "raise" in legal and cur <= 4 * bb:
                oa = self.opp[agg]
                f3 = self.fold_3bet_o(agg)
                if f3 >= self.TBB_F and sum(oa.f3o) >= self.TBB_N and rnd() < self.TBB_P:
                    to = cur * (self.TBB_IP if ip else self.TBB_OOP) + dead * 0.5
                    F = f3 * (0.96 ** len(behind))
                    if F * pot - (1 - F) * (to - bets[me]) * 0.8 > self.TBB_EDGE:
                        return self._raise(st, to)
            return {"action": "fold"}

        if eq >= 0.57:
            to = cur * 2.3
            if to >= 0.35 * 2000:
                return {"action": "all_in"} if "raise" in legal else {"action": "call"}
            return self._raise(st, to)
        if tc <= 0.16 * 2000 and eq * rf >= odds + 0.03:
            return {"action": "call"}
        if self.FBB_F and raises == 2 and len(others) == 0 and "raise" in legal and bets[me] > bb and cur <= 16 * bb \
                and any(e[0] == me and e[2] == "r" for e in evs):
            oa = self.opp[agg]
            f4 = self.fold_4bet(agg)
            if f4 >= self.FBB_F and sum(oa.f4) >= self.FBB_N and rnd() < self.FBB_P:
                to = cur * self.FBB_X
                if f4 * pot - (1 - f4) * (to - bets[me]) > 20:
                    return self._raise(st, to)
        return {"action": "fold"}

    def _pool(self, s, evs, dead, board, street, K):
        q = self._preq(s, evs)
        M = max(8, int(q * 1326))
        rnd = self.rng.random
        cands = []
        if M <= K:
            for i in range(M):
                a, b = COMBOS[i]
                if a not in dead and b not in dead:
                    cands.append((a, b))
        else:
            tries = 0
            while len(cands) < K and tries < K * 3:
                tries += 1
                a, b = COMBOS[int(rnd() * M)]
                if a not in dead and b not in dead:
                    cands.append((a, b))
        if len(cands) < 2:
            return cands or [(c, d) for c in range(52) for d in range(c + 1, 52)
                             if c not in dead and d not in dead][:20]
        agg_keep = 1.0
        call_cut = 0.0
        rho = self.rho(s)
        any_act = False
        for (t, stn, a, tc, pot, x, raises, amt) in evs:
            if t != s or stn == 0:
                continue
            if a == "r":
                any_act = True
                if tc > 0:
                    af = self.agg_raise(s) * (self.RAISE_AF if raises <= 1 else self.RAISE_AF * 0.5)
                else:
                    af = self.agg_bet(s)
                if x < 0.4:
                    af *= 1.25
                elif x > 2.0:
                    af *= 0.5
                elif x > 0.9:
                    af *= self.BIGBET_AF
                af = max(0.04, min(1.0, af))
                agg_keep = min(agg_keep, af) * (0.85 if agg_keep < 1.0 else 1.0)
            elif a == "c" and tc > 0:
                any_act = True
                f = self.fold_p(s, x)
                call_cut = 1 - (1 - call_cut) * (1 - f)
        if not any_act:
            return cands
        if street < 3 and self.DRAW_RANK:
            bsu = [0, 0, 0, 0]
            bm = 0
            for c in board:
                bsu[c & 3] += 1
                bm |= 1 << (c >> 2)
            vals = []
            for a, b in cands:
                v = ev(board + [a, b])
                if v < (2 << 20):
                    fd = (bsu[a & 3] + 1 + (b & 3 == a & 3) >= 4) or (bsu[b & 3] + 1 >= 4)
                    m = bm | (1 << (a >> 2)) | (1 << (b >> 2))
                    m = (m << 1) | (m >> 12 & 1)
                    sd = False
                    for lo in range(0, 11):
                        if (m >> lo) & 15 == 15 and ((m ^ (bm << 1 | (bm >> 12 & 1))) >> lo) & 15:
                            sd = True
                            break
                    if fd and sd:
                        v = max(v, 2 << 20)
                    elif fd:
                        v = max(v, (1 << 20) | (8 << 16))
                    elif sd:
                        v = max(v, (1 << 20) | (4 << 16))
                vals.append((v, a, b))
            vals.sort(reverse=True)
        else:
            vals = sorted(((ev(board + [a, b]), a, b) for a, b in cands), reverse=True)
        m = len(vals)
        beta0 = (0.0, 0.26, 0.20, 0.13)[street]
        beta0 = min(1.0, beta0 / (1 - beta0) * agg_keep / max(0.02, 1 - agg_keep))
        beta = beta0 + (1 - rho) * (1 - beta0) * 0.9
        cbeta = self.CBETA + (1 - rho) * (1 - self.CBETA)
        out = []
        topn = agg_keep * m
        cutn = (1 - call_cut) * m
        for idx, (v, a, b) in enumerate(vals):
            w = 1.0
            if idx >= topn:
                w *= beta
            if idx >= cutn:
                w *= cbeta
            if w >= 1.0 or rnd() < w:
                out.append((a, b))
        if len(out) < 3:
            out = [(a, b) for v, a, b in vals[:3]]
        return out

    def _equity(self, hero, board, pools, N):
        rnd = self.rng.random
        need = 5 - len(board)
        dead = set(hero)
        dead.update(board)
        deck = [c for c in range(52) if c not in dead]
        nd = len(deck)
        hk = RK[hero[0]] + RK[hero[1]]
        hs = SK[hero[0]] + SK[hero[1]]
        for c in board:
            hk += RK[c]
            hs += SK[c]
        bk = hk - RK[hero[0]] - RK[hero[1]]
        bs = hs - SK[hero[0]] - SK[hero[1]]
        get = HR.get
        win = 0.0
        tot = 0
        single = len(pools) == 1
        if need == 0 and single:
            hv = ev(board + list(hero))
            for a, b in pools[0]:
                ov = ev(board + [a, b])
                tot += 1
                if hv > ov:
                    win += 1
                elif hv == ov:
                    win += 0.5
            return win / tot if tot else 0.5
        for _ in range(N):
            used = set()
            ok = True
            opp = []
            for pl in pools:
                a, b = pl[int(rnd() * len(pl))]
                if a in used or b in used:
                    for _t in range(6):
                        a, b = pl[int(rnd() * len(pl))]
                        if a not in used and b not in used:
                            break
                    else:
                        ok = False
                        break
                used.add(a)
                used.add(b)
                opp.append((a, b))
            if not ok:
                continue
            ek = 0
            es = 0
            extra = []
            k = need
            while k:
                c = deck[int(rnd() * nd)]
                if c in used:
                    continue
                used.add(c)
                extra.append(c)
                ek += RK[c]
                es += SK[c]
                k -= 1
            full = None
            key = hk + ek
            hv = get(key)
            if hv is None:
                full = board + extra
                hv = HR[key] = _slow(full + list(hero))
            fs = FS[hs + es]
            if fs >= 0:
                m = 0
                for c in board:
                    if c & 3 == fs:
                        m |= 1 << (c >> 2)
                for c in extra:
                    if c & 3 == fs:
                        m |= 1 << (c >> 2)
                for c in hero:
                    if c & 3 == fs:
                        m |= 1 << (c >> 2)
                f = FL[m]
                if f > hv:
                    hv = f
            res = 1.0
            ties = 1
            for a, b in opp:
                key = bk + ek + RK[a] + RK[b]
                ov = get(key)
                if ov is None:
                    if full is None:
                        full = board + extra
                    ov = HR[key] = _slow(full + [a, b])
                fs = FS[bs + es + SK[a] + SK[b]]
                if fs >= 0:
                    m = 0
                    for c in board:
                        if c & 3 == fs:
                            m |= 1 << (c >> 2)
                    for c in extra:
                        if c & 3 == fs:
                            m |= 1 << (c >> 2)
                    if a & 3 == fs:
                        m |= 1 << (a >> 2)
                    if b & 3 == fs:
                        m |= 1 << (b >> 2)
                    f = FL[m]
                    if f > ov:
                        ov = f
                if ov > hv:
                    res = 0.0
                    break
                if ov == hv:
                    ties += 1
            tot += 1
            if res:
                win += 1.0 / ties
        if tot < 12:
            if single:
                return win / tot if tot else 0.5
            return min(self._equity(hero, board, [pl], max(40, N // len(pools))) for pl in pools) * 0.9
        return win / tot

    def postflop(self, st):
        me = st["seat"]
        n = len(st["stacks"])
        legal = st["legal_actions"]
        street = SI[st["street"]]
        hero = (CI[st["hole_cards"][0]], CI[st["hole_cards"][1]])
        board = [CI[c] for c in st["board"]]
        tc = st["to_call"]
        pot = max(1, st["pot"])
        bets = st["bets"]
        folded = st["folded"]
        stacks = st["stacks"]
        mystack = stacks[me]
        evs = parse(st["history"], n)
        opps = [i for i in range(n) if i != me and not folded[i]]
        if not opps:
            return self._passive(st)
        rnd = self.rng.random

        left_hands = max(1, self.nhands - self.hands)
        budget = (self.bank * 0.55 - self.spent) / left_hands
        N = 300 if len(opps) == 1 else 220
        K = 110
        if budget < 0.005:
            N, K = 120, 50
        if budget < 0.002:
            N, K = 40, 24
        sc = self.scale * self.NSCALE
        if sc != 1.0:
            N = max(30, int(N * sc))
            K = max(24, int(K * min(sc, 1.5)))

        dead = set(hero)
        dead.update(board)
        pools = [self._pool(s, evs, dead, board, street, K) for s in opps]
        E = self._equity(hero, board, pools, N)

        active = [i for i in opps if stacks[i] > 0]
        cst, pfr_seat = self.hand_ctx(evs)
        fm = self.FOLD_MODEL
        sticky = {}
        for (t, stn, a, tc_, pot_, x_, r_, amt_) in evs:
            if stn and t != me:
                if a == "c" and tc_ > 0:
                    sticky[t] = sticky.get(t, 1.0) * self.STICKY_C
                elif a == "r":
                    sticky[t] = sticky.get(t, 1.0) * self.STICKY_R
        rho = sum(self.rho(i) for i in opps) / len(opps)
        nopp = len(opps)

        def ec_of(F1):
            e1 = max(0.0, (E - F1) / (1 - F1)) if F1 < 0.999 else 0.0
            return rho * e1 + (1 - rho) * E

        if tc == 0:
            ev_check = E * pot * (self.CHK_R if street < 3 else 1.0)
            best = None
            best_ev = ev_check + self.BET_EDGE * pot
            if "raise" in legal and active:
                sizes = [0.33, 0.6, 1.0]
                if rho < 0.6 or mystack <= 2.5 * pot:
                    sizes += [1.8, 4.0, 100.0]
                seen = set()
                for x in sizes:
                    b = min(mystack, max(st["min_raise_to"] - bets[me], int(x * pot)))
                    b = max(1, min(b, st["max_raise_to"] - bets[me]))
                    if b in seen:
                        continue
                    seen.add(b)
                    xr = b / float(pot)
                    F = 1.0
                    fs = 0.0
                    if E < 0.5 and xr > self.BLUFF_MAXX:
                        continue
                    if xr > 1.3 and E < self.OVERBET_E:
                        continue
                    for i in active:
                        if fm:
                            f = self.fold_s(i, xr, cst.get(i, 0), i == pfr_seat, street)
                        else:
                            f = self.fold_p(i, xr) * sticky.get(i, 1.0)
                        F *= f
                        fs += f
                    if len(active) < nopp:
                        F = 0.0
                    f1 = fs / len(active)
                    Ec = ec_of(f1)
                    if b >= 0.4 * mystack and b >= 400 and Ec < self.COMMIT_EC:
                        continue
                    val = F * pot + (1 - F) * (Ec * (pot + 2 * b) - b)
                    if E < 0.5:
                        if nopp >= 3:
                            continue
                        val -= self.BLUFF_PEN * pot + self.BLUFF_PEN_B * b
                    if val > best_ev:
                        best_ev = val
                        best = b
            if best is not None:
                return self._raise(st, bets[me] + best)
            return {"action": "check"}

        odds = tc / float(pot + tc)
        cur = max(bets)
        bettor = None
        for e in evs:
            if e[2] == "r" and e[1] == street:
                bettor = e[0]
        behind_me = 0
        for i in active:
            if bets[i] < cur:
                behind_me += 1
        margin = self.RIVER_MARGIN if street == 3 else self.CALL_MARGIN
        margin += 0.03 * behind_me
        if tc >= self.BIGCALL_T and (rho > 0.6 or self.BIGCALL_ANY):
            margin += self.BIGCALL_M
        if self.PAIR_M and tc >= self.PAIR_T and rho > 0.5 and (ev(board + list(hero)) >> 20) <= 1:
            margin += self.PAIR_M
        ev_call = (E - margin) * (pot + tc) - tc
        best_act = "fold"
        best_ev = 0.0
        if ev_call > 0:
            best_act = "call"
            best_ev = E * (pot + tc) - tc
        if "raise" in legal and E >= self.RAISE_E and active:
            lo = st["min_raise_to"]
            hi = st["max_raise_to"]
            cands = [cur + 0.75 * (pot + tc), hi]
            for to in cands:
                to = int(max(lo, min(hi, to)))
                add = to - bets[me]
                if add >= 600 and E < self.JAM_E:
                    continue
                xr = (to - cur) / float(pot + tc)
                F = 1.0
                fs = 0.0
                for i in active:
                    if fm:
                        f = self.fold_s(i, xr, 2 if i == bettor else cst.get(i, 0), False, street)
                    else:
                        f = self.fold_p(i, xr) * sticky.get(i, 1.0)
                    F *= f
                    fs += f
                if len(active) < nopp:
                    F = 0.0
                Ec = ec_of(fs / len(active))
                if add >= 0.4 * mystack and add >= 400 and Ec < self.COMMIT_EC:
                    continue
                val = F * pot + (1 - F) * (Ec * (pot + 2 * add - tc) - add)
                if val > best_ev + 0.04 * pot:
                    best_ev = val
                    best_act = ("raise", to)
        if self.BR_F and not isinstance(best_act, tuple) and (best_act == "fold" or E < 0.5) and "raise" in legal \
                and nopp == 1 and len(active) == 1 and bettor == active[0] and E < self.RAISE_E:
            ob = self.opp[bettor]
            if sum(ob.fr) >= self.BR_N:
                lo = st["min_raise_to"]
                hi = st["max_raise_to"]
                to = int(max(lo, min(hi, cur + self.BR_X * (pot + tc))))
                add = to - bets[me]
                xr = (to - cur) / float(pot + tc)
                f = (ob.fr[0] + self.fold_s(bettor, xr, 2, False, street) * self.BR_PW) / (sum(ob.fr) + self.BR_PW)
                if f >= self.BR_F and add <= 0.5 * mystack:
                    Ec = ec_of(f)
                    val = f * pot + (1 - f) * (Ec * (pot + 2 * add - tc) - add)
                    if val > best_ev + self.BR_EDGE * pot:
                        return self._raise(st, to)
        if best_act == "fold":
            return {"action": "fold"}
        if best_act == "call":
            return {"action": "call"}
        return self._raise(st, best_act[1])
