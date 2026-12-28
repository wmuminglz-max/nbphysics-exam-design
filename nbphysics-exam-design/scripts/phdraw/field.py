"""场的图：带电粒子轨迹（particle，数值积分）、电场线与等势线（charges）、导轨棒与线框（rails）。"""
import math
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.path import Path
from . import guard
from .common import Canvas, num, text_size


# ================================================================ 带电粒子
def _region(r):
    """区域 → (判断函数, 边界多边形或圆, 外框)。"""
    s = r.get("形", "矩形")
    if s == "圆": c, R = np.array(r["圆心"], float), r["半径"]; return (lambda p: math.hypot(p[0] - c[0], p[1] - c[1]) < R), ("圆", c, R), (c[0] - R, c[1] - R, c[0] + R, c[1] + R)
    if s == "矩形": (x0, x1), (y0, y1) = r["x"], r["y"]; P = np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], float)
    elif s == "多边形": P = np.array(r["顶点"], float)
    elif s == "环": c = np.array(r["圆心"], float); a, b = r["半径"]; return (lambda p: a < math.hypot(p[0] - c[0], p[1] - c[1]) < b), ("环", c, (a, b)), (c[0] - b, c[1] - b, c[0] + b, c[1] + b)
    else: raise ValueError(f"区域的“形”写成了“{s}”，可写：矩形、圆、环、多边形")
    path = Path(np.vstack([P, P[:1]])); return (lambda p: path.contains_point(p)), ("多边形", P), (*P.min(0), *P.max(0))


def _fly(q, m, p, v, R, tmax, stops):
    """逐区域积分：匀强磁场或电场内用高精度积分，过边界时停下记点。"""
    from scipy.integrate import solve_ivp
    P, T, marks = [np.array(p, float)], 0, []; y = np.array([*p, *v], float); lim = tmax
    def inside(pt): return next((i for i, r in enumerate(R) if r["in"](pt)), None)
    for _ in range(60):
        sp = math.hypot(*y[2:]) or 1; here = inside(y[:2] + y[2:] / sp * 1e-7)
        r = R[here] if here is not None else None; B = r["B"] if r else 0; E = np.array(r["E"] if r else (0, 0), float)
        f = lambda t, y: [y[2], y[3], q / m * (E[0] + y[3] * B), q / m * (E[1] - y[2] * B)]
        span = lim - T
        if here is None and B == 0: span = min(span, 60 / sp)
        dt = min(span, abs(2 * math.pi * m / (q * B)) / 400) if B and q else span / 800
        s = solve_ivp(f, (0, span), y, max_step=dt, rtol=1e-9, atol=1e-11, dense_output=True); X = s.y.T; cut = None
        for i in range(1, len(X)):
            w = inside(X[i, :2]); hit = next((k for k in stops if _cross(X[i - 1, :2], X[i, :2], k)), None)
            if w != here or hit is not None:
                lo, hi = s.t[i - 1], s.t[i]
                for _ in range(50):
                    mid = (lo + hi) / 2; z = s.sol(mid)[:2]
                    if inside(z) != here or hit is not None and _cross(X[i - 1, :2], z, hit): hi = mid
                    else: lo = mid
                cut = (i, hi, hit); break
        if cut is None: P += list(X[1:, :2]); return P, T + span, marks, s.sol(span), "时间到" if here is not None or not B else "飞离"
        i, tc, hit = cut; P += list(X[1:i, :2]); y = s.sol(tc); P.append(y[:2].copy()); T += tc
        info = dict(t=T, p=y[:2].copy(), v=y[2:].copy(), 从=here, 到=inside(y[:2] + y[2:] / math.hypot(*y[2:]) * 1e-6)); marks.append(info)
        if hit is not None: return P, T, marks, y, "打到" + hit[2]
        if T >= lim - 1e-12: break
    return P, T, marks, y, "时间到"


def _cross(a, b, k):
    """线段 ab 与板 k 是否相交。"""
    (c, d) = np.array(k[0], float), np.array(k[1], float); x = lambda u, v: u[0] * v[1] - u[1] * v[0]; r, s = b - a, d - c; q = x(r, s)
    if abs(q) < 1e-15: return False
    t, u = x(c - a, s) / q, x(c - a, r) / q; return 1e-9 < t <= 1 and -1e-9 <= u <= 1 + 1e-9


def draw_particle(spec, out):
    """带电粒子轨迹。长度、速度、比荷、磁感应强度用同一套自定单位（如 R=1、v=1、q/m=1、B=1，则轨道半径为 1）。
    {"type":"particle","比例":60,"区域":[{"形":"圆","圆心":[0,0],"半径":1,"B":-1,"标":"B"},{"形":"矩形","x":[1,3],"y":[-1,1],"E":[0,-0.5],"标":"E"}],
     "粒子":[{"q":1,"m":1,"位置":[-1,0],"速度":1,"方向":0,"标":"v0","名":"①","轨迹":"实|虚|不画","到":"出最后区域|板|时间"}],
     "板":[{"从":[..],"到":[..],"名":"MN"}],"点":{"O":[0,0]},"线":[[x0,y0,x1,y1]],"坐标轴":true,"标注":[{"从":[..],"到":[..],"标":"d","离":10}]}
    B 正为垂直纸面向外（·），负为垂直纸面向里（×）。程序按洛伦兹力和电场力积分，输出各区域轨道半径、转角、出射点；要求落点写 "落点":[x,y]，不符即报 ⚠。"""
    cv = Canvas(); k = spec.get("比例", 50); fs = spec.get("fontsize", 10); info = []; R = []; S = lambda p: np.array(p, float) * k
    for r in spec.get("区域", []): f, g, b = _region(r); E = r.get("E", [0, 0]); R.append({"in": f, "g": g, "b": b, "B": r.get("B", 0), "E": E if isinstance(E, list) else [E, 0], "r": r})
    walls = [(w["从"], w["到"], w.get("名", "板")) for w in spec.get("板", []) if not w.get("不挡")]; tr = []
    for n, o in enumerate(spec["粒子"]):
        q, m, p, v, a = o.get("q", 1), o.get("m", 1), o["位置"], o["速度"], math.radians(o.get("方向", 0)); u = (v * math.cos(a), v * math.sin(a)); size = max([max(b["b"][2] - b["b"][0], b["b"][3] - b["b"][1]) for b in R] or [4])
        P, T, M, y, why = _fly(q, m, p, u, R, o.get("时间", 40 * size / max(v, 1e-9)), walls); nm = o.get("名") or f"粒子{n + 1}"; t0, start = 0, np.array(p, float); vin = np.array(u); inside0 = next((i for i, r in enumerate(R) if r["in"](start + vin / v * 1e-7)), None)
        for h in M + ([dict(t=T, p=y[:2], v=y[2:], 从=None if not M else M[-1]["到"])] if why == "时间到" else []):
            i = h["从"]
            if i is not None:
                B, E = R[i]["B"], R[i]["E"]; t = guard._name(R[i]["r"].get("名") or R[i]["r"].get("标") or f"区域{i + 1}"); turn = (math.degrees(math.atan2(h["v"][1], h["v"][0]) - math.atan2(vin[1], vin[0])) + 180) % 360 - 180; s = f"{nm} 在{t}：({num(round(start[0], 4))}, {num(round(start[1], 4))}) → ({num(round(h['p'][0], 4))}, {num(round(h['p'][1], 4))})，用时 {h['t'] - t0:.4g}，速度偏转 {num(round(turn, 2))}°"
                if B and not any(E): s += f"，轨道半径 {m * math.hypot(*vin) / abs(q * B):.4g}，周期 {2 * math.pi * m / abs(q * B):.4g}"
                info.append(s)
            t0, start, vin = h["t"], h["p"], h["v"]
        info.append(f"{nm} 终止：{why}，位置 ({num(round(y[0], 4))}, {num(round(y[1], 4))})，速率 {math.hypot(*y[2:]):.4g}" if why[:2] == "打到" or not M or M[-1]["到"] is not None else f"{nm} 离开场区后做匀速直线运动，速率 {math.hypot(*y[2:]):.4g}，方向 {math.degrees(math.atan2(y[3], y[2])):.1f}°")
        if R and not any(h["从"] is not None or h["到"] is not None for h in M) and inside0 is None: guard.issue(f"{nm} 没有进入任何场区，检查初始位置和方向")
        if o.get("落点") is not None:
            e = np.array(o["落点"], float); d = min(math.hypot(*(h["p"] - e)) for h in M + [dict(p=y[:2])])
            if d > .01 * size: guard.issue(f"{nm} 没有经过声明的落点 {o['落点']}，最近相差 {d:.3g}（见核对信息里的实际位置）")
        P = np.array(P)
        if why != "时间到" or M and M[-1]["到"] is None:      # 出场后只画一小段直线
            j = next((i for i in range(len(P)) if M and np.allclose(P[i], M[-1]["p"])), len(P) - 1); tail = o.get("出射长", .45 * size if why[:2] != "打到" else 0)
            if tail and why[:2] != "打到": e = M[-1]["p"] + M[-1]["v"] / math.hypot(*M[-1]["v"]) * tail; P = np.vstack([P[:j + 1], e])
        tr.append((o, P, M, y, u, nm))
    # 场区与场符号
    occ = [P * k for _, P, *_ in tr if len(P)]; labs = [S(v) for v in (spec.get("点") or {}).values()]
    for r in R:
        g, q = r["g"], r["r"]; ls = "-" if q.get("边界") == "实" else (0, (4, 2.6)); hide = q.get("边界") == "无"
        if not hide:
            if g[0] == "圆": cv.circ(S(g[1]), g[2] * k, ls=ls, lw=.9)
            elif g[0] == "环": [cv.circ(S(g[1]), x * k, ls=ls, lw=.9) for x in g[2]]
            else: [cv.line(*zip(S(g[1][i]), S(g[1][(i + 1) % len(g[1])])), lw=.9, ls=ls) for i in range(len(g[1])) if i not in (q.get("不画边") or [])]
        x0, y0, x1, y1 = [z * k for z in r["b"]]; gap = q.get("疏密", 17); used = []
        if q.get("标"):
            w, h = text_size(q["标"], fs); at = q.get("标在"); c = S(at) if at else None
            if c is None:      # 在区域内找离轨迹、边界最远的地方
                best = -1
                for cx in np.linspace(x0 + w, x1 - w, 9):
                    for cy in np.linspace(y0 + h, y1 - h, 9):
                        if not all(r["in"]((np.array((cx + a * w, cy + b * h))) / k) for a in (-1, 1) for b in (-.8, .8)): continue
                        d = min([np.hypot(Q[:, 0] - cx, Q[:, 1] - cy).min() for Q in occ] + [math.hypot(cx - l[0], cy - l[1]) for l in labs] + [60]) + .05 * (cy - y0) + .02 * (cx - x0)
                        if d > best: best, c = d, np.array((cx, cy))
                if c is None: c = np.array(((x0 + x1) / 2, y1 + h / 2 + 3))
            cv.text(c[0], c[1], q["标"], fs, bg="white"); used.append((c[0], c[1], w / 2 + 5, h / 2 + 4))
        if r["B"]:
            nx, ny = max(1, round((x1 - x0) / gap)), max(1, round((y1 - y0) / gap))
            for i in range(nx):
                for j in range(ny):
                    c = np.array((x0 + (i + .5) * (x1 - x0) / nx, y0 + (j + .5) * (y1 - y0) / ny)); z = 2.6
                    if not all(r["in"]((c + np.array(d) * z * 1.5) / k) for d in ((1, 1), (-1, 1), (1, -1), (-1, -1))) or any(np.hypot(Q[:, 0] - c[0], Q[:, 1] - c[1]).min() < 4.5 for Q in occ) or any(abs(c[0] - u[0]) < u[2] and abs(c[1] - u[1]) < u[3] for u in used) or any(math.hypot(*(c - l)) < 12 for l in labs): continue
                    if r["B"] < 0: [cv.line([c[0] - z, c[0] + z], [c[1] - z * s, c[1] + z * s], lw=.6, color="#333", deco=True, zorder=1) for s in (1, -1)]
                    else: cv.patch(plt.Circle(c, 1.0, fc="#333", ec="none", lw=0, zorder=1))
        if any(r["E"]):
            E = np.array(r["E"], float); u = E / math.hypot(*E); n = np.array((-u[1], u[0])); c0 = np.array(((x0 + x1) / 2, (y0 + y1) / 2)); H = max(x1 - x0, y1 - y0); nl = max(2, round((abs(n[0]) * (x1 - x0) + abs(n[1]) * (y1 - y0)) / (gap * 1.4)))
            for i in range(nl):
                o = c0 + n * ((i + .5) / nl - .5) * (abs(n[0]) * (x1 - x0) + abs(n[1]) * (y1 - y0)); T = [t for t in np.linspace(-H, H, 400) if r["in"]((o + u * t) / k)]
                if T: cv.arrow(tuple(o + u * (T[0] + 3)), tuple(o + u * (T[-1] - 3)), lw=.6, color="#555", ms=6, zorder=1)
    for w in spec.get("板", []): a, b = S(w["从"]), S(w["到"]); cv.line(*zip(a, b), lw=1.8 if w.get("粗", True) else 1); w.get("纹") and cv.hatch([a, b], w["纹"] if isinstance(w["纹"], int) else 1); w.get("名") and w.get("标名", True) and cv.text(*(b + np.array((0, 8))), w["名"], fs)
    for l in spec.get("线", []): a, b = S(l[:2]), S(l[2:4]); cv.dash([a[0], b[0]], [a[1], b[1]])
    if spec.get("坐标轴"):
        x0, y0, x1, y1 = cv.b; o = S(spec.get("原点", [0, 0])); lo = 14; cv.arrow((min(x0, o[0]) - lo, o[1]), (x1 + 20, o[1]), lw=.8); cv.arrow((o[0], min(y0, o[1]) - lo), (o[0], y1 + 20), lw=.8); cv.text(x1 + 18, o[1] - 9, "x", fs); cv.text(o[0] - 9, y1 + 17, "y", fs); "O" in (spec.get("点") or {}) or cv.text(o[0] - 8, o[1] - 8, "O", fs)
    for o, P, M, y, u, nm in tr:
        sty = o.get("轨迹", "实")
        if sty != "不画" and len(P) > 1:
            Q = P * k; cv.line(Q[:, 0], Q[:, 1], lw=1.2, ls="-" if sty == "实" else (0, (4, 2.4)), zorder=4); d = np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]
            for f in o.get("箭头", [.35, .85]):
                j = min(max(np.searchsorted(d, d[-1] * f), 1), len(Q) - 1); e = Q[j]; s = Q[j] - Q[j - 1]; s = s / (math.hypot(*s) or 1); cv.arrow(tuple(e - s * 5), tuple(e + s * 2), lw=1, ms=8, zorder=5)
        p = S(o["位置"]); cv.dot(p, 1.8)
        if o.get("标"): v = np.array(u) / math.hypot(*u); L = o.get("长", 24); (cv.vec(tuple(p), tuple(v * L), o["标"], size=fs) if o.get("箭在", "前") == "前" else cv.vec(tuple(p - v * (L + 2)), tuple(v * L), o["标"], size=fs, side="mid"))
        if o.get("名") and o.get("标名", True): e = P[-1] * k; w, h = text_size(o["名"], fs); s = P[-1] - P[-2] if len(P) > 1 else np.array(u); s = s / (math.hypot(*s) or 1); c = e + s * (6 + w / 2); cv.text(c[0], c[1], o["名"], fs)
    for nm, p in (spec.get("点") or {}).items():
        c = S(p); cv.dot(c, 1.3); d = c - np.array(((cv.b[0] + cv.b[2]) / 2, (cv.b[1] + cv.b[3]) / 2)); d = d / (math.hypot(*d) or 1) if math.hypot(*d) > 5 else np.array((-.7, -.7)); cv.text(c[0] + d[0] * 9, c[1] + d[1] * 9, nm, fs)
    for m in spec.get("标注", []): cv.dim(tuple(S(m["从"])), tuple(S(m["到"])), m["标"], m.get("离", 12), fs)
    return cv.save(out, spec.get("dpi", 400)), info


# ================================================================ 电场线与等势线
def draw_charges(spec, out):
    """{"type":"charges","电荷":[{"q":1,"位置":[-1,0],"标":"+Q"},{"q":-1,"位置":[1,0]}],"电场线":10,"等势线":[0.5,1],"点":{"A":[0,0.8]},"范围":[-2.4,2.4,-1.6,1.6],"连线":true}
    电场线条数写给 |q| 最小的电荷，其余按电荷量成比例；电势以 kq/r 的相对值计，程序给出各点电势、场强的大小次序。"""
    Q = [(c["q"], np.array(c["位置"], float)) for c in spec["电荷"]]; x0, x1, y0, y1 = spec.get("范围", [-2.4, 2.4, -1.6, 1.6]); k = spec.get("比例", 200 / (x1 - x0)); cv = Canvas(); fs = spec.get("fontsize", 10); info = []; rr = .02 * (x1 - x0)
    def E(p): return sum(q * (p - c) / max(np.hypot(*(p - c)), 1e-9) ** 3 for q, c in Q)
    V = lambda p: sum(q / max(np.hypot(*(p - c)), 1e-9) for q, c in Q); n0 = spec.get("电场线", 10); qm = min(abs(q) for q, _ in Q); box = lambda p: x0 <= p[0] <= x1 and y0 <= p[1] <= y1
    if n0:
        pos = sum(q for q, _ in Q) >= 0; seeds = [(q, c) for q, c in Q if (q > 0) == pos] or Q
        for q, c in seeds:
            n = round(n0 * abs(q) / qm); s = 1 if q > 0 else -1; other = [d for _, d in Q if d is not c]; b = math.atan2(*(other[0] - c)[::-1]) if other else 0
            for j in range(n):
                a = b + 2 * math.pi * (j + .5) / n; p = c + rr * np.array((math.cos(a), math.sin(a))); L = [p.copy()]; h = .012 * (x1 - x0)
                for _ in range(900):
                    def g(z): e = E(z); return s * e / (np.hypot(*e) or 1)
                    k1 = g(p); k2 = g(p + h / 2 * k1); p = p + h * k2; L.append(p.copy())
                    if not box(p) or any(np.hypot(*(p - d)) < rr for z, d in Q if z * q < 0): break
                L = np.array(L) * k; cv.line(L[:, 0], L[:, 1], lw=.8, zorder=2); m = min(len(L) - 2, max(3, int(len(L) * (.5 if len(L) < 160 else .3)))); d = (L[m + 1] - L[m]) * s; d = d / (np.hypot(*d) or 1); cv.arrow(tuple(L[m] - d * 3), tuple(L[m] + d * 4), lw=.8, ms=7, zorder=3)
    if spec.get("等势线"):
        X, Y = np.meshgrid(np.linspace(x0, x1, 400), np.linspace(y0, y1, 300)); Z = sum(q / np.maximum(np.hypot(X - c[0], Y - c[1]), 1e-6) for q, c in Q); fig = plt.figure(); cs = plt.contour(X, Y, Z, levels=sorted(spec["等势线"])); segs = [s for lv in cs.allsegs for s in lv]; plt.close(fig)
        for s in segs: cv.dash(s[:, 0] * k, s[:, 1] * k)
    if spec.get("连线") and len(Q) > 1: a, b = Q[0][1] * k, Q[1][1] * k; cv.dash([a[0], b[0]], [a[1], b[1]])
    for (q, c), o in zip(Q, spec["电荷"]):
        cv.circ(c * k, 6.5, fc="white", zorder=8)
        if o.get("示号", True): cv.text(*(c * k), "+" if q > 0 else "−", 11, fixed=True, over=True, zorder=9)
        if o.get("标"): cv.text(c[0] * k, c[1] * k - 14, o["标"], fs, bg="white", over=True)
    pts = {n: np.array(p, float) for n, p in (spec.get("点") or {}).items()}
    for n, p in pts.items(): cv.dot(p * k, 1.7); cv.text(p[0] * k + 7, p[1] * k + 7, n, fs, bg="white")
    if len(pts) > 1:
        def rank(f, w): v = sorted(pts, key=lambda n: -f(pts[n])); return w + "：" + v[0] + "".join((" = " if abs(f(pts[a]) - f(pts[b])) < 1e-6 * (1 + abs(f(pts[a]))) else " > ") + b for a, b in zip(v, v[1:]))
        info += [rank(V, "电势由高到低"), rank(lambda p: np.hypot(*E(p)), "场强由大到小")]
    for n, p in pts.items(): e = E(p); info.append(f"{n}：相对电势 {V(p):.4g}，相对场强 {np.hypot(*e):.4g}，方向 {math.degrees(math.atan2(e[1], e[0])):.1f}°")
    return cv.save(out, spec.get("dpi", 400)), info


# ================================================================ 导轨与线框
def draw_rails(spec, out):
    """俯视的平行导轨：{"type":"rails","长":5,"宽":1.4,"左端":"电阻 R","右端":"开","磁场":[{"x":[1,4],"B":-1,"标":"B"}],"棒":[{"x":1.6,"标":"ab","速度":"v","向":"右"}],"间距标":"L"}
    左端、右端：开、导线、电阻 R、电容 C、电源 E、恒流源 I、开关 S。棒的 标 写 "ab" 时 a 在上端、b 在下端。
    线框：{"type":"rails","导轨":false,"线框":[{"x":0,"y":0,"宽":1,"高":1,"标":"L","速度":"v","向":"右","点":"abcd"}],"磁场":[{"x":[1.5,4],"y":[-0.5,1.5],"B":-1}]}
    B 正为向外，负为向里。程序按右手定则给出每根棒的感应电流方向，供核对答案。"""
    from .circuit import _sym, KIND
    cv = Canvas(); k = spec.get("比例", 46); fs = spec.get("fontsize", 10); info = []; W = spec.get("宽", 1.4) * k; L = spec.get("长", 5) * k; rail = spec.get("导轨", True); rods = spec.get("棒", []); F = spec.get("磁场", []); keep = [(r["x"] * k, None) for r in rods]
    for f in F:
        x0, x1 = (z * k for z in f["x"]); y0, y1 = (z * k for z in f.get("y", [-.22, spec.get("宽", 1.4) + .22])); g = f.get("疏密", 18); cv.b = [min(cv.b[0], x0), min(cv.b[1], y0), max(cv.b[2], x1), max(cv.b[3], y1)]
        if f.get("边界", "左右") != "无": [cv.dash([x, x], [y0 - 3, y1 + 3]) for x in ((x0, x1) if f.get("边界", "左右") in ("左右", "四边") else (x0,) if f["边界"] == "左" else (x1,))]
        if f.get("边界") == "四边": [cv.dash([x0, x1], [y, y]) for y in (y0, y1)]
        nx, ny = max(1, round((x1 - x0) / g)), max(1, round((y1 - y0) / g)); lab = None
        if f.get("标"): w, h = text_size(f["标"], fs); cx = x0 + (x1 - x0) * f.get("标在", .8); lab = (cx, (y0 + y1) / 2, w / 2 + 4, h / 2 + 3); cv.text(cx, lab[1], f["标"], fs, bg="white")
        for i in range(nx):
            for j in range(ny):
                c = (x0 + (i + .5) * (x1 - x0) / nx, y0 + (j + .5) * (y1 - y0) / ny); z = 2.6
                if any(abs(c[0] - x) < 5 for x, _ in keep) or lab and abs(c[0] - lab[0]) < lab[2] + 2 and abs(c[1] - lab[1]) < lab[3] + 2 or rail and min(abs(c[1]), abs(c[1] - W)) < 4 or any(r.get("速度") and abs(c[1] - W * .62) < 9 and 0 < (c[0] - r["x"] * k) * (1 if r.get("向", "右") == "右" else -1) < 48 for r in rods): continue
                if f["B"] < 0: [cv.line([c[0] - z, c[0] + z], [c[1] - z * s, c[1] + z * s], lw=.6, color="#333", deco=True, zorder=1) for s in (1, -1)]
                else: cv.patch(plt.Circle(c, 1.0, fc="#333", ec="none", lw=0, zorder=1))
    if rail:
        for y in (0, W): cv.line([0, L], [y, y], lw=1.4)
        for side, x in (("左端", 0), ("右端", L)):
            v = spec.get(side, "导线" if side == "左端" else "开")
            if v == "开": continue
            if v == "导线": cv.line([x, x], [0, W], lw=1.2); continue
            nm, _, lb = v.partition(" "); a, b = np.array((x, 0.)), np.array((x, W))
            if nm not in KIND: raise ValueError(f"{side}写成了“{v}”，可写：开、导线，或“电阻 R”“电容 C”“电源 E”“恒流源 I”“开关 S”")
            hh = _sym(cv, guard.wrap({"件": nm}), KIND[nm], a, b, fs); w, _ = text_size(lb or " ", fs); lb and cv.text(x + (-1 if side == "左端" else 1) * (hh + 4 + w / 2), W / 2, lb, fs)
        if spec.get("间距标"): cv.dim((L + 4, 0), (L + 4, W), spec["间距标"], -8, fs, ext=False)
    for r in rods:
        x = r["x"] * k; cv.poly([(x - 1.6, -5), (x + 1.6, -5), (x + 1.6, W + 5), (x - 1.6, W + 5)], fc="white", lw=.9, zorder=6); t = r.get("标", ""); ends = len(t) == 2 and t.isalpha() and t.isascii()
        if ends: cv.text(x, W + 13, t[0], fs); cv.text(x, -13, t[1], fs)
        elif t: cv.text(x, W + 13, t, fs)
        d = 1 if r.get("向", "右") == "右" else -1
        if r.get("速度"): cv.vec((x + 2 * d, W * .62), (24 * d, 0), r["速度"], size=fs)
        if r.get("力"): cv.vec((x + 2 * d, W * .3), (26 * d, 0), r["力"], size=fs, color="r")
        B = next((f["B"] for f in F if f["x"][0] <= r["x"] <= f["x"][1]), 0)
        if r.get("速度"): info.append(f"棒 {t or r['x']} 向{r.get('向', '右')}运动：" + (f"棒内感应电流{'向上' if -d * B > 0 else '向下'}" + (f"（{t[1]}→{t[0]}）" if ends and -d * B > 0 else f"（{t[0]}→{t[1]}）" if ends else "") + "，回路闭合时安培力向" + ("左" if d > 0 else "右") if B else "不在磁场中，不切割磁感线"))
    for o in spec.get("线框", []):
        x, y, w, h = (o[z] * k for z in ("x", "y", "宽", "高")); cv.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], lw=1.4, zorder=6)
        for c, (px, py, dx, dy) in zip(o.get("点", ""), ((x, y + h, -7, 6), (x, y, -7, -6), (x + w, y, 7, -6), (x + w, y + h, 7, 6))): cv.text(px + dx, py + dy, c, fs)
        if o.get("标"): cv.dim((x, y), (x + w, y), o["标"], -10, fs)
        if o.get("速度"): D = {"右": (1, 0), "左": (-1, 0), "上": (0, 1), "下": (0, -1)}[o.get("向", "右")]; cv.vec((x + w / 2 - D[0] * 18, y + h / 2 - D[1] * 18), (D[0] * 22, D[1] * 22), o["速度"], size=fs)
    for m in spec.get("标注", []): cv.dim((m["从"][0] * k, m["从"][1] * k), (m["到"][0] * k, m["到"][1] * k), m["标"], m.get("离", 12), fs)
    return cv.save(out, spec.get("dpi", 400)), info
