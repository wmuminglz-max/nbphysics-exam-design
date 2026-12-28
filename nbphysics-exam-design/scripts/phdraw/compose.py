"""多图组合与局部放大（panel）、自由拼装（scene）。"""
import math, os, re, sys, tempfile
import numpy as np
import matplotlib.pyplot as plt
from . import guard
from .common import Canvas, text_size

FILL = {"白": "white", "灰": "#d9d9d9", "浅灰": "#efefef", "深灰": "#9a9a9a", "黑": "#222222", "水": "#eef1f4", "无": "none"}
HATCH = {"斜线": "////", "反斜线": "\\\\\\\\", "点": "....", "网格": "++++", "交叉": "xxxx"}


def _face(v):
    if v is None: return dict(fc="white")
    if v in FILL: return dict(fc=FILL[v])
    if v in HATCH: return dict(fc="white", hatch=HATCH[v])
    if str(v).startswith("#"): return dict(fc=v)
    raise ValueError(f"填充“{v}”不认识，可写：{'、'.join(list(FILL) + list(HATCH))}")


def _sub(spec, cv, cx, cy, scale=1.0):
    """把另一张图的说明书画出来贴到 (cx, cy)，返回外框（磅）。各图同一字号，拼起来大小一致。"""
    import draw
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "s.png"); q = guard.wrap(spec); had = q.get("dpi"); q["dpi"] = 600; size = draw.render(q, p)[0]; a = plt.imread(p)
        if had is None: dict.pop(q, "dpi")
        else: q["dpi"] = had
    w, h = size[0] / 2.54 * 72 * scale, size[1] / 2.54 * 72 * scale
    cv.ax.imshow(a, extent=(cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2), aspect="auto", zorder=1.2, interpolation="antialiased"); cv.grow((cx - w / 2, cy - h / 2), (cx + w / 2, cy + h / 2))
    return cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2


def _zoom(cv, x, y, r, b):
    """(x, y, r) 处画虚线圆，用两条切线连到方框 b。"""
    cv.patch(plt.Circle((x, y), r, fc="none", ec="k", lw=.9, ls=(0, (3, 1.8)), zorder=9), [(x - r, y - r), (x + r, y + r)])
    side = min((("l", b[0] - x), ("r", x - b[2]), ("b", b[1] - y), ("t", y - b[3])), key=lambda t: -t[1])[0]
    E = {"l": [(b[0], b[3]), (b[0], b[1])], "r": [(b[2], b[3]), (b[2], b[1])], "b": [(b[0], b[1]), (b[2], b[1])], "t": [(b[0], b[3]), (b[2], b[3])]}[side]
    for k, (ex, ey) in enumerate(E):
        d = math.hypot(ex - x, ey - y); base = math.atan2(ey - y, ex - x); off = math.acos(min(1, r / d)); c = [base + off, base - off]
        t = max(c, key=lambda t: (math.sin(t) if side in "lr" else -math.cos(t)) * (1 if k == 0 else -1)); cv.line([x + r * math.cos(t), ex], [y + r * math.sin(t), ey], lw=.7, ls=(0, (3, 1.8)), zorder=8, deco=True)


def draw_panel(spec, out):
    """多图组合：{"type":"panel","图":[{…},{…}],"编号":"ABCD|甲乙|(a)(b)|图1图2|图甲图乙|无","每行":2,"放大":{"从":0,"圆":[0.7,0.5,16],"到":1},"箭头":[{"从":0,"到":1,"文字":"放大"}]}
    每个子图就是一份普通说明书，可另写 "图名"。放大里的圆心用占子图宽、高的比例。"""
    F = spec["图"]; cv = Canvas(); fs = spec.get("fontsize", 10); lab = spec.get("编号", "ABCD"); G = spec.get("间距", 20)
    if not isinstance(F, list) or len(F) < 2: raise ValueError("“图”要写两份或两份以上的说明书")
    names = {"ABCD": [chr(65 + i) for i in range(26)], "甲乙": list("甲乙丙丁戊己庚辛"), "(a)(b)": [f"({chr(97 + i)})" for i in range(26)], "图1图2": [f"图{i + 1}" for i in range(26)], "图甲图乙": ["图" + c for c in "甲乙丙丁戊己庚辛"], "无": [""] * 26}.get(lab if isinstance(lab, str) else None) or list(lab)
    if len(names) < len(F): raise ValueError(f"有 {len(F)} 幅图，“编号”只给了 {len(names)} 个")
    import draw
    from matplotlib import image
    with tempfile.TemporaryDirectory() as d:
        im = []
        for i, f in enumerate(F):
            p = os.path.join(d, f"{i}.png"); had = dict.get(f, "dpi"); f["dpi"] = 600; sz = draw.render(f, p)[0]; im.append((image.imread(p), sz[0] / 2.54 * 72, sz[1] / 2.54 * 72))
            if had is None: dict.pop(f, "dpi")
    n = spec.get("每行")
    if not n:                                           # 能并排就并排，否则对半分行
        n = len(F) if sum(w for _, w, _ in im) + G * (len(F) - 1) <= 480 else max(1, math.ceil(len(F) / 2))
    rows = [list(range(i, min(i + n, len(F)))) for i in range(0, len(F), n)]; colw = [max(im[r[c]][1] for r in rows if c < len(r)) for c in range(n)]; B = {}; y = 0
    zm = spec.get("放大"); ars = spec.get("箭头", []); gaps = [G] * n
    for a in ars:
        if a["到"] == a["从"] + 1 and a["从"] % n != n - 1: gaps[a["从"] % n] = max(G, 34, text_size(a.get("文字", ""), fs - 1)[0] + 16)
    if zm: gaps[min(zm["从"], zm["到"]) % n] = max(gaps[min(zm["从"], zm["到"]) % n], 30)
    for r in rows:
        H = max(im[i][2] for i in r); x = 0; low = y - H
        for c, i in enumerate(r):
            a, w, h = im[i]; cx = x + colw[c] / 2; b = B[i] = (cx - w / 2, low + (H - h) / 2 if spec.get("对齐") == "中" else low, cx + w / 2, (low + (H - h) / 2 if spec.get("对齐") == "中" else low) + h)
            cv.ax.imshow(a, extent=(b[0], b[2], b[1], b[3]), aspect="auto", zorder=1.2, interpolation="antialiased"); cv.grow(b[:2], b[2:]); x += colw[c] + gaps[c]
            t = " ".join(s for s in ("\\raw" + names[i] if names[i] else "", str(F[i].get("图名") or "")) if s)
            if t: cv.text(cx, low - (7 if zm else 3), t, fs, va="top", fixed=True)
        y = low - 14 - (18 if any(names[i] or F[i].get("图名") for i in r) else 0)
    if zm:
        a, b = B[zm["从"]], B[zm["到"]]; fx, fy, rr = zm["圆"]; b = (b[0] - 3, b[1] - 3, b[2] + 3, b[3] + 3)
        cv.patch(plt.Rectangle(b[:2], b[2] - b[0], b[3] - b[1], fc="none", ec="k", lw=.9, ls=(0, (3, 1.8)), zorder=8), [b[:2], b[2:]]); _zoom(cv, a[0] + fx * (a[2] - a[0]), a[1] + fy * (a[3] - a[1]), rr, b)
    for a in ars:
        p, q = B[a["从"]], B[a["到"]]; my = (max(p[1], q[1]) + min(p[3], q[3])) / 2; cv.arrow((p[2] + 4, my), (q[0] - 4, my), lw=1.1)
        if a.get("文字"): cv.text((p[2] + q[0]) / 2, my + 4, a["文字"], fs - 1, va="bottom")
    w, h = cv.save(out, spec.get("dpi", 400))
    return (w, h), None


# ---------- 自由拼装 ----------
def _anchor(R, s, toward=None):
    """"a" → 自动取边界点；"a.right" → 指定边；"a@0.3,0.7" → 外框内比例点；[x, y] → 坐标。"""
    if isinstance(s, (list, tuple)): return tuple(map(float, s))
    n, _, side = str(s).partition("."); m, _, fr = n.partition("@")
    if fr or "@" in str(s): m, _, fr = str(s).partition("@"); n = m
    if (m if fr else n) not in R: raise ValueError(f"箭头指向的“{s}”不存在，已有的 id：{'、'.join(R) or '无'}")
    x0, y0, x1, y1, round_ = R[m if fr else n]; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if fr: fx, fy = map(float, fr.split(",")); return x0 + fx * (x1 - x0), y0 + fy * (y1 - y0)
    if side: return {"left": (x0, cy), "右": (x1, cy), "right": (x1, cy), "左": (x0, cy), "top": (cx, y1), "上": (cx, y1), "bottom": (cx, y0), "下": (cx, y0), "center": (cx, cy), "中": (cx, cy)}[side]
    if toward is None: return cx, cy
    dx, dy = toward[0] - cx, toward[1] - cy; hw, hh = (x1 - x0) / 2, (y1 - y0) / 2
    if not (dx or dy): return cx, cy
    k = 1 / math.hypot(dx / hw, dy / hh) if round_ else min(hw / abs(dx) if dx else 9e9, hh / abs(dy) if dy else 9e9); return cx + dx * k, cy + dy * k


def _link(cv, R, a, b, text="", fs=9.5, bend=0, dash=False, both=False, rev=False, side=None, gap=3, lw=1.0, ms=8, under=None, slot=None):
    """从 a 到 b 画箭头并写字；字放在箭头旁边。"""
    pa, pb = _anchor(R, a), _anchor(R, b); p, q = np.array(_anchor(R, a, pb)), np.array(_anchor(R, b, pa)); d = q - p; L = math.hypot(*d) or 1; u = d / L; nrm = np.array([-u[1], u[0]])
    if slot: p, q = p + nrm * slot, q + nrm * slot
    p, q = p + u * gap, q - u * gap; cv.arrow(tuple(p), tuple(q), lw=lw, rad=bend, ls=(0, (3, 2)) if dash else "-", style="<|-|>" if both else "-|>", dbl=rev, ms=ms)
    mid = (p + q) / 2 + .5 * bend * np.array([d[1], -d[0]]); up = nrm if nrm[1] > 1e-6 or abs(nrm[1]) <= 1e-6 and nrm[0] > 0 else -nrm
    if bend: up = np.array([d[1], -d[0]]) * bend; up = up / math.hypot(*up)
    if slot: up = nrm
    if side: up = np.array({"上": (0, 1), "下": (0, -1), "左": (-1, 0), "右": (1, 0)}[side], float)
    for t, v in ((text, up), (under, -up)):
        if not t: continue
        w, h = text_size(t, fs); o = mid + v * (abs(v[0]) * w / 2 + abs(v[1]) * h / 2 + 3.5); cv.text(o[0], o[1], t, fs)


def _clear(R, O, e):
    """箭头若穿过别的元素，换一个弯度绕开；绕不开就报出来。"""
    a, b, want = e["从"], e["到"], e.get("弯", 0); pa, pb = _anchor(R, a), _anchor(R, b); p, q = np.array(_anchor(R, a, pb)), np.array(_anchor(R, b, pa)); own = {str(s).split(".")[0].split("@")[0] for s in (a, b) if isinstance(s, str)}; t = np.linspace(.04, .96, 60)[:, None]
    def inside(B): return any(B[0] < (o[0] + o[2]) / 2 < B[2] and B[1] < (o[1] + o[3]) / 2 < B[3] for i in own if (o := R.get(i)))   # 端点元素就在这个层里（膜中的离子），穿过它是应当的
    def hit(bend):
        d = q - p; c = (p + q) / 2 + bend * np.array([d[1], -d[0]]); C = (1 - t) ** 2 * p + 2 * t * (1 - t) * c + t ** 2 * q
        for (x0, y0, x1, y1, rd), i, nm in O:
            if i in own or not rd and inside((x0, y0, x1, y1)): continue
            if rd: m = np.hypot(C[:, 0] - (x0 + x1) / 2, C[:, 1] - (y0 + y1) / 2) < (x1 - x0) / 2 - 1
            else: m = (C[:, 0] > x0 + 1) & (C[:, 0] < x1 - 1) & (C[:, 1] > y0 + 1) & (C[:, 1] < y1 - 1)
            if m.any() and not m.all() and not (isinstance(a, list) and m[0] or isinstance(b, list) and m[-1]): return nm      # 端点写坐标时，落在图形内是有意的
    first = hit(want)
    if not first: return want
    for v in (-want, .2, -.2, .35, -.35, .5, -.5, .7, -.7):
        if not hit(v): return v
    guard.issue(f"从“{a}”到“{b}”的箭头穿过“{first}”，挪动元素或写明端点（如 \"{a}.top\"）"); return want


def draw_scene(spec, out):
    """自由拼装，用来画样例里没有的图（新装置、微观过程、信号流程）。坐标单位为磅（1 cm≈28），x、y 都是中心。
    {"type":"scene","元素":[
      {"画":"框","id":"a","x":0,"y":0,"w":80,"h":40,"文字":"检测器","填充":"灰","圆角":true},
      {"画":"圆","id":"b","x":150,"y":0,"r":14,"文字":"P"},
      {"画":"粒子","x":0,"y":60,"w":80,"h":40,"n":20,"r":4,"填充":"深灰"},
      {"画":"箭头","从":"a","到":"b","文字":"光","弯":0.2,"虚线":false},
      {"画":"折线","点":[[0,0],[10,20]],"虚线":true},
      {"画":"文字","x":0,"y":90,"文字":"狭缝"},
      {"画":"图","id":"c","x":0,"y":0,"图":{另一份说明书}},
      {"画":"弹簧","点":[[0,0],[60,0]]},   {"画":"墙","点":[[0,0],[0,40]],"侧":"左"},   {"画":"矢量","点":[0,0],"向":[30,0],"文字":"F"},
      {"画":"电荷","x":0,"y":0,"号":"+"},   {"画":"磁铁","x":0,"y":0,"w":60,"h":16,"极":"NS"},   {"画":"线圈","x":0,"y":0,"w":60,"h":26,"匝":6,"轴":"横|竖"},
      {"画":"放大","圆":[0,0,12],"到":"c"},
      {"画":"空","id":"k","x":0,"y":0,"w":60,"h":20,"文字":"①"}]}
    “空”画虚线框，留给学生填写或补画。"""
    cv = Canvas(); fs = spec.get("fontsize", 10); R = {}; O = []; late = []; plt.rcParams["hatch.linewidth"] = .5
    for k, e in enumerate(spec["元素"]):
        t = e["画"]; i = e.get("id"); z = 2 + k * .01
        if t in ("箭头", "放大"): late.append((t, e)); continue
        if t in ("框", "层", "空"):
            x, y = e["x"], e["y"]; tw, th = text_size(e["文字"], e.get("号", fs)) if e.get("文字") else (0, 0)
            if tw > e.get("w", 999) - 2 and e.get("字位", "中") == "中" and all("\u4e00" <= c <= "\u9fff" for c in e["文字"]) and len(e["文字"]) * e.get("号", fs) * 1.35 < e.get("h", 0): e["文字"] = "\n".join(e["文字"]); tw, th = text_size(e["文字"], e.get("号", fs))  # 窄而高的层，汉字竖排
            w, h = e.get("w", tw + 14), e.get("h", th + 10)
            if tw > w - 2 and e.get("字位", "中") == "中" : guard.issue(f"“{e['文字']}”比所在的框宽，把 w 加到 {tw + 10:.0f} 以上")
            kw = dict(_face(e.get("填充")), ec="k", lw=e.get("粗", 1), ls=(0, (3, 2)) if t == "空" or e.get("虚线") else "-", zorder=z)
            from matplotlib.patches import FancyBboxPatch
            cv.patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle=f"round,pad=0,rounding_size={min(w, h) * .22}", **kw) if e.get("圆角") else plt.Rectangle((x - w / 2, y - h / 2), w, h, **kw), [(x - w / 2, y - h / 2), (x + w / 2, y + h / 2)])
            if e.get("文字"):
                pos = e.get("字位", "中"); q = {"中": (x, y, "center", "center"), "上": (x, y + h / 2 + 3, "center", "bottom"), "下": (x, y - h / 2 - 3, "center", "top"), "左": (x - w / 2 - 4, y, "right", "center"), "右": (x + w / 2 + 4, y, "left", "center")}[pos]
                cv.text(q[0], q[1], e["文字"], e.get("号", fs), ha=q[2], va=q[3], bg="white" if e.get("填充") in HATCH and pos == "中" else None, fixed=pos == "中")
            box = (x - w / 2, y - h / 2, x + w / 2, y + h / 2, 0)
        elif t == "圆":
            x, y = e["x"], e["y"]; r = e.get("r") or max(text_size(e.get("文字", "") or "", fs)) / 2 + 4; cv.patch(plt.Circle((x, y), r, **_face(e.get("填充")), ec="k", lw=e.get("粗", 1), ls=(0, (3, 2)) if e.get("虚线") else "-", zorder=z), [(x - r, y - r), (x + r, y + r)])
            if e.get("文字"): cv.text(x, y, e["文字"], e.get("号", fs), fixed=True, bg="white" if not e.get("填充") or e["填充"] == "白" else None)
            box = (x - r, y - r, x + r, y + r, 1)
        elif t == "粒子":
            x, y, w, h, r = e["x"], e["y"], e["w"], e["h"], e.get("r", 4); rng = np.random.default_rng(e.get("seed", 7)); Q = []; n = e.get("n", 20)
            for _ in range(8000):
                if len(Q) >= n: break
                p = np.array([x + rng.uniform(-1, 1) * (w / 2 - r), y + rng.uniform(-1, 1) * (h / 2 - r)])
                if all(math.hypot(*(p - q)) >= 2 * r * e.get("松", 1.05) for q in Q): Q.append(p)
            if len(Q) < n: guard.note(f"粒子放不下 {n} 个，画了 {len(Q)} 个")
            for p in Q: cv.patch(plt.Circle(p, r, **_face(e.get("填充", "灰")), ec="k", lw=.7, zorder=z), [p - r, p + r]); e.get("符号") and cv.text(p[0], p[1], e["符号"], max(5.5, r * 1.3), fixed=True, over=True)
            box = (x - w / 2, y - h / 2, x + w / 2, y + h / 2, 0)
        elif t == "折线":
            P = e["点"]; xs, ys = zip(*P)
            if e.get("封闭"): cv.patch(plt.Polygon(P, closed=True, **_face(e.get("填充")), ec="k", lw=e.get("粗", 1), zorder=z), P)
            else: cv.line(xs, ys, lw=e.get("粗", 1), ls=(0, (3, 2)) if e.get("虚线") else "-", zorder=z)
            box = (min(xs), min(ys), max(xs), max(ys), 0)
        elif t == "文字":
            w, h = cv.text(e["x"], e["y"], e["文字"], e.get("号", fs), ha={"左": "left", "右": "right"}.get(e.get("对齐"), "center")); x = e["x"] + {"左": w / 2, "右": -w / 2}.get(e.get("对齐"), 0); box = (x - w / 2 - 2, e["y"] - h / 2 - 2, x + w / 2 + 2, e["y"] + h / 2 + 2, 0)
        elif t == "弹簧": P = e["点"]; cv.spring(*P, n=e.get("圈"), w=e.get("宽", 4.2)); xs, ys = zip(*P); box = (min(xs) - 4, min(ys) - 4, max(xs) + 4, max(ys) + 4, 0)
        elif t == "墙":
            P = e["点"]; cv.line(*zip(*P), lw=1.2); d = np.subtract(P[-1], P[0]); v = {"左": (-1, 0), "右": (1, 0), "上": (0, 1), "下": (0, -1)}[e.get("侧", "下")]; m = np.dot((d[1], -d[0]), v)      # 右手一侧为 1
            if abs(m) < 1e-9: raise ValueError(f"墙的走向与“侧”平行，“侧”应写墙背后的方向")
            cv.hatch(P, 1 if m > 0 else -1); xs, ys = zip(*P); box = (min(xs) - 3, min(ys) - 3, max(xs) + 3, max(ys) + 3, 0)
        elif t == "矢量": p, d = e["点"], e["向"]; cv.vec(p, d, e.get("文字"), color=e.get("色", "k"), side=e.get("字位")); box = (min(p[0], p[0] + d[0]), min(p[1], p[1] + d[1]), max(p[0], p[0] + d[0]), max(p[1], p[1] + d[1]), 0)
        elif t == "电荷": x, y, r = e["x"], e["y"], e.get("r", 6); cv.circ((x, y), r, fc="white", zorder=z); cv.text(x, y, {"-": "−"}.get(e["号"], e["号"]), r * 1.7, fixed=True, over=True); e.get("文字") and cv.text(x, y - r - 3, e["文字"], fs, va="top"); box = (x - r, y - r, x + r, y + r, 1)
        elif t == "磁铁":
            x, y, w, h = e["x"], e["y"], e["w"], e["h"]; a, b = e.get("极", "NS"); hz = w >= h
            for q, s, f in ((-1, a, "#d9d9d9"), (1, b, "white")): cx, cy = (x + q * w / 4, y) if hz else (x, y - q * h / 4); ww, hh = (w / 2, h) if hz else (w, h / 2); cv.poly([(cx - ww / 2, cy - hh / 2), (cx + ww / 2, cy - hh / 2), (cx + ww / 2, cy + hh / 2), (cx - ww / 2, cy + hh / 2)], fc=f, zorder=z); cv.text(cx, cy, s, fs, fixed=True, over=True)
            box = (x - w / 2, y - h / 2, x + w / 2, y + h / 2, 0)
        elif t == "线圈":
            x, y, w, h, n = e["x"], e["y"], e["w"], e["h"], e.get("匝", 6); u = np.linspace(0, 2 * np.pi * n, 60 * n); 
            vert = e.get("轴") == "竖"; a, b = (h, w) if vert else (w, h); sl = a / n * .32      # a 为轴向长，b 为直径；引线从同一侧引出
            A, C, front = -a / 2 + sl + (a - 2 * sl) * u / u[-1] - sl * np.sin(u), -b / 2 * np.cos(u), np.sin(u) <= 0
            G = lambda p, q: (x - np.asarray(q), y - np.asarray(p)) if vert else (x + np.asarray(p), y + np.asarray(q))
            for m, ls in ((front, "-"), (~front, (0, (2.2, 1.8)))): cv.line(*G(np.where(m, A, np.nan), np.where(m, C, np.nan)), lw=1 if ls == "-" else .7, ls=ls, zorder=z); cv.b = [v if np.isfinite(v) else 0 for v in cv.b]
            for p0, p1 in ((A[0], -a / 2), (A[-1], a / 2)): cv.line(*G([p0, p1] if not vert else [p0, p0], [C[0], C[0]] if not vert else [C[0], C[0] - 8]), lw=1, zorder=z)
            cv.grow((x - w / 2, y - h / 2), (x + w / 2, y + h / 2)); box = (x - w / 2, y - h / 2, x + w / 2, y + h / 2, 0)
        elif t == "图": box = (*_sub(e["图"], cv, e["x"], e["y"], e.get("缩放", 1)), 0)
        else: raise ValueError(f"“画”写成了“{t}”，可写：框、空、圆、粒子、箭头、矢量、折线、弹簧、墙、电荷、磁铁、线圈、文字、图、放大")
        if i: R[i] = box
        if t == "层":                        # 膜、层本来就让粒子穿过，箭头只需避开层里的字
            if e.get("文字") and e.get("字位", "中") == "中": O.append(((e["x"] - tw / 2 - 3, e["y"] - th / 2 - 2, e["x"] + tw / 2 + 3, e["y"] + th / 2 + 2, 0), i, e["文字"]))
        elif t not in ("折线", "粒子"): O.append((box, i, e.get("文字") or t))
    for t, e in late:
        if t == "放大":
            b = R.get(e["到"]) if isinstance(e["到"], str) else e["到"]
            if b is None: raise ValueError(f"放大的目标“{e['到']}”不存在")
            c = e["圆"]; _zoom(cv, *(c if isinstance(c, list) else (*_anchor(R, c), e.get("r", 14))), b[:4])
        else: _link(cv, R, e["从"], e["到"], e.get("文字", ""), e.get("号", fs - .5), _clear(R, O, e), e.get("虚线"), e.get("双向"), e.get("可逆"), e.get("字位"), e.get("空隙", 3), e.get("粗", 1.0), under=e.get("下文字"))
    if spec.get("caption"): cv.text((cv.b[0] + cv.b[2]) / 2, cv.b[1] - 7, spec["caption"], fs, va="top")
    return cv.save(out, spec.get("dpi", 400)), None
