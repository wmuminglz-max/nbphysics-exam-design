"""热学装置（gas）：汽缸、玻璃管液柱、U 形管。按长度比例画，并由受力平衡给出各段气体压强。"""
import math
import numpy as np
from . import guard
from .common import Canvas, num, text_size

LIQ = "#c9ced6"


def draw_gas(spec, out):
    """{"type":"gas","器":"汽缸","放置":"开口向上|开口向下|水平","室":[{"长":10,"标":"A"},{"长":6,"标":"B"}],"隔":["活塞","活塞"],"余长":4,"粗":8,"活塞标":["m, S"],"长标":["$L_1$","$L_2$"],"卡口":14,"加热丝":true,"弹簧":true,"重物":"M","外标":"$p_0$",
       "数据":{"p0":1.0e5,"m":[2],"S":1e-3,"g":10}}      室从封闭端排起；隔的第 i 项是第 i 室外侧的分隔：活塞、固定隔板、导热活塞
    {"type":"gas","器":"玻璃管","放置":"开口向上|开口向下|水平|倾斜","倾角":30,"段":[{"气":10,"标":"$l$"},{"汞":15,"标":"$h$"}],"余长":5,"p0":75}      段从封闭端排起，单位 cm，p0 为 cmHg
    {"type":"gas","器":"U形管","左":{"口":"闭","气":10,"标":"$l$"},"右":{"口":"开","气":18},"差标":"$h$","底":4,"p0":75}      气为管口（或封闭端）到液面的距离，两臂等高"""
    cv = Canvas(); fs = spec.get("fontsize", 10); f = {"汽缸": _cyl, "玻璃管": _tube, "U形管": _u}.get(spec["器"])
    if not f: raise ValueError("“器”写 汽缸、玻璃管 或 U形管")
    info = f(cv, spec, fs); return cv.save(out, spec.get("dpi", 400)), info


def _frame(spec, ang):
    """沿轴向 s、横向 w 的局部坐标 → 画布坐标。"""
    u = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))]); n = np.array([-u[1], u[0]]); return lambda s, w: u * s + n * w, u, n


def _cyl(cv, spec, fs):
    ang = {"开口向上": 90, "开口向下": -90, "水平": 0}[spec.get("放置", "开口向上")]; k = spec.get("比例", 6); W = spec.get("粗", 9) * k / 2; P, u, n = _frame(spec, ang); R = spec["室"]; div = spec.get("隔") or ["活塞"] * len(R); tot = sum(r["长"] for r in R) + spec.get("余长", 4); th = 7; info = []
    wall = [P(tot * k + th * sum(d != "无" for d in div), W), P(0, W), P(0, -W), P(tot * k + th * len(div), -W)]; end = tot * k + th * len(div); cv.line(*zip(P(end, W), P(0, W), P(0, -W), P(end, -W)), lw=2.2)
    if spec.get("绝热"): cv.poly([P(end, W + 4), P(-4, W + 4), P(-4, -W - 4), P(end, -W - 4), P(end, -W), P(0, -W), P(0, W), P(end, W)], fc="#dcdcdc", lw=.8, zorder=1.5)
    s = 0; tops = []
    for i, r in enumerate(R):
        a, b = s, s + r["长"] * k; c = P((a + b) / 2, 0); rng = np.random.default_rng(11 + i)
        if r.get("标"): cv.text(c[0], c[1], r["标"], fs)
        d = div[i] if i < len(div) else "活塞"
        if d != "无":
            q = [P(b, W - .8), P(b, -W + .8), P(b + th, -W + .8), P(b + th, W - .8)]; cv.poly(q, fc="#bdbdbd" if "活塞" in d else "#555", zorder=4)
            t = (spec.get("活塞标") or [])[i:i + 1]
            if t and t[0]: e = P(b + th / 2, -W - 6 if ang == 90 else W + 6); w, h = text_size(t[0], fs); cv.text(e[0] + (w / 2 if ang else 0), e[1] + (0 if ang else h / 2 + 2), t[0], fs) if ang == 90 else cv.text(e[0] + (w / 2 if ang else 0), e[1] + (0 if ang else h / 2), t[0], fs)
        L = (spec.get("长标") or [])[i:i + 1]
        if L and L[0]: cv.dim(tuple(P(a, W + 2)), tuple(P(b, W + 2)), L[0], 11, fs)
        tops.append((b, d)); s = b + (th if d != "无" else 0)
    if spec.get("卡口"):
        z = spec["卡口"] * k + th * sum(1 for b, d in tops if b < spec["卡口"] * k and d != "无"); [cv.poly([P(z, y * W), P(z, y * (W - 5)), P(z + 4, y * (W - 5)), P(z + 4, y * W)], fc="k", zorder=5) for y in (1, -1)]
        if spec["卡口"] < sum(r["长"] for r in R) - 1e-9: guard.issue("卡口画在活塞当前位置以内，活塞已越过卡口")
    if spec.get("加热丝"): y = [P(7, w) for w in np.linspace(-W * .5, W * .5, 60)]; cv.line([q[0] + u[0] * 3 * math.sin(j * .9) for j, q in enumerate(y)], [q[1] + u[1] * 3 * math.sin(j * .9) for j, q in enumerate(y)], lw=.9); [cv.line(*zip(P(7, y0), P(-9, y0)), lw=.9) for y0 in (-W * .5, W * .5)]
    if spec.get("弹簧"): b = tops[-1][0] + th; e = end + 16; cv.spring(P(b, 0), P(e, 0)); cv.line(*zip(P(e, -W * .8), P(e, W * .8)), lw=1.3); cv.hatch([P(e, W * .8), P(e, -W * .8)], -1)
    if spec.get("重物") and ang == 90: b = tops[-1][0] + th; cv.poly([P(b, 8), P(b, -8), P(b + 13, -8), P(b + 13, 8)], fc="white", zorder=5); c = P(b + 6.5, 0); cv.text(c[0], c[1], spec["重物"], fs - 1, fixed=True, over=True)
    if spec.get("杆"): b = tops[-1][0] + th; cv.poly([P(b, 2), P(b, -2), P(end + 20, -2), P(end + 20, 2)], fc="white", zorder=5); spec.get("力") and cv.vec(tuple(P(end + 21, 0)), tuple(u * 24), spec["力"], size=fs, color="r")
    if spec.get("外标"): c = P(end + 8, W * .55 if spec.get("弹簧") or spec.get("杆") else 0); cv.text(c[0], c[1], spec["外标"], fs)
    if ang == 0 and spec.get("地面", True): y = -W - (4.4 if spec.get("绝热") else 1.2); cv.line([-16, end + 12], [y, y], lw=1); cv.hatch([(-16, y), (end + 12, y)])
    if ang == 90 and spec.get("地面", True): y = -(4.4 if spec.get("绝热") else 1.2); cv.line([-W - 16, W + 16], [y, y], lw=1); cv.hatch([(-W - 16, y), (W + 16, y)])
    if ang == -90: cv.line([-W - 8, W + 8], [2, 2], lw=1); cv.hatch([(-W - 8, 2), (W + 8, 2)], -1)
    D = spec.get("数据")
    if D:
        p = D["p0"]; M = D.get("m") or [0] * len(R); g = D.get("g", 10); sg = {90: 1, -90: -1, 0: 0}[ang]; extra = D.get("M", 0)
        for i in range(len(R) - 1, -1, -1):
            if "固定" in div[i]: info.append(f"第 {i + 1} 室外侧为固定隔板，压强不能由活塞平衡求出"); break
            p += sg * (M[i] + (extra if i == len(R) - 1 else 0)) * g / D["S"]; info.append(f"活塞静止时，{guard._name(R[i].get('标') or f'第{i + 1}室')} 气体压强 = {p:.4g} Pa，体积 = {R[i]['长'] * 1e-2 * D['S']:.4g} m³（长度按 cm 计）")
        if p <= 0: guard.issue("算得气体压强不为正，活塞不可能静止")
    return info


def _tube(cv, spec, fs):
    pl = spec.get("放置", "开口向上"); ang = {"开口向上": 90, "开口向下": -90, "水平": 0, "倾斜": spec.get("倾角", 30)}[pl]; k = spec.get("比例", 4.2); W = 5.5; P, u, n = _frame(spec, ang); s = 0; G = spec["段"]; tot = sum(next(v for q, v in g.items() if q in ("气", "汞", "水")) for g in G) + spec.get("余长", 4); info = []
    for g in G:
        q = next((x for x in ("气", "汞", "水") if x in g), None)
        if not q: raise ValueError("每段写 {\"气\":长度} 或 {\"汞\":长度}")
        a, b = s, s + g[q] * k
        if q != "气": cv.poly([P(a, W), P(a, -W), P(b, -W), P(b, W)], fc=LIQ if q == "汞" else "#eef3f8", lw=.8, zorder=2)
        if g.get("标"): cv.dim(tuple(P(a, W)), tuple(P(b, W)), g["标"], 11, fs)
        if g.get("名"): c = P((a + b) / 2, -W - 8); cv.text(c[0], c[1], g["名"], fs)
        s = b
    cv.line(*zip(P(tot * k, W), P(0, W), P(0, -W), P(tot * k, -W)), lw=1.3, zorder=4)
    if pl == "倾斜": o = P(0, -W); cv.dash([o[0], o[0] + 46], [o[1], o[1]]); cv.arc(o, 24, 0, ang, label=spec.get("角标", "θ"), size=fs)
    if spec.get("总标"): cv.dim(tuple(P(0, -W)), tuple(P(tot * k, -W)), spec["总标"], -14, fs)
    p = spec.get("p0", 75); sv = math.sin(math.radians(ang))
    for g in reversed(G):
        if "汞" in g: p += g["汞"] * sv
        elif "水" in g: p += g["水"] * sv / 13.6
        else: info.append(f"气柱 {guard._name(g.get('标') or g.get('名') or num(g['气']))}（{num(g['气'])} cm）压强 = {p:.4g} cmHg")
    if p <= 0: guard.issue("气体压强算得不为正，汞柱不能这样静止")
    if spec.get("余长", 4) < 0: guard.issue("汞柱已超出管口")
    return info


def _u(cv, spec, fs):
    k = spec.get("比例", 4.4); L, R = spec["左"], spec["右"]; H = spec.get("臂高") or max(L["气"], R["气"]) + spec.get("底", 4) + 2; W, D = 5.5, 46; r1, r2 = D / 2 - W, D / 2 + W; info = []; yl, yr = (H - L["气"]) * k, (H - R["气"]) * k
    if min(yl, yr) <= 0: guard.issue("有一侧液面低于 U 形管底部，加大“臂高”")
    T = np.radians(np.linspace(180, 360, 60)); liq = [(-D / 2 - W, yl), *[(r2 * math.cos(t), r2 * math.sin(t)) for t in T], (D / 2 + W, yr), (D / 2 - W, yr), *[(r1 * math.cos(t), r1 * math.sin(t)) for t in T[::-1]], (-D / 2 + W, yl)]; cv.poly(liq, fc=LIQ, lw=.8, zorder=2); h = H * k
    out = [(-D / 2 - W, h), *[(r2 * math.cos(t), r2 * math.sin(t)) for t in T], (D / 2 + W, h)]; inn = [(-D / 2 + W, h), *[(r1 * math.cos(t), r1 * math.sin(t)) for t in T], (D / 2 - W, h)]; [cv.line(*zip(*q), lw=1.3, zorder=4) for q in (out, inn)]
    for s, a, y in ((-1, L, yl), (1, R, yr)):
        if a.get("口", "开") == "闭": cv.line([s * D / 2 - W, s * D / 2 + W], [h, h], lw=1.3, zorder=4)
        if a.get("标"): cv.dim((s * (D / 2 + W), y), (s * (D / 2 + W), h), a["标"], 12 if s < 0 else -12, fs)
        if a.get("名"): cv.text(s * D / 2, (y + h) / 2, a["名"], fs - 1, bg="white")
    if spec.get("差标") and abs(yl - yr) > 1:
        lo, hi = sorted((yl, yr)); x = 0; cv.dash([-D / 2 + W, D / 2 - W], [lo, lo], lw=.6) if abs(hi - lo) > 4 else 0; cv.dash([-D / 2 + W, D / 2 - W], [hi, hi], lw=.6); cv.dim((x, lo), (x, hi), spec["差标"], 0, fs, ext=False)
    p0 = spec.get("p0", 75); d = R["气"] - L["气"]
    if L.get("口", "开") == "闭" and R.get("口", "开") == "开": info.append(f"左侧封闭气体压强 = p0 − (左液面高出右液面 {num(d)}) = {num(p0 - d)} cmHg，气柱长 {num(L['气'])} cm")
    elif R.get("口", "开") == "闭" and L.get("口", "开") == "开": info.append(f"右侧封闭气体压强 = {num(p0 + d)} cmHg，气柱长 {num(R['气'])} cm")
    elif L.get("口", "开") == "开" and d: guard.issue("两端都开口时，同种液体静止后液面应相平")
    else: info.append(f"两侧封闭气体压强差 p右 − p左 = {num(d)} cmHg")
    return info
