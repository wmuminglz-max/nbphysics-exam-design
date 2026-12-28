"""光与波的图：光路（rays）、波形与振动图（wave）、双波源干涉（interference）。"""
import math
import numpy as np
import matplotlib.pyplot as plt
from . import guard
from .common import Canvas, num, sci, text_size


# ================================================================ 光路
def _shape(o):
    """介质块 → 边界多段：[("线", a, b)] 或 [("弧", 圆心, 半径, a0, a1)]，逆时针。"""
    s = o["形"]; c = np.array(o.get("中心", [0, 0]), float); th = math.radians(o.get("转", 0)); rot = lambda p: c + np.array([p[0] * math.cos(th) - p[1] * math.sin(th), p[0] * math.sin(th) + p[1] * math.cos(th)])
    if s == "矩形": w, h = o["宽"] / 2, o["高"] / 2; P = [(-w, -h), (w, -h), (w, h), (-w, h)]
    elif s == "三棱镜":
        A, B = map(math.radians, o.get("角", [60, 60])); L = o.get("底", 2.0); x = L * math.tan(B) / (math.tan(A) + math.tan(B)) if abs(math.cos(A)) > 1e-9 and abs(math.cos(B)) > 1e-9 else (0 if abs(math.cos(A)) <= 1e-9 else L); h = x * math.tan(A) if abs(math.cos(A)) > 1e-9 else L * math.tan(B); P = [(-L / 2, 0), (L / 2, 0), (x - L / 2, h)]
    elif s == "多边形": P = o["顶点"]
    elif s in ("半圆", "圆", "扇形"):
        r = o["半径"]; a0, a1 = {"半圆": (0, 180), "圆": (0, 360)}.get(s, o.get("张角", (0, 90))); d = o.get("转", 0); E = [("弧", c, r, a0 + d, a1 + d)]
        if s == "半圆": E.append(("线", c + r * _d(180 + d), c + r * _d(d)))
        if s == "扇形": E += [("线", c + r * _d(a1 + d), c), ("线", c, c + r * _d(a0 + d))]
        return E
    else: raise ValueError(f"介质的“形”写成了“{s}”，可写：矩形、三棱镜、半圆、圆、扇形、多边形")
    P = [rot(p) for p in P]; return [("线", P[i], P[(i + 1) % len(P)]) for i in range(len(P))]


def _d(a): return np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])


def _hit(E, p, u):
    """射线 p+tu 与边界的最近交点 → (t, 点, 单位法线, 边号)"""
    best = None
    for i, e in enumerate(E):
        if e[0] == "线":
            a, b = e[1], e[2]; s = b - a; q = u[0] * s[1] - u[1] * s[0]
            if abs(q) < 1e-12: continue
            w = a - p; t = (w[0] * s[1] - w[1] * s[0]) / q; v = (w[0] * u[1] - w[1] * u[0]) / q
            if t > 1e-7 and -1e-9 <= v <= 1 + 1e-9 and (best is None or t < best[0]): n = np.array([s[1], -s[0]]); best = (t, p + u * t, n / math.hypot(*n), i, min(v, 1 - v))
        else:
            _, c, r, a0, a1 = e; w = p - c; B = np.dot(u, w); D = B * B - np.dot(w, w) + r * r
            if D < 0: continue
            for t in (-B - math.sqrt(D), -B + math.sqrt(D)):
                if t <= 1e-7: continue
                x = p + u * t; g = (math.degrees(math.atan2(*(x - c)[::-1])) - a0) % 360
                if g <= a1 - a0 + 1e-7 or 360 - g < 1e-7:
                    if best is None or t < best[0]: best = (t, x, (x - c) / r, i, 1)
                    break
    return best


def draw_rays(spec, out):
    """光路按折射定律逐面追迹，角度全部算出，全反射自动判断。
    {"type":"rays","比例":60,"介质":{"形":"矩形","宽":3,"高":1.2,"n":1.5},
     "光线":[{"射到":["上",0.3],"入射角":50,"从":"左","次数":3,"反射":true,"标角":["i","r"],"名":"a"}],"法线":true}
    介质形状：矩形{宽,高}、三棱镜{底,角:[左底角,右底角]}、半圆{半径}（平面朝下，转 180 则朝上）、圆、扇形{半径,张角}、多边形{顶点}；都可写 "转"、"中心"。
    入射点："射到":["上|下|左|右|弧|斜左|斜右|边号",比例0~1]；或直接写 "起点":[x,y],"方向":角度。外界折射率写在顶层 "外n"，默认 1。
    “次数”为在介质边界上追迹的次数；“反射”: true 时把第一界面的反射光也画出。"""
    o = spec["介质"]; n1, n0 = o["n"], spec.get("外n", 1); E = _shape(o); k = spec.get("比例", 55); cv = Canvas(); fs = spec.get("fontsize", 10); info = []; S = lambda p: np.array(p, float) * k; ctr = np.mean([S(e[1]) for e in E if e[0] == "线"] or [S(E[0][1])], axis=0)
    if not o.get("无边"):
        for e in E:
            if e[0] == "线": cv.line(*zip(S(e[1]), S(e[2])), lw=1.2)
            else: t = np.radians(np.linspace(e[3], e[4], 160)); c = S(e[1]); cv.line(c[0] + e[2] * k * np.cos(t), c[1] + e[2] * k * np.sin(t), lw=1.2)
    C = math.degrees(math.asin(n0 / n1)) if n1 > n0 else None
    if C: info.append(f"临界角 C = {C:.2f}°（sin C = {n0 / n1:.4f}）")
    def edge(nm):
        if isinstance(nm, int): return nm
        L = [(i, (e[1] + e[2]) / 2 if e[0] == "线" else e[1] + e[2] * _d((e[3] + e[4]) / 2), e) for i, e in enumerate(E)]
        if nm == "弧": return next(i for i, _, e in L if e[0] == "弧")
        if nm in ("斜左", "斜右"): Z = [(i, m) for i, m, e in L if e[0] == "线" and abs(e[2][0] - e[1][0]) > 1e-6 and abs(e[2][1] - e[1][1]) > 1e-6]; return (min if nm == "斜左" else max)(Z, key=lambda z: z[1][0])[0]
        f = {"上": lambda m: m[1], "下": lambda m: -m[1], "左": lambda m: -m[0], "右": lambda m: m[0]}[nm]; return max(L, key=lambda z: f(z[1]))[0]
    ends = []
    for q, r in enumerate(spec["光线"]):
        nm = r.get("名") or f"光线{q + 1}"; far = r.get("长", .9)
        if r.get("射到"):
            i = edge(r["射到"][0]); f = r["射到"][1]; e = E[i]
            if e[0] == "线":
                a, b = e[1], e[2]
                if abs(a[0] - b[0]) > 1e-6 and a[0] > b[0] or abs(a[0] - b[0]) <= 1e-6 and a[1] > b[1]: a, b = b, a
                x = a + (b - a) * f; nn = np.array([(e[2] - e[1])[1], -(e[2] - e[1])[0]]); nn = nn / math.hypot(*nn)
            else: g = e[3] + (e[4] - e[3]) * f; x = e[1] + e[2] * _d(g); nn = _d(g)
            inc = math.radians(r.get("入射角", 0)); t = np.array([-nn[1], nn[0]]); sd = {"左": -1, "右": 1, "上": 1, "下": -1}[r.get("从", "左")]; key = t[0] if r.get("从", "左") in ("左", "右") else t[1]; t = t * sd * (1 if key >= 0 else -1); u = -(nn * math.cos(inc) + t * math.sin(inc)); p = x - u * far
        else: p, u = np.array(r["起点"], float), _d(r["方向"])
        inside = False; pts = [p]; path = []
        z = _hit(E, p, u)
        if z is None: guard.issue(f"{nm} 没有射到介质上，检查起点和方向"); continue
        if r.get("在介质内"): inside = True
        for m in range(r.get("次数", 2)):
            z = _hit(E, p, u)
            if z is None: break
            _, x, nn, i, near = z
            if near < .01: guard.issue(f"{nm} 正好射到介质的棱上，结果不确定，挪动入射点")
            if np.dot(nn, u) > 0: nn = -nn                       # 法线指向入射一侧
            na, nb = (n1, n0) if inside else (n0, n1); ci = -np.dot(nn, u); si = math.sqrt(max(0, 1 - ci * ci)); st = na / nb * si; ang = math.degrees(math.acos(min(1, ci))); refl = u + 2 * ci * nn
            seg = dict(a=p, b=x, inside=inside); path.append(seg); half = spec.get("法线长", .42)
            if spec.get("法线", True) and ang > .5: cv.dash(*zip(S(x + nn * half), S(x - nn * half)), lw=.6)
            tot = st >= 1; al = r.get("标角") or []; w = f"{nm} 第 {m + 1} 个界面：入射角 {ang:.2f}°"
            if tot: w += "，全反射"
            else: tr = na / nb * u + (na / nb * ci - math.sqrt(1 - st * st)) * nn; w += f"，折射角 {math.degrees(math.asin(st)):.2f}°"
            if abs(st - 1) < .002: guard.note(f"{nm} 第 {m + 1} 个界面恰在临界角附近")
            info.append(w)
            if m == 0 and al:
                base = math.degrees(math.atan2(*nn[::-1]))
                def mark(d, bb, lab, rr):
                    a = math.degrees(math.atan2(*d[::-1])); g = (a - bb + 180) % 360 - 180; cv.arc(S(x), rr, *sorted((bb, bb + g)), label=lab, size=fs)
                if al[0]: mark(-u, base, al[0], 15)
                if len(al) > 1 and al[1] and not tot: mark(tr, base + 180, al[1], 19)
            if m == 0 and r.get("反射") and not tot: b = x + refl * far * .8; cv.line(*zip(S(x), S(b)), lw=1); _arr(cv, S(x), S(b))
            if tot: p, u = x, refl
            else:
                p, u = x, tr; inside = not inside
                if not inside: break
        nxt = _hit(E, p, u) if inside else None; tail = nxt[1] if nxt else p + u * r.get("出射长", far); path.append(dict(a=p, b=tail, inside=inside))
        for g in path: a, b = S(g["a"]), S(g["b"]); cv.line(*zip(a, b), lw=1.1, zorder=4, ls="-" if r.get("线", "实") == "实" else (0, (4, 2.4))); _arr(cv, a, b)
        ext = r.get("反向延长")
        if ext and not inside: cv.dash(*zip(S(p), S(p - u * ext)))
        dev = (math.degrees(math.atan2(*u[::-1]) - math.atan2(*(path[0]["b"] - path[0]["a"])[::-1])) + 180) % 360 - 180; info.append(f"{nm} 光路共 {len(path)} 段，介质内路程 {sum(math.hypot(*(g['b'] - g['a'])) for g in path if g['inside']):.4g}，最后方向相对入射方向偏转 {num(round(dev, 2))}°" + ("" if not inside else "（仍在介质内，追迹次数可加大）"))
        if r.get("名"): d = path[0]["a"] - path[0]["b"]; d = d / math.hypot(*d); c = S(path[0]["a"]) + d * 7; cv.text(c[0], c[1], r["名"], fs)
        ends.append((S(tail), u))
    if spec.get("屏"): a, b = S(spec["屏"][:2]), S(spec["屏"][2:4]); cv.line(*zip(a, b), lw=1.8); cv.text(b[0] + 2, b[1] + 8, spec.get("屏名", "光屏"), fs - .5)
    for nm, p in (spec.get("点") or {}).items():
        c = S(p); d = c - ctr; d = d / (math.hypot(*d) or 1); cv.dot(c, 1.2); cv.text(c[0] + d[0] * 8, c[1] + d[1] * 8, nm, fs)
    if spec.get("圆心标"): c = S(o.get("中心", [0, 0])); cv.dot(c, 1.3); cv.text(c[0] + 5, c[1] - 8, spec["圆心标"], fs)
    for m in spec.get("标注", []): cv.dim(tuple(S(m["从"])), tuple(S(m["到"])), m["标"], m.get("离", 12), fs)
    return cv.save(out, spec.get("dpi", 400)), info


def _arr(cv, a, b):
    d = b - a; L = math.hypot(*d)
    if L > 14: u = d / L; m = a + d * .55; cv.arrow(tuple(m - u * 4), tuple(m + u * 3), lw=1, ms=8, zorder=5)


# ================================================================ 坐标系底子（波形图、曲线图共用）
def axes(cv, X, Y, W, H, xlab, ylab, xt, yt, fs, origin="O", grid=None, ox=None, oy=None, over=14, busy=None, bare=False):
    """画带箭头的坐标轴。X、Y 为数据范围，W、H 为磅；xt、yt 为 [(值, 标签)]。返回数据→磅的函数。
    busy(x0, x1, y)：图线是否占住这块地方，纵轴刻度据此换到轴的另一侧；bare：只要方格，不画轴。"""
    fx = lambda x: (np.asarray(x, float) - X[0]) / (X[1] - X[0]) * W; fy = lambda y: (np.asarray(y, float) - Y[0]) / (Y[1] - Y[0]) * H
    x0 = float(fx(min(max(0 if ox is None else ox, X[0]), X[1]))); y0 = float(fy(min(max(0 if oy is None else oy, Y[0]), Y[1])))
    if grid:
        gx, gy, sub = grid
        for G, f, vert in ((gx, fx, True), (gy, fy, False)):
            lo, hi = X if vert else Y; n = round((hi - lo) / (G / sub))
            for i in range(n + 1):
                v = float(f(lo + i * G / sub)); mj = i % sub == 0; cv.line(*(([v, v], [0, H]) if vert else ([0, W], [v, v])), lw=.55 if mj else .28, color="#777" if mj else "#a5a5a5", deco=True, zorder=.6)
    if bare: cv.grow((0, 0), (W, H)); return fx, fy
    cv.arrow((0, y0), (W + over, y0), lw=.9, ms=8, zorder=2.5); cv.arrow((x0, 0), (x0, H + over), lw=.9, ms=8, zorder=2.5)
    w, h = text_size(xlab, fs); cv.text(W + over + 3, y0 + 1, xlab, fs, ha="left") if w < 34 else cv.text(W + over, y0 - 13, xlab, fs, va="top", ha="center" if w < 60 else "right")
    cv.text(x0 + 5, H + over - 1, ylab, fs, ha="left")
    for v, t in xt:
        p = float(fx(v))
        if abs(p - x0) > .5 or x0 < .5 and y0 > .5 and not origin: grid or cv.line([p, p], [y0, y0 + 3], lw=.7, deco=True); abs(p - x0) > .5 and t != "" and cv.text(p, y0 - 3.5, t, fs - 1, va="top")
    for v, t in yt:
        p = float(fy(v))
        if abs(p - y0) > .5: grid or cv.line([x0, x0 + 3], [p, p], lw=.7, deco=True); side = 1 if x0 > 1 and busy and busy(x0 - 5 - 5 * len(str(t)), x0 - 2, p) and not busy(x0 + 2, x0 + 5 + 5 * len(str(t)), p) else -1; t != "" and cv.text(x0 + 3.5 * side, p, t, fs - 1, ha="left" if side > 0 else "right")
    if origin: cv.text(x0 - 4, y0 - 4, origin, fs - (1 if origin in "0" else 0), ha="right", va="top")
    return fx, fy


# ================================================================ 波
def draw_wave(spec, out):
    """波形图与振动图由同一列波算出，两图必然相符。
    {"type":"wave","图":"波形","A":5,"波长":4,"周期":0.4,"方向":"右","时刻":0,"相位":0,"x范围":[0,8],"另画时刻":[0.1],"点":{"P":2},"单位":["m","cm"]}
    {"type":"wave","图":"振动","处":2, 其余同上,"t范围":[0,0.8]}
    y = A sin(2π(t/T ∓ x/λ) + 相位)；相位用度。“前沿”:x 表示 t=0 时波只传到该处（其外未振动）。
    程序给出点的振动方向、位移和波速。"""
    A, lam, T = spec["A"], spec["波长"], spec["周期"]; d = {"右": -1, "左": 1}[spec.get("方向", "右")]; ph = math.radians(spec.get("相位", 0)); front = spec.get("前沿"); v = lam / T; ux, uy = spec.get("单位", ["m", "cm"]); fs = spec.get("fontsize", 10); cv = Canvas()
    def y(x, t):
        x = np.asarray(x, float); z = A * np.sin(2 * math.pi * (t / T + d * x / lam) + ph)
        if front is not None: z = np.where((x - front) * -d <= v * t + 1e-9, z, 0)      # 波前之外静止
        return z
    vy = lambda x, t: 2 * math.pi * A / T * math.cos(2 * math.pi * (t / T + d * x / lam) + ph); W, H = spec.get("宽", 190), spec.get("高", 74); info = [f"波速 v = λ/T = {num(float(f'{v:.4g}'))} {ux}/s，频率 {num(float(f'{1 / T:.4g}'))} Hz"]
    tick = lambda lo, hi, s: [(i * s, num(round(i * s, 6))) for i in range(math.ceil(lo / s - 1e-9), math.floor(hi / s + 1e-9) + 1)]
    yt = [(A, num(A)), (-A, num(-A))] if spec.get("标数", True) else [(A, "A"), (-A, "$-A$")]
    if spec["图"] == "波形":
        lo, hi = spec.get("x范围", [0, 2 * lam]); t0 = spec.get("时刻", 0); fx, fy = axes(cv, (lo, hi), (-A * 1.15, A * 1.15), W, H, f"$x$/{ux}", f"$y$/{uy}", tick(lo, hi, spec.get("x刻度", lam / 4)) if spec.get("标数", True) else [(z, "") for z in np.arange(lo, hi, lam / 4)], yt, fs); X = np.linspace(lo, hi, 700); cv.line(fx(X), fy(y(X, t0)), lw=1.3, zorder=3)
        for t in spec.get("另画时刻", []): cv.line(fx(X), fy(y(X, t)), lw=1.1, ls=(0, (4, 2.4)), zorder=3)
        for n, x in (spec.get("点") or {}).items():
            Y = float(y(x, t0)); cv.dot((float(fx(x)), float(fy(Y))), 1.8); cv.text(float(fx(x)) + 7, float(fy(Y)) + 7, n, fs, bg="white"); w = vy(x, t0); still = front is not None and (x - front) * -d > v * t0 + 1e-9; info.append(f"{n}（x = {x} {ux}）在 t = {t0} s 时位移 {num(round(Y, 3))} {uy}，" + ("尚未起振" if still else "速度为零" if abs(w) < 1e-6 * A / T else "向上振动" if w > 0 else "向下振动"))
        if spec.get("标方向"): cv.arrow((W * .72, H + 5), (W * .72 + (26 if d < 0 else -26), H + 5), lw=1); cv.text(W * .72 + (36 if d < 0 else -36), H + 5, spec["标方向"] if isinstance(spec["标方向"], str) else "v", fs)
    elif spec["图"] == "振动":
        x = spec["处"]; lo, hi = spec.get("t范围", [0, 2 * T]); fx, fy = axes(cv, (lo, hi), (-A * 1.15, A * 1.15), W, H, "$t$/s", f"$y$/{uy}", tick(lo, hi, spec.get("t刻度", T / 4)) if spec.get("标数", True) else [(z, "") for z in np.arange(lo, hi, T / 4)], yt, fs); X = np.linspace(lo, hi, 900); cv.line(fx(X), fy([float(y(x, t)) for t in X]), lw=1.3, zorder=3); w = vy(x, lo); info.append(f"x = {x} {ux} 处质点在 t = {lo} s 时位移 {num(round(float(y(x, lo)), 3))} {uy}，" + ("向上振动" if w > 1e-9 else "向下振动" if w < -1e-9 else "速度为零"))
    else: raise ValueError("“图”写 波形 或 振动")
    return cv.save(out, spec.get("dpi", 400)), info


# ================================================================ 双波源干涉
def draw_interference(spec, out):
    """{"type":"interference","波源":[[-1.5,0],[1.5,0]],"波长":1,"圈数":5,"同相":true,"范围":[-4,4,0,5],"加强线":true,"点":{"P":[1,3]}}
    实线圆为波峰，虚线圆为波谷。程序算出各点路程差并判断加强或减弱。"""
    (a, b), lam = [np.array(s, float) for s in spec["波源"]], spec["波长"]; same = spec.get("同相", True); x0, x1, y0, y1 = spec.get("范围", [-4, 4, 0, 5]); k = spec.get("比例", 210 / (x1 - x0)); cv = Canvas(); fs = spec.get("fontsize", 10); info = []
    for j, s in enumerate((a, b)):
        for i in range(1, 2 * spec.get("圈数", 5) + 1):
            r = i * lam / 2; crest = (i % 2 == 0) == (same or j == 0); t = np.linspace(0, 2 * math.pi, 361); X, Y = s[0] + r * np.cos(t), s[1] + r * np.sin(t); m = (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1); xs, ys = np.where(m, X * k, np.nan), np.where(m, Y * k, np.nan)
            if m.any(): cv.ax.plot(xs, ys, lw=.8, color="k", ls="-" if crest else (0, (3.5, 2.4)), clip_on=False)[0]._deco = True; cv.grow((np.nanmin(xs), np.nanmin(ys)), (np.nanmax(xs), np.nanmax(ys)))
        cv.dot(s * k, 2.2); cv.text(s[0] * k, s[1] * k - 11, f"$S_{j + 1}$", fs, bg="white", over=True)
    if spec.get("加强线"):
        X, Y = np.meshgrid(np.linspace(x0, x1, 500), np.linspace(y0, y1, 300)); D = (np.hypot(X - a[0], Y - a[1]) - np.hypot(X - b[0], Y - b[1])) / lam + (0 if same else .5); fig = plt.figure(); n = int(np.hypot(*(a - b)) / lam); cs = plt.contour(X, Y, D, levels=[i for i in range(-n, n + 1)]); segs = [s for lv in cs.allsegs for s in lv]; plt.close(fig)
        for s in segs: cv.line(s[:, 0] * k, s[:, 1] * k, lw=1.3, color="#c00000", zorder=3)
    for n, p in (spec.get("点") or {}).items():
        p = np.array(p, float); cv.dot(p * k, 1.8); cv.text(p[0] * k + 7, p[1] * k + 7, n, fs, bg="white", over=True); d = abs(np.hypot(*(p - a)) - np.hypot(*(p - b))) / lam; e = (d if same else d + .5) % 1; w = "振动加强" if min(e, 1 - e) < .02 else "振动减弱" if abs(e - .5) < .02 else "介于加强与减弱之间"; info.append(f"{n}：路程差 = {d:.3f}λ，{w}")
        if w[0] == "介": guard.note(f"{n} 点既非加强点也非减弱点，若题目要判断，应挪动该点")
    return cv.save(out, spec.get("dpi", 400)), info
