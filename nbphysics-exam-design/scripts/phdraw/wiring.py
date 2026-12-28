"""实物连线图（wiring）：写出器材和“谁接谁”，程序画器材、走线，并按连线解电路，核对接法、正负极、量程。"""
import itertools, math, re
import numpy as np
import matplotlib.pyplot as plt
from . import guard
from .common import Canvas, text_size, num

G1, G2, G3 = "#f4f4f4", "#dcdcdc", "#a8a8a8"
CELL = (112, 92)            # “位”一格的大小（磅）
norm = lambda t: str(t).replace("-", "−").replace("＋", "+").replace("_", "").strip()


class Ink(Canvas):
    """器材内的细线要盖在底色之上。"""
    def line(c, xs, ys, **k): k.setdefault("zorder", 4); super().line(xs, ys, **k)


class Dev:
    """一件器材：外框、接线柱（位置、出线方向）、内部电路。"""
    def __init__(d, e, x, y): d.e, d.x, d.y, d.T, d.box, d.name = e, x, y, {}, None, e["名"]

    def term(d, k, x, y, u): d.T[k] = (d.x + x, d.y + y, u)

    def post(d, cv, k, r=2.1): x, y, _ = d.T[k]; cv.circ((x, y), r, fc="white", lw=.9, zorder=6)


def battery(cv, d):
    n = int(d.e.get("节", 2)); L = 26 * n; x, y = d.x, d.y; f = -1 if d.e.get("翻转") else 1; w = L / 2 + 15; cv.poly([(x - w, y - 8), (x + w, y - 8), (x + w, y + 8), (x - w, y + 8)], fc=G1, lw=1)
    for i in range(n):
        a = x - L / 2 + 26 * i; b = a if f > 0 else a + 26; cv.poly([(a + 1.5, y - 5), (a + 23, y - 5), (a + 23, y + 5), (a + 1.5, y + 5)] if f > 0 else [(a + 3, y - 5), (a + 24.5, y - 5), (a + 24.5, y + 5), (a + 3, y + 5)], fc=G2, lw=.8); c = a + 23 if f > 0 else a + 1.4; cv.poly([(c, y - 1.8), (c + 1.6, y - 1.8), (c + 1.6, y + 1.8), (c, y + 1.8)], fc=G3, lw=.6)
        s = a + (15 if f > 0 else 10); cv.poly([(s, y - 5), (s + 2, y - 5), (s + 2, y + 5), (s, y + 5)], fc=G3, lw=0)
    d.term("+", f * w, 0, (f, 0)); d.term("−", -f * w, 0, (-f, 0)); d.box = (x - w, y - 8, x + w, y + 8)
    for k in "+−": cv.text(d.T[k][0] - 8 * d.T[k][2][0], y, k, 10, fixed=True, over=True)


def switch(cv, d):
    x, y = d.x, d.y; cv.poly([(x - 25, y - 6), (x + 25, y - 6), (x + 29, y), (x - 21, y)], fc=G1, lw=.9); cv.poly([(x - 25, y - 9), (x + 25, y - 9), (x + 25, y - 6), (x - 25, y - 6)], fc=G2, lw=.9)
    on = d.e.get("状态", "断") == "合"; p = (x - 12, y + 3); q = (x + 15, y + 4) if on else (x + 11, y + 19); cv.line([p[0], q[0]], [p[1], q[1]], lw=2.4); cv.line([q[0], q[0] + (5 if on else 4)], [q[1], q[1] + (0 if on else 3.3)], lw=3.6, color="#555555")
    for a in (-12, 13): cv.line([x + a] * 2, [y - 3, y + 4], lw=1.6)
    d.term("左", -23, -3, (-1, 0)); d.term("右", 25, -3, (1, 0)); d.box = (x - 25, y - 9, x + 29, y + 12)


def rheostat(cv, d):
    x, y = d.x, d.y; s = float(d.e.get("滑片", .5)); a, b = x - 32, x + 32
    if not 0 <= s <= 1: raise ValueError(f"“{d.name}”的滑片写 0（最左）到 1（最右）之间的数")
    for q in (a - 5, b + 5): cv.poly([(q - 3.5, y - 13), (q + 3.5, y - 13), (q + 2.2, y + 18), (q - 2.2, y + 18)], fc=G2, lw=.9)
    cv.poly([(a, y - 6.5), (b, y - 6.5), (b, y + 6.5), (a, y + 6.5)], fc=G2, lw=1)
    for t in np.arange(a + 2.6, b - 1, 2.6): cv.line([t, t], [y - 6.5, y + 6.5], lw=.45, deco=True)
    cv.line([a - 10, b + 10], [y + 16, y + 16], lw=2.2, color="#444444"); c = a + 4 + (b - a - 8) * s; cv.poly([(c - 4.5, y + 12.5), (c + 4.5, y + 12.5), (c + 4.5, y + 20), (c - 4.5, y + 20)], fc="white", lw=1, zorder=6); cv.poly([(c - 2, y + 12.5), (c + 2, y + 12.5), (c, y + 6.6)], fc="k", lw=.6, zorder=6); cv.line([c, c], [y + 20, y + 23], lw=2.6)
    d.term("左下", -41, -8, (-1, -.4)); d.term("右下", 41, -8, (1, -.4)); d.term("左上", -44, 16, (-1, .4)); d.term("右上", 44, 16, (1, .4)); d.box = (a - 9, y - 13, b + 9, y + 23)


RNG = {"电流表": (["0.6", "3"], "A"), "电压表": (["3", "15"], "V"), "灵敏电流计": (["G0", "G1"], "G"), "毫安表": (["10"], "mA"), "微安表": (["100"], "μA")}


def meter(cv, d):
    k = d.e["件"]; rs, sym = RNG[k]; rs = [norm(r) for r in d.e.get("量程", rs)]; sym = d.e.get("符号", sym); x, y = d.x, d.y; w, h = 27, 28
    cv.poly([(x - w, y - h), (x + w, y - h), (x + w, y + h), (x - w, y + h)], fc=G1, lw=1.1); cv.poly([(x - w + 4, y - 3), (x + w - 4, y - 3), (x + w - 4, y + h - 4), (x - w + 4, y + h - 4)], fc="white", lw=.8)
    c, r = (x, y - 1), 19; mid0 = k == "灵敏电流计"; f = d.e.get("指针", .5 if mid0 else 0); T = np.linspace(142, 38, 11); d.dial = (c, r)
    cv.arc(c, r, 38, 142, lw=.7)
    for i, t in enumerate(np.radians(T)): cv.line([c[0] + r * math.cos(t), c[0] + (r + (3.4 if i % 5 == 0 else 2)) * math.cos(t)], [c[1] + r * math.sin(t), c[1] + (r + (3.4 if i % 5 == 0 else 2)) * math.sin(t)], lw=.5, deco=True)
    t = math.radians(142 - 104 * min(1.05, max(-.05, f))); cv.line([c[0] + 3 * math.cos(t), c[0] + 18.2 * math.cos(t)], [c[1] + 3 * math.sin(t), c[1] + 18.2 * math.sin(t)], lw=1.0, deco=True); cv.text(x + (0 if abs(f - .5) > .2 else 10), y + 6, "\\raw" + sym, 9, fixed=True, over=True)
    P = (["−"] + rs) if not d.e.get("负极在右") else rs + ["−"]; X = np.linspace(-w + 8, w - 8, len(P))
    for q, a in zip(P, X): d.term(q, a, -h + 7, (a / 60, -1)); cv.text(x + a, y - h + 16.5, "\\raw" + q, 7.5, fixed=True, over=True)
    d.box = (x - w, y - h, x + w, y + h)


def multimeter(cv, d):
    x, y = d.x, d.y; w, h = 25, 40; cv.poly([(x - w, y - h), (x + w, y - h), (x + w, y + h), (x - w, y + h)], fc=G1, lw=1.1); cv.poly([(x - w + 4, y + 8), (x + w - 4, y + 8), (x + w - 4, y + h - 4), (x - w + 4, y + h - 4)], fc="white", lw=.8); c = (x, y + 9)
    cv.arc(c, 17, 38, 142, lw=.7); f = d.e.get("指针", 0); t = math.radians(142 - 104 * f); cv.line([c[0] + 3 * math.cos(t), c[0] + 19 * math.cos(t)], [c[1] + 3 * math.sin(t), c[1] + 19 * math.sin(t)], lw=1, deco=True)
    cv.circ((x, y - 10), 10, fc="white", lw=.9)
    for t in range(0, 360, 30): cv.line([x + 10 * math.cos(math.radians(t)), x + 12.5 * math.cos(math.radians(t))], [y - 10 + 10 * math.sin(math.radians(t)), y - 10 + 12.5 * math.sin(math.radians(t))], lw=.5, deco=True)
    q = math.radians(d.e.get("旋钮角", 120)); cv.line([x, x + 8 * math.cos(q)], [y - 10, y - 10 + 8 * math.sin(q)], lw=2)
    s = -1 if d.e.get("红在左") else 1; d.term("红", s * 14, -h + 6, (s * .3, -1)); d.term("黑", -s * 14, -h + 6, (-s * .3, -1))
    for k in "红黑": cv.text(d.T[k][0], d.T[k][1] + 8, k, 7.5, fixed=True, over=True)
    d.box = (x - w, y - h, x + w, y + h)


def resistor(cv, d):
    x, y = d.x, d.y; cv.poly([(x - 27, y - 11), (x + 27, y - 11), (x + 27, y - 7), (x - 27, y - 7)], fc=G2, lw=.9); cv.poly([(x - 15, y - 4), (x + 15, y - 4), (x + 15, y + 5), (x - 15, y + 5)], fc="white", lw=1)
    for s in (-1, 1): cv.line([x + s * 15, x + s * 22, x + s * 22], [y, y, y - 7], lw=1)
    d.term("左", -22, -3, (-1, 0)); d.term("右", 22, -3, (1, 0)); d.box = (x - 27, y - 11, x + 27, y + 5)


def wire_sample(cv, d):
    x, y = d.x, d.y; L = 40; cv.poly([(x - L - 6, y - 9), (x + L + 6, y - 9), (x + L + 6, y - 5), (x - L - 6, y - 5)], fc=G2, lw=.9); cv.line([x - L, x + L], [y, y], lw=1.4)
    for s in (-1, 1): cv.poly([(x + s * L - 2.5, y - 5), (x + s * L + 2.5, y - 5), (x + s * L + 2.5, y + 3), (x + s * L - 2.5, y + 3)], fc=G3, lw=.8)
    d.term("左", -L, 2, (-1, .5)); d.term("右", L, 2, (1, .5)); d.box = (x - L - 6, y - 9, x + L + 6, y + 3)


def resbox(cv, d):
    x, y = d.x, d.y; v = str(d.e.get("示数", "")); n = max(4, len(re.sub(r"\D", "", v))); w = 9 * n / 2 + 13; cv.poly([(x - w, y - 17), (x + w, y - 17), (x + w, y + 17), (x - w, y + 17)], fc=G1, lw=1.1); D = re.sub(r"\D", "", v).rjust(n, "0") if v else ""
    for i in range(n):
        c = (x - 9 * (n - 1) / 2 + 9 * i, y - 1); cv.circ(c, 3.7, fc="white", lw=.7); t = math.radians(90 - 36 * (int(D[i]) if D else 0)); cv.line([c[0], c[0] + 3.5 * math.cos(t)], [c[1], c[1] + 3.5 * math.sin(t)], lw=1, deco=True)
        if D: cv.text(c[0], y + 9, D[i], 7.5, fixed=True, over=True)
    if D and "." in v: k = len(D) - len(v.split(".")[1]); cv.dot((x - 9 * (n - 1) / 2 + 9 * (k - .5), y + 6.4), .5)
    d.term("左", -w + 5, -12, (-.8, -1)); d.term("右", w - 5, -12, (.8, -1)); d.box = (x - w, y - 17, x + w, y + 17)


def lamp(cv, d):
    x, y = d.x, d.y; cv.poly([(x - 20, y - 13), (x + 20, y - 13), (x + 20, y - 8), (x - 20, y - 8)], fc=G2, lw=.9); cv.poly([(x - 5, y - 8), (x + 5, y - 8), (x + 5, y), (x - 5, y)], fc=G3, lw=.9); cv.circ((x, y + 9), 9.5, fc="white", lw=1); cv.line([x - 2.5, x - 3.5, x, x + 3.5, x + 2.5], [y + .5, y + 9, y + 12, y + 9, y + .5], lw=.7, deco=True)
    d.term("左", -15, -7, (-1, .2)); d.term("右", 15, -7, (1, .2)); d.box = (x - 20, y - 13, x + 20, y + 19)


def block(cv, d):
    t = d.e.get("文字", d.e["件"]); w, h = text_size(t, 9.5); a, b = max(20, w / 2 + 7), max(11, h / 2 + 5); x, y = d.x, d.y; cv.poly([(x - a, y - b), (x + a, y - b), (x + a, y + b), (x - a, y + b)], fc=G1, lw=1); cv.text(x, y, t, 9.5, fixed=True); d.term("左", -a, 0, (-1, 0)); d.term("右", a, 0, (1, 0)); d.box = (x - a, y - b, x + a, y + b)


PARTS = {"电池盒": battery, "开关": switch, "滑动变阻器": rheostat, "电流表": meter, "电压表": meter, "灵敏电流计": meter, "毫安表": meter, "微安表": meter, "多用电表": multimeter, "定值电阻": resistor, "待测电阻": resistor, "金属丝": wire_sample,
         "电阻箱": resbox, "灯泡": lamp, "热敏电阻": block, "电容器": block, "二极管": block, "传感器": block, "用电器": block}
ALIAS = {"左下": ["A", "a"], "右下": ["B", "b"], "左上": ["C", "c"], "右上": ["D", "d"]}


# ---------------------------------------------------------------- 走线
def bez(p, a, b, q, n=36): t = np.linspace(0, 1, n)[:, None]; return (1 - t) ** 3 * p + 3 * t * (1 - t) ** 2 * a + 3 * t * t * (1 - t) * b + t ** 3 * q


def crosses(P, Q):
    """两条折线的交点数。"""
    a, b, c, d = P[:-1, None], P[1:, None], Q[None, :-1], Q[None, 1:]; X = lambda u, v: u[..., 0] * v[..., 1] - u[..., 1] * v[..., 0]; return int(np.sum((X(b - a, c - a) * X(b - a, d - a) < 0) & (X(d - c, a - c) * X(d - c, b - c) < 0)))


def route(p, q, up, uq, boxes, done):
    """在一批贝塞尔曲线里挑代价最小的：不穿器材 > 少交叉 > 短而顺。"""
    p, q = np.array(p), np.array(q); D = np.hypot(*(q - p)); best = None; rot = lambda u, a: np.array([u[0] * math.cos(a) - u[1] * math.sin(a), u[0] * math.sin(a) + u[1] * math.cos(a)]); up, uq = (np.array(u, float) / np.hypot(*u) for u in (up, uq))
    for la, lb in itertools.product((.25, .5, .85, 1.3), repeat=2):
        for a, b in itertools.product((0, .6, -.6, 1.2, -1.2), repeat=2):
            C = bez(p, p + rot(up, a) * max(14, la * D), q + rot(uq, b) * max(14, lb * D), q); cost = np.hypot(*np.diff(C, axis=0).T).sum() / 40 + .25 * (abs(a) + abs(b))
            for x0, y0, x1, y1 in boxes: cost += 8 * np.sum((C[2:-2, 0] > x0 - 2) & (C[2:-2, 0] < x1 + 2) & (C[2:-2, 1] > y0 - 2) & (C[2:-2, 1] < y1 + 2))
            if best is None or cost < best[0]:
                cost += 6 * sum(crosses(C, Q) for Q in done)
                if best is None or cost < best[0]: best = (cost, C, a, b, la, lb)
    _, _, a, b, la, lb = best; return bez(p, p + rot(up, a) * max(14, la * D), q + rot(uq, b) * max(14, lb * D), q, 120)


# ---------------------------------------------------------------- 解电路
RIN = {"0.6": .125, "3A": .025, "3": 3000., "15": 15000.}


def solve(devs, links, slider=None):
    """节点电压法。返回 {电表: 读数}, 各接线柱电势, 电源电流。开关一律按闭合算。"""
    par = {}
    def find(a):
        par.setdefault(a, a)
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for a, b in links: par[find(a)] = find(b)
    R, E, M = [], [], []
    for d in devs:
        k, e, T = d.e["件"], d.e, lambda t, d=d: find((d.name, t))
        if k == "电池盒": n = int(e.get("节", 2)); E.append((T("+"), T("−"), float(e.get("电动势", 1.5 * n)), float(e.get("内阻", .5 * n)), d.name))
        elif k == "开关": R.append((T("左"), T("右"), 1e-6, d.name))
        elif k == "滑动变阻器": s = (slider or {}).get(d.name, float(e.get("滑片", .5))); r = float(e.get("阻值", 20)); par[find((d.name, "右上"))] = find((d.name, "左上")); R += [(T("左下"), T("左上"), max(1e-4, s * r), d.name), (T("左上"), T("右下"), max(1e-4, (1 - s) * r), d.name)]
        elif k in RNG:
            used = [t for t in d.T if t != "−" and any((d.name, t) in l for l in links)]
            if len(used) > 1: guard.issue(f"“{d.name}”的 {'、'.join(used)} 两个量程接线柱同时接了线")
            if used:
                t = used[0]; r = e.get("内阻"); r = float(r) if r is not None else RIN.get(t + ("A" if k == "电流表" and t == "3" else ""), 3000. if k == "电压表" else 50. if k in ("毫安表", "微安表") else 100.); R.append((T(t), T("−"), r, d.name)); M.append((d, t, r))
        elif k == "多用电表":
            r = e.get("内阻"); r = float(r) if r is not None else 50.; R.append((T("红"), T("黑"), r, d.name)); M.append((d, "红", r))
        elif k == "电容器": pass
        else: R.append((T("左"), T("右"), float(e.get("阻值", 10)), d.name))
    N = sorted({find(x) for a in R for x in a[:2]} | {find(x) for a in E for x in a[:2]}, key=str); ix = {n: i for i, n in enumerate(N)}; A, B = np.zeros((len(N), len(N))), np.zeros(len(N))
    for a, b, r, _ in R:
        a, b = ix[find(a)], ix[find(b)]; g = 1 / r; A[a, a] += g; A[b, b] += g; A[a, b] -= g; A[b, a] -= g
    for a, b, u, r, _ in E: a, b = ix[find(a)], ix[find(b)]; g = 1 / r; A[a, a] += g; A[b, b] += g; A[a, b] -= g; A[b, a] -= g; B[a] += u * g; B[b] -= u * g
    V = np.linalg.lstsq(A + 1e-12 * np.eye(len(N)), B, rcond=None)[0]; pot = lambda t: V[ix[find(t)]] if find(t) in ix else None; out = {}
    for d, t, r in M: u = pot((d.name, t)) - pot((d.name, "黑" if t == "红" else "−")); out[d.name] = (u, u / r, t)
    I = [(u - (pot((n, "+")) - pot((n, "−")))) / r for a, b, u, r, n in E]; short = [n for a, b, u, r, n in E if find(a) == find(b)]
    return out, pot, I, short, find


def judge(devs, links, info, tag="", strict=True, given=False):
    """把解出的电路翻译成“接法”，不对的报出来。strict=False 时（有悬空线）只作说明。"""
    out, pot, I, short, find = solve(devs, links); say = guard.issue if strict else guard.note; res = {}
    if short: say(f"{tag}电源“{short[0]}”被导线短路"); return
    if I and abs(I[0]) < 1e-5 * (1 if any(d.e["件"] in ("微安表",) for d in devs) else 1): say(f"{tag}合上开关后电源没有输出电流，回路没有接通")
    for d in devs:
        k = d.e["件"]
        if k in RNG or k == "多用电表":
            if d.name not in out: say(f"{tag}“{d.name}”没有接入电路"); continue
            u, i, t = out[d.name]; v = u if k == "电压表" else i; un = {"电压表": "V", "电流表": "A"}.get(k, "mA" if k != "微安表" else "μA"); x = v * {"mA": 1e3, "μA": 1e6}.get(un, 1); x = 0. if abs(x) < 1e-9 else x; res[d.name] = f"{x:.3g} {un}"
            if v < -1e-9 and k != "灵敏电流计": say(f"{tag}“{d.name}”正负接线柱接反（电流从“{'黑表笔' if t == '红' else '−'}”端流入）")
            m = re.match(r"[\d.]+", t)
            if m and abs(x) > float(m[0]) * 1.001: (say if given else guard.note)(f"{tag}“{d.name}”按现有数值读数约 {x:.3g} {un}，超过量程 {m[0]} {un}")
            if k == "电压表" and abs(v) < 1e-6 and I and abs(I[0]) > 1e-6: say(f"{tag}“{d.name}”两端被短接，示数为零")
        elif k == "滑动变阻器":
            use = [t for t in ("左下", "右下", "左上", "右上") if any((d.name, t) in l for l in links)]; up = "左上" in use or "右上" in use; lo = [t for t in ("左下", "右下") if t in use]; n = {find((d.name, t)) for t in use}
            if not use: say(f"{tag}“{d.name}”没有接入电路"); continue
            if up and len(lo) == 2 and len(n) == 3: res[d.name] = "分压接法"
            elif up and lo and len(n) == 2: res[d.name] = f"限流接法，接入的是滑片{'左' if lo[0] == '左下' and find((d.name, '右下')) != find((d.name, '左上')) and len(lo) == 1 or (len(lo) == 2 and find((d.name, '右下')) == find((d.name, '左上'))) else '右'}侧"
            elif len(lo) == 2 and not up: res[d.name] = "两个下接线柱接入，滑片不起作用（整段电阻接入）"
            elif up and not lo: say(f"{tag}“{d.name}”只接了金属杆两端，等于一根导线")
            if up and lo:
                loads = [q for q in devs if q.e["件"] in ("定值电阻", "待测电阻", "金属丝", "灯泡", "热敏电阻", "二极管", "用电器")] or [q for q in devs if q.e["件"] == "滑动变阻器" and q is not d]
                if loads:
                    f = lambda s: abs(np.subtract(*[(lambda o: (o[1]((loads[0].name, a)) or 0))(solve(devs, links, {d.name: s})) for a in (("左", "右") if loads[0].e["件"] != "滑动变阻器" else ("左下", "右下"))])); a, b = f(.001), f(.999)
                    if abs(a - b) > 1e-3 * max(a, b, 1e-9): res[d.name] += f"；闭合开关前滑片应在最{'左' if a < b else '右'}端（{loads[0].name}上电压最小）"
    for d in devs:                                          # 电流表内接、外接
        k = d.e["件"]; ends = ("左下", "右下") if k == "滑动变阻器" else ("左", "右")
        if k not in ("待测电阻", "金属丝", "灯泡", "热敏电阻") and not d.e.get("待测"): continue
        if not all(e in d.T for e in ends): continue
        nt = {find((d.name, e)) for e in ends}
        for m in devs:
            if m.e["件"] == "电压表" and m.name in out:
                vt = {find((m.name, out[m.name][2])), find((m.name, "−"))}
                if vt == nt and len(nt) == 2: res[f"{m.name} 与 {d.name}"] = "直接并联" + "（对测该电阻的电流表为外接）" * any(q.e["件"] in ("电流表", "毫安表", "微安表", "多用电表") for q in devs)
                else:
                    for q in devs:
                        if q.e["件"] in ("电流表", "毫安表", "微安表", "多用电表") and q.name in out:
                            at = {find((q.name, out[q.name][2])), find((q.name, "黑" if out[q.name][2] == "红" else "−"))}
                            if len(nt | at) == 3 and (nt | at) - (nt & at) == vt: res[f"{m.name} 与 {d.name}"] = f"跨接在 {d.name} 与 {q.name} 两端（电流表内接）"
    if res: info.append({(tag or "闭合开关后") + "": res})


def draw_wiring(spec, out):
    cv = Ink(); fs = spec.get("fontsize", 10); info, D = [], {}
    for e in spec["器材"]:
        if e["件"] not in PARTS: raise ValueError(f"器材“{e['件']}”不认识，可写：{'、'.join(PARTS)}")
        c, r = e["位"]; d = Dev(e, c * CELL[0], -r * CELL[1])
        if d.name in D: raise ValueError(f"两件器材都叫“{d.name}”")
        PARTS[e["件"]](cv, d); D[d.name] = d
    L = list(D.values())
    for a, b in itertools.combinations(L, 2):
        if min(a.box[2], b.box[2]) - max(a.box[0], b.box[0]) > 0 and min(a.box[3], b.box[3]) - max(a.box[1], b.box[1]) > 0: guard.issue(f"“{a.name}”与“{b.name}”叠在一起，请改“位”")

    def term(s):
        n, _, t = str(s).partition("."); t = norm(t)
        if n not in D: raise ValueError(f"接点“{s}”里的器材“{n}”不存在，已有：{'、'.join(D)}")
        for k, al in ALIAS.items():
            if t in al and k in D[n].T: t = k
        if t not in D[n].T: raise ValueError(f"“{n}”没有接线柱“{t}”，可写：{'、'.join(D[n].T)}")
        return n, t
    links, free, W = [], [], []
    for e in spec["导线"]:
        if isinstance(e, list): e = guard.wrap({"从": e[0], "到": e[1]})
        a = term(e["从"]); pa = D[a[0]].T[a[1]]
        if "悬空" in e: p = np.array(pa[:2]) + np.array(e["悬空"], float); W.append((e, a, None, pa, (*p, (0, 1)))); free.append((e, a))
        else: b = term(e["到"]); W.append((e, a, b, pa, D[b[0]].T[b[1]])); links.append((a, b)); (a == b) and guard.issue(f"导线两端都接在 {a[0]}.{a[1]}")
    order = sorted(range(len(W)), key=lambda i: math.dist(W[i][3][:2], W[i][4][:2])); C = {}
    for turn in range(2):
        for i in order:
            e, a, b, p, q = W[i]; own = {a[0], b[0] if b else a[0]}; bx = [d.box for d in L if d.name not in own] + [(x0 + 3, y0 + 3, x1 - 3, y1 - 3) for d in L if d.name in own for x0, y0, x1, y1 in [d.box]]
            if e.get("绕"):
                from .solid import smooth
                C[i] = smooth(np.array([p[:2]] + [list(np.array(p[:2]) + v) for v in e["绕"]] + [q[:2]]))
            else: C[i] = route(p[:2], q[:2], p[2], (q[0] - p[0], q[1] - p[1]) if b is None else q[2], bx, [c for j, c in C.items() if j != i])
    for i, c in C.items():
        e, a, b, *_ = W[i]; cv.line(c[:, 0], c[:, 1], lw=1.25, zorder=5, ls=(0, (4, 2.4)) if e.get("虚线") else "-")
        for d in L:
            if d.name not in {a[0], b[0] if b else a[0]}:
                x0, y0, x1, y1 = d.box
                if np.sum((c[:, 0] > x0 + 1) & (c[:, 0] < x1 - 1) & (c[:, 1] > y0 + 1) & (c[:, 1] < y1 - 1)) > 1: guard.issue(f"从 {a[0]}.{a[1]} 出发的导线从“{d.name}”上穿过，请挪动器材，或用 \"绕\":[[dx,dy],…] 指定经过的点（相对起点，磅）")
        if b is None: x, y = c[-1]; cv.dot((x, y), 1.7); t = e.get("文字", "P"); u = (c[-1] - c[-4]) / (np.hypot(*(c[-1] - c[-4])) or 1); cv.text(x + u[0] * 8, y + u[1] * 8, t, fs)
    cr = sum(crosses(C[i], C[j]) for i, j in itertools.combinations(C, 2))
    if cr > 1: guard.note(f"导线有 {cr} 处交叉，调整器材的“位”可以减少")
    for d in L:
        for k in d.T: d.post(cv, k)
        t = d.e.get("标")
        if t:
            side = d.e.get("标位", "下"); x0, y0, x1, y1 = d.box; w, h = text_size(t, fs); X, Y = {"下": ((x0 + x1) / 2, y0 - 4 - h / 2), "上": ((x0 + x1) / 2, y1 + 4 + h / 2), "左": (x0 - 5 - w / 2, (y0 + y1) / 2), "右": (x1 + 5 + w / 2, (y0 + y1) / 2)}[side]; cv.text(X, Y, t, fs)
        for k, s in (d.e.get("柱标") or {}).items():
            n, t2 = term(f"{d.name}.{k}"); x, y, u = d.T[t2]; cv.text(x + (8 if u[0] >= 0 else -8), y + (7 if u[1] >= 0 else -8), s, fs)
    given = any(k in d.e for d in L for k in ("阻值",)) and any("电动势" in d.e or d.e["件"] == "电池盒" for d in L)
    if any(d.e["件"] == "电池盒" for d in L):
        if free:
            for e, a in free:
                opt = e.get("可接")
                if not opt: guard.note(f"悬空的 {e.get('文字', 'P')} 没有写“可接”，程序无法比较各种接法"); continue
                for o in opt: judge(L, links + [(a, term(o))], info, f"{e.get('文字', 'P')} 接 {o}：", False, given)
        else: judge(L, links, info, "", True, given)
    for d in L:
        for k in ("阻值", "内阻", "电动势", "节"): d.e.get(k)
    return cv.save(out, spec.get("dpi", 400)), info
