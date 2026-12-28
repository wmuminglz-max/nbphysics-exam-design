"""曲线图（curve）与能级图（levels）。坐标轴带箭头、原点标 O，方格纸按真卷样式。"""
import math
import numpy as np
from . import guard
from .common import Canvas, num, text_size, BW_STYLES
from .optics import axes

SAFE = {k: getattr(np, k) for k in ("exp", "log", "log10", "sqrt", "sin", "cos", "tan", "arctan", "tanh", "abs", "where", "minimum", "maximum", "pi", "clip", "sign", "floor")}
MARK = {"叉": "x", "点": "o", "圈": "o", "十字": "+", "三角": "^"}


def _fn(e, x):
    try: return eval(compile(e, "<式>", "eval"), {"__builtins__": {}}, dict(SAFE, x=x)) * np.ones_like(x)
    except Exception as ex: raise ValueError(f"函数式“{e}”算不出来：{ex}。自变量写 x，乘号写 *，乘方写 **，可用 {'、'.join(SAFE)}")


def _ticks(v, lo, hi, nd=None):
    """刻度：步长数值、列表、{"值":[..],"标":[..]} 或 [] 不标。"""
    if v is None: return []
    if isinstance(v, dict): return list(zip(v["值"], [str(t) for t in v["标"]]))
    if isinstance(v, (int, float)):
        n = [i * v for i in range(math.ceil(lo / v - 1e-9), math.floor(hi / v + 1e-9) + 1)]; nd = max(0, -math.floor(math.log10(v) + 1e-9)) if nd is None else nd; nd = max(nd, len(f"{v:.8g}".partition(".")[2])); return [(x, num(x, nd)) for x in n]
    return [(x, num(x, nd) if not isinstance(x, (list, tuple)) else x[1]) if not isinstance(x, (list, tuple)) else (x[0], str(x[1])) for x in v]


def draw_curve(spec, out):
    """{"type":"curve","x":"v/(m·s^-1)","y":"F/N","x范围":[0,5],"y范围":[0,10],"x刻度":1,"y刻度":2,"宽":200,"高":140,
     "线":[{"式":"2*x","从":0,"到":4,"样":"实|虚|点","标":"甲","标在":0.8}, {"点":[[0,0],[1,2]],"光滑":true}],
     "数据":[{"x":[..],"y":[..],"记号":"叉|点|圈","拟合":"直线|过原点|不画"}],
     "方格":[0.5,1,5],"引线":[[2,4]],"面积":[{"线":0,"从":0,"到":2,"文字":"W"}],"竖线":[2],"横线":[4],"文字":[{"在":[1,2],"文字":"…"}],"点":{"P":[2,4]},"补画":"请在图中作图"}
    "坐标轴":"不画" 只留方格和图线（照片、频闪图用）；拟合线可写 "线范围":[从,到] 延长。
    方格 = [横向每大格, 纵向每大格, 每大格分几小格]。刻度可写步长、数值列表或 {"值":[1,2],"标":["$t_1$","$t_2$"]}。
    不从零开始的坐标轴写 "原点":"" 或在刻度里标出起点值，程序会提示。数据点按图面精度给出直线拟合结果，供核对答案。"""
    X, Y = spec["x范围"], spec["y范围"]; spec.setdefault("x", ""); spec.setdefault("y", ""); W, H = spec.get("宽", 170), spec.get("高", 125); fs = spec.get("fontsize", 10); cv = Canvas(); info = []; g = spec.get("方格")
    xt, yt = _ticks(spec.get("x刻度"), *X, spec.get("x小数")), _ticks(spec.get("y刻度"), *Y, spec.get("y小数")); zero = X[0] <= 0 <= X[1] and Y[0] <= 0 <= Y[1]; org = spec.get("原点", ("O" if not g else "0") if zero else "")
    if not zero:      # 起点不为零时，把起点数值标出来
        for t, z, nm in ((xt, X[0], "横"), (yt, Y[0], "纵")):
            if z > 0: guard.note(f"{nm}轴从 {num(z)} 开始，不是 0；题目求截距时要写明，学生易误读")
    def xy(s):
        if "式" in s: x = np.linspace(s.get("从", X[0]), s.get("到", X[1]), 600); return x, _fn(s["式"], x)
        P = np.array(s["点"], float); x, y = P[:, 0], P[:, 1]
        if s.get("光滑") and len(x) > 2: from scipy.interpolate import PchipInterpolator as Q; z = np.linspace(x[0], x[-1], 400); x, y = z, Q(P[:, 0], P[:, 1])(z)
        return x, y
    curves = [xy(s) for s in spec.get("线", [])]
    def busy(a, b, p):      # 纵轴刻度数字的位置上有没有图线经过
        u = X[0] + np.linspace(a, b, 12) / W * (X[1] - X[0])
        return any(((lambda v: np.abs((v - Y[0]) / (Y[1] - Y[0]) * H - p) < 6)(np.interp(u, x, y, np.nan, np.nan))).any() for x, y in curves if len(x) > 1 and (np.diff(x) > 0).all())
    bare = spec.get("坐标轴") == "不画"
    fx, fy = axes(cv, X, Y, W, H, guard.axis_title(spec["x"]), guard.axis_title(spec["y"]), [t for t in xt if not (abs(t[0] - X[0]) < 1e-12 and X[0] != 0)], [t for t in yt if not (abs(t[0] - Y[0]) < 1e-12 and Y[0] != 0)], fs, org, g, over=spec.get("出头", 14), busy=busy, bare=bare)
    if not zero and X[0] == 0 and xt: cv.text(0, -3.5, "0", fs - 1, va="top")
    if X[0] > 0 and any(abs(t[0] - X[0]) < 1e-12 for t in xt): cv.text(0, -3.5, num(X[0], None) if not isinstance(spec.get("x刻度"), (int, float)) else next(t[1] for t in xt if abs(t[0] - X[0]) < 1e-12), fs - 1, va="top")
    if Y[0] > 0 and any(abs(t[0] - Y[0]) < 1e-12 for t in yt): cv.text(-3.5, 0, next(t[1] for t in yt if abs(t[0] - Y[0]) < 1e-12), fs - 1, ha="right")
    lines, labs = [], []; px = lambda a, b: (fx(a), fy(b)); xaxis = float(fy(min(max(0, Y[0]), Y[1]))); yaxis = float(fx(min(max(0, X[0]), X[1])))
    for i, s in enumerate(spec.get("线", [])):
        x, y = curves[i]
        tol = .004 * (Y[1] - Y[0]); ok = (y >= Y[0] - tol) & (y <= Y[1] + tol) & (x >= X[0] - 1e-9) & (x <= X[1] + 1e-9)
        if not ok.all(): guard.note(f"第 {i + 1} 条线有一部分超出坐标范围，已截去")
        if not ok.any(): guard.issue(f"第 {i + 1} 条线完全在坐标范围之外"); continue
        ls = {"实": "-", "虚": (0, (4, 2.4)), "点": (0, (1, 1.8))}[s.get("样", "实")]; xs, ys = np.where(ok, fx(x), np.nan), np.where(ok, fy(y), np.nan)
        cv.ax.plot(xs, ys, lw=s.get("粗", 1.3), color=s.get("色", "k"), ls=ls, clip_on=False, zorder=3, solid_joinstyle="round"); lines.append((x, y)); cv.grow((np.nanmin(xs), np.nanmin(ys)), (np.nanmax(xs), np.nanmax(ys)))
        if s.get("标"): labs.append((i, len(lines) - 1, s, ok))
    seg = [np.c_[fx(x), fy(y)] for x, y in lines]
    for i, li, s, ok in labs:
            x, y = lines[li]; j = np.flatnonzero(ok); j = j[int(s.get("标在", 1) * (len(j) - 1))]; a, b = float(fx(x[j])), float(fy(y[j])); q = {"上": (0, 9), "下": (0, -9), "右": (9, 0), "左": (-9, 0)}.get(s.get("字位", "右" if s.get("标在", 1) >= 1 else "上")); w, _ = text_size(s["标"], fs); c = np.array((a + q[0] * .6 + (w / 2 if q[0] > 0 else -w / 2 if q[0] < 0 else 0), b + q[1])); cv.text(c[0], c[1], s["标"], fs)
            dist = lambda P: np.hypot(*(P - c).T).min(); near = [t for t in range(len(seg)) if t != li and dist(seg[t]) < dist(seg[li]) + 2]
            if near and s.get("标在", 1) < 1 or near and dist(seg[near[0]]) < dist(seg[li]) - 1: guard.issue(f"标签“{guard._name(s['标'])}”离另一条线更近，容易认错。改 \"标在\"（0~1）或 \"字位\"（上、下、左、右）")
    for a in spec.get("面积", []):
        x, y = lines[a["线"]]; m = (x >= a["从"] - 1e-12) & (x <= a["到"] + 1e-12); xx = np.r_[a["从"], x[m], a["到"]]; yy = np.r_[np.interp(a["从"], x, y), y[m], np.interp(a["到"], x, y)]; import matplotlib.pyplot as plt; p = plt.Polygon(np.vstack([np.c_[fx(xx), fy(yy)], [float(fx(a["到"])), xaxis], [float(fx(a["从"])), xaxis]]), closed=True, fc="#e3e3e3", ec="none", lw=0, zorder=1); p._deco = True; cv.ax.add_patch(p); S = float(np.sum((yy[1:] + yy[:-1]) / 2 * np.diff(xx))); info.append(f"面积（{num(a['从'])} 到 {num(a['到'])}）= {S:.4g}")
        if a.get("文字"): c = (a["从"] + a["到"]) / 2; cv.text(float(fx(c)), (float(fy(np.interp(c, x, y))) + xaxis) / 2, a["文字"], fs)
    for q in spec.get("数据", []):
        x, y = np.array(q["x"], float), np.array(q["y"], float); mk = q.get("记号", "叉"); cv.ax.plot(fx(x), fy(y), MARK[mk], ms=5 if mk != "点" else 3.6, mfc="k" if mk in ("点", "三角") else "none", mec="k", mew=.9, clip_on=False, zorder=5); cv.grow(*[(float(fx(a)), float(fy(b))) for a, b in zip(x, y)])
        if any((x < X[0]) | (x > X[1]) | (y < Y[0]) | (y > Y[1])): guard.issue("有数据点落在坐标范围外")
        if g:
            sx, sy = g[0] / g[2], g[1] / g[2]; off = [i + 1 for i, (a, b) in enumerate(zip(x, y)) if abs(((a - X[0]) / sx * 2) % 1 - .5) < .2 and False]
        f0 = q.get("拟合")
        if len(x) > 1 and f0:
            k, b = (float((x * y).sum() / (x * x).sum()), 0.) if f0 == "过原点" else map(float, np.polyfit(x, y, 1)); r = y - (k * x + b); info.append(f"数据拟合：斜率 {k:.4g}，纵截距 {b:.4g}" + (f"，横截距 {-b / k:.4g}" if b and k else "") + f"；最大偏离 {np.abs(r).max():.2g}")
            if np.abs(r).max() > .04 * (Y[1] - Y[0]) and not q.get("有坏点"): guard.note("有数据点明显偏离直线，若是故意设置的坏点请写 \"有坏点\": true，并让题目用到它")
            if f0 != "不画": lo, hi = q.get("线范围", [max(X[0], x.min() - .06 * (X[1] - X[0])) if f0 != "过原点" else 0, min(X[1], x.max() + .06 * (X[1] - X[0]))]); cv.line(fx([lo, hi]), fy([k * lo + b, k * hi + b]), lw=1.1, zorder=3)
        elif len(x) > 2: k, b = map(float, np.polyfit(x, y, 1)); info.append(f"（未画拟合线）若作直线：斜率 {k:.4g}，纵截距 {b:.4g}")
    for a, b in spec.get("引线", []): p, q = float(fx(a)), float(fy(b)); cv.dash([yaxis, p], [q, q], lw=.7); cv.dash([p, p], [xaxis, q], lw=.7)
    for a in spec.get("竖线", []): p = float(fx(a)); cv.dash([p, p], [0, H], lw=.7)
    for b in spec.get("横线", []): p = float(fy(b)); cv.dash([0, W], [p, p], lw=.7)
    for n, (a, b) in (spec.get("点") or {}).items(): p, q = float(fx(a)), float(fy(b)); cv.dot((p, q), 1.7); cv.text(p + 7, q + 7, n, fs)
    for t in spec.get("文字", []): cv.text(float(fx(t["在"][0])), float(fy(t["在"][1])), t["文字"], t.get("号", fs), bg="white" if g else None)
    if spec.get("补画"): cv.text(W / 2, H * .9, spec["补画"], fs - 1, bg="white")
    if g and W * g[0] / (X[1] - X[0]) / g[2] < 3: guard.issue("方格太密，印出来看不清，减少每大格的小格数或加大图幅")
    return cv.save(out, spec.get("dpi", 400)), info


def draw_levels(spec, out):
    """能级图：{"type":"levels","原子":"H"} 按 −13.6/n² eV 自动给出；"He+" 按 4 倍；其他原子写 "能级":[["1","-10.4"],["2","-5.5"],…]（自下而上，数值写字符串可保留有效数字）。
    "跃迁":[{"从":4,"到":2,"标":"a"}]（序号从 1 起），"最高":5，"示连续":true，"比例":false 时按等间距示意。程序给出各跃迁光子能量与波长，并列出一群、一个原子的谱线条数。"""
    fs = spec.get("fontsize", 10); cv = Canvas(); Z = {"H": 1, "He+": 2, "Li2+": 3}.get(spec.get("原子")); W = spec.get("宽", 150); H = spec.get("高", 130); info = []
    if spec.get("能级"): L = [(str(n), str(e), float(e)) for n, e in spec["能级"]]
    elif Z: N = spec.get("最高", 5); L = [(str(n), f"{-13.6 * Z * Z / n ** 2:.2f}" if n > 1 else f"{-13.6 * Z * Z:.1f}", -13.6 * Z * Z / n ** 2) for n in range(1, N + 1)] + ([("∞", "0", 0.)] if spec.get("示连续", True) else [])
    else: raise ValueError("写 \"原子\":\"H\"（或 He+、Li2+），或用 \"能级\" 列出各能级")
    if any(b[2] <= a[2] for a, b in zip(L, L[1:])): guard.issue("能级要自下而上、由低到高排列")
    if spec.get("比例"): lo, hi = L[0][2], L[-1][2]; Yp = [(e - lo) / (hi - lo) * H for *_, e in L]
    else:      # 教材画法：第一、二能级间距最大，向上逐渐变密
        g = [1.0 * .62 ** i for i in range(len(L) - 1)]; g = [max(x, .2) for x in g]; c = np.r_[0, np.cumsum(g)]; Yp = list(c / c[-1] * H)
    for i in range(1, len(Yp)): Yp[i] = max(Yp[i], Yp[i - 1] + fs * 1.05)
    top = Yp[-1] + 13; cv.text(-16, top + 2, spec.get("左标题", "$n$"), fs); cv.text(W + 22, top + 2, spec.get("右标题", "$E$/eV"), fs)
    for (n, t, e), y in zip(L, Yp): cv.line([0, W], [y, y], lw=1, ls=(0, (4, 2.4)) if n == "∞" else "-"); cv.text(-16, y, n if n.isdigit() or n == "∞" else n, fs, fixed=True); cv.text(W + 38, y, t.replace("-", "−"), fs, ha="right", fixed=True)
    J = spec.get("跃迁", []); h_c = 1239.84
    for i, j in enumerate(J):
        a, b = j["从"] - 1, j["到"] - 1
        if max(a, b) >= len(L) or min(a, b) < 0: raise ValueError(f"跃迁 {j['从']}→{j['到']} 超出能级个数 {len(L)}")
        x = W * (i + 1) / (len(J) + 1); cv.arrow((x, Yp[a]), (x, Yp[b]), lw=1, ms=8); d = L[a][2] - L[b][2]; info.append(f"{j.get('标', '')} {L[a][0]}→{L[b][0]}：{'放出' if d > 0 else '吸收'} {abs(d):.3g} eV，λ = {h_c / abs(d):.4g} nm")
        if j.get("标"): cv.text(x + 7, (Yp[a] + Yp[b]) / 2, j["标"], fs, bg="white")
    for *_, y, (n, t, e) in ((y, l) for y, l in zip(Yp, L)): pass
    m = max([j["从"] for j in J] or [0])
    if m > 1 and Z: info.append(f"一群处于 n = {m} 的原子最多放出 {m * (m - 1) // 2} 种频率的光，一个原子最多 {m - 1} 种")
    return cv.save(out, spec.get("dpi", 400)), info
