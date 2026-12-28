"""公共层：字体、公式排版、以“磅”为单位的画布。"""
import os, re, sys, warnings
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.path import Path
from matplotlib.patches import PathPatch
from matplotlib.textpath import TextPath
from matplotlib.transforms import Affine2D, ScaledTranslation
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import phmath as pm
from . import guard

CN_CANDIDATES = ["Songti SC", "STSong", "SimSun", "NSimSun", "Noto Serif CJK SC", "Source Han Serif SC",
                 "Source Han Serif CN", "Noto Serif SC", "FangSong", "AR PL UMing CN", "Noto Sans CJK SC",
                 "WenQuanYi Zen Hei", "Microsoft YaHei", "PingFang SC", "Heiti SC", "SimHei"]
EN_CANDIDATES = ["Times New Roman", "Times", "Liberation Serif", "Nimbus Roman", "STIX Two Text", "STIXGeneral", "DejaVu Serif"]


def _songti():
    """macOS 的宋体装在字体合集里，matplotlib 只会取到最粗的一款；把常规体另存一份到缓存目录再用。"""
    src = "/System/Library/Fonts/Supplemental/Songti.ttc"
    if not os.path.exists(src): return
    d = os.path.join(os.path.expanduser("~"), ".cache", "nbphysics"); f = os.path.join(d, "SongtiSC-Regular.ttf")
    try:
        if not os.path.exists(f):
            from fontTools.ttLib import TTCollection
            os.makedirs(d, exist_ok=True)
            for t in TTCollection(src, lazy=True).fonts:
                if t["name"].getDebugName(6) in ("STSongti-SC-Regular", "SongtiSC-Regular"): t.save(f + ".tmp"); os.replace(f + ".tmp", f); break
        if os.path.exists(f): fm.fontManager.addfont(f)
    except Exception as e: print(f"（常规宋体没有准备好，图中汉字会偏粗：{e}）", file=sys.stderr)


_songti()


def _pick(cands):
    have = {f.name for f in fm.fontManager.ttflist}
    return next((c for c in cands if c in have), None)


CN, EN = _pick(CN_CANDIDATES), _pick(EN_CANDIDATES)
if CN is None:
    print("【警告】没有找到中文字体，图中汉字会缺失。Linux 可安装 fonts-noto-cjk 后重试。", file=sys.stderr)
plt.rcParams.update({"font.family": [f for f in (EN, CN) if f], "mathtext.fontset": "stix",
                     "axes.unicode_minus": True, "axes.linewidth": 0.8, "lines.linewidth": 1.1,
                     "xtick.direction": "in", "ytick.direction": "in", "svg.fonttype": "path"})

_fp, _cov = {}, {}


def _prop(name, italic=False, bold=False):
    k = (name, italic, bold)
    if k not in _fp:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            _fp[k] = fm.FontProperties(family=name, style="italic" if italic else "normal",
                                       weight="bold" if bold else "normal")
    return _fp[k]


def _covers(name, ch):
    k = (name, ch)
    if k not in _cov:
        path = fm.findfont(_prop(name))
        _cov[k] = fm.get_font(path).get_char_index(ord(ch)) != 0
    return _cov[k]


FALLBACK = [f for f in (EN, "STIX Two Text", "STIXGeneral", "STIX Two Math", "DejaVu Sans") if f]


def _font_for(ch):
    if CN and (ord(ch) >= 0x2E80 or 0x2460 <= ord(ch) <= 0x24FF or 0x2160 <= ord(ch) <= 0x217F or ch in "“”‘’…—℃") and _covers(CN, ch):
        return CN
    for f in FALLBACK:
        try:
            if _covers(f, ch):
                return f
        except Exception:
            pass
    if CN and _covers(CN, ch):
        return CN
    print(f"【警告】所有可用字体都没有字符 {ch!r}，图中会缺字。", file=sys.stderr)
    return FALLBACK[0]


# ---------------------------------------------------------------- 公式排版：phmath 语法树 → 矢量路径
class _Box:
    """一段已排好的内容：路径点、步进宽度、上下边界（基线为 0，单位磅）。"""
    def __init__(b): b.v, b.c, b.w, b.up, b.dn = [], [], 0.0, 0.0, 0.0

    def add(b, o, dx, dy):
        b.v += [(x + dx, y + dy) for x, y in o.v]; b.c += o.c; b.up, b.dn = max(b.up, o.up + dy), min(b.dn, o.dn + dy)

    def rule(b, x0, y0, x1, y1, t):
        """横线、斜线都画成细长四边形。"""
        d = np.hypot(x1 - x0, y1 - y0) or 1; nx, ny = -(y1 - y0) / d * t / 2, (x1 - x0) / d * t / 2
        b.v += [(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny), (0, 0)]; b.c += [1, 2, 2, 2, 79]
        b.up, b.dn = max(b.up, y0, y1), min(b.dn, y0, y1)


def _glyphs(txt, sz, it=False, bo=False):
    o, i = _Box(), 0
    while i < len(txt):
        f = _font_for(txt[i]); j = i + 1
        while j < len(txt) and _font_for(txt[j]) == f: j += 1
        seg = txt[i:j]; p = _prop(f, it and f != CN, bo)
        tp = None if seg.isspace() else TextPath((0, 0), seg, size=sz, prop=p)          # 纯空格会触发 matplotlib 报错
        if tp is not None and len(tp.vertices):
            o.v += [(x + o.w, y) for x, y in tp.vertices]; o.c += list(tp.codes); o.up, o.dn = max(o.up, tp.vertices[:, 1].max()), min(o.dn, tp.vertices[:, 1].min())
        # 用 “seg+|” 减 “|” 得到含空格的真实步进宽度
        o.w += TextPath((0, 0), seg + "|", size=sz, prop=p).get_extents().x1 - TextPath((0, 0), "|", size=sz, prop=p).get_extents().x1; i = j
    return o


def _row(R, sz):
    o = _Box()
    for j, n in enumerate(R):
        k = n[0]; un = j == 0 or R[j - 1][0] == "op"; gap = 0
        if k == "i": b = _glyphs(n[1], sz, True)
        elif k == "b": b = _glyphs(n[1], sz, True, True)
        elif k in ("n", "num", "sp"): b = _glyphs(n[1], sz)
        elif k == "fn": b = _glyphs(n[1], sz); b.w += .14 * sz; gap = .1 * sz if j else 0
        elif k == "op": b = _glyphs(n[1], sz); s = 0 if un or not pm._spaced(n) else .2 * sz; gap = s; b.w += s
        elif k == "unit":
            b = _Box(); b.w = .16 * sz
            for t, u in n[1]: g = _glyphs(t, sz * (.66 if u else 1)); b.add(g, b.w, .36 * sz if u else 0); b.w += g.w
        elif k == "grp": b = _row(n[1], sz)
        elif k == "scr":
            b = _row([n[1]], sz); w = b.w; pr = n[3] and all(x[1].strip("′") == "" for x in n[3]); ends = [w]
            if n[2]: g = _row(n[2], sz * .66); b.add(g, w, -.2 * sz); ends.append(w + g.w)
            if n[3]: g = _row(n[3], sz * (1 if pr else .66)); b.add(g, w + .04 * sz, 0 if pr else max(.36 * sz, b.up - .3 * sz)); ends.append(w + .04 * sz + g.w)
            b.w = max(ends)
        elif k == "frac":
            a, c = _row(n[1], sz * .9), _row(n[2], sz * .9); b = _Box(); b.w = max(a.w, c.w) + .24 * sz; ax = .25 * sz
            b.add(a, (b.w - a.w) / 2, ax + .14 * sz - a.dn); b.add(c, (b.w - c.w) / 2, ax - .16 * sz - c.up); b.rule(.04 * sz, ax, b.w - .04 * sz, ax, .05 * sz); b.w += .04 * sz
        elif k == "sqrt":
            a = _row(n[1], sz); b = _Box(); h = a.up + .14 * sz; lo = min(a.dn, -.05 * sz); s = .5 * sz; b.add(a, s + .08 * sz, 0); b.w = s + a.w + .16 * sz
            b.rule(0, lo + .3 * (h - lo), .14 * sz, lo + .4 * (h - lo), .04 * sz); b.rule(.13 * sz, lo + .4 * (h - lo), .28 * sz, lo, .08 * sz); b.rule(.28 * sz, lo, s, h, .045 * sz); b.rule(s - .01 * sz, h, b.w, h, .05 * sz); b.w += .06 * sz
        elif k == "acc":
            b = _row(n[2], sz); h = b.up + .13 * sz
            if n[1] == "→": b.rule(.02 * sz, h, b.w, h, .05 * sz); b.rule(b.w - .16 * sz, h + .1 * sz, b.w, h, .05 * sz); b.rule(b.w - .16 * sz, h - .1 * sz, b.w, h, .05 * sz)
            elif n[1] == "¯": b.rule(.04 * sz, h, b.w, h, .05 * sz)
            else: g = _glyphs(n[1], sz); b.add(g, (b.w - g.w) / 2, .06 * sz)
        elif k == "fence":
            a = _row(n[2], sz); b = _Box(); m = max(1, (a.up - a.dn) / (.9 * sz)); x = 0
            for t in (n[1], None, n[3]):
                if t is None: b.add(a, x, 0); x += a.w
                elif t: g = _glyphs(t, sz * m); b.add(g, x, (a.up + a.dn) / 2 - (g.up + g.dn) / 2); x += g.w
            b.w = x
        elif k == "nuc":
            u, l, c = _glyphs(n[1], .66 * sz), _glyphs(n[2], .66 * sz), _glyphs(n[3], sz); w = max(u.w, l.w); b = _Box(); b.add(u, w - u.w, .36 * sz); b.add(l, w - l.w, -.16 * sz); b.add(c, w + .03 * sz, 0); b.w = w + c.w + .03 * sz
        else: b = _glyphs(pm.text([n]), sz)
        o.add(b, o.w + gap, 0); o.w += b.w + gap
    return o


HTM = re.compile(r"(</?[ib]>)")


def text_box(s, size=10):
    """一行标签 → _Box。支持 $公式$、10^-5、x_{甲}、<i>、<b>。"""
    o, it, bo = _Box(), False, False
    for kind, v in pm.cut(guard.autofmt(s)):
        if kind == "m": b = _row(v, size); o.add(b, o.w, 0); o.w += b.w; continue
        for t in HTM.split(v):
            if t in ("<i>", "</i>"): it = t == "<i>"; continue
            if t in ("<b>", "</b>"): bo = t == "<b>"; continue
            for x, lv in pm.marks(t):
                b = _glyphs(x, size * (.66 if lv else 1), it, bo); o.add(b, o.w, {0: 0, 1: .36, -1: -.2}[lv] * size); o.w += b.w
    return o


_memo = {}


def text_path(s, size=10):
    """→ (Path 或 None, 宽度)"""
    k = (s, round(size, 2))
    if k not in _memo: b = text_box(s, size); _memo[k] = (Path(b.v, b.c) if b.v else None), b.w, b.up, b.dn
    return _memo[k][:2]


def _line_h(s, size): text_path(s, size); _, _, up, dn = _memo[(s, round(size, 2))]; return max(up, .74 * size), min(dn, -.14 * size)


def text_size(s, size=10, leading=1.35):
    ls = str(s).split("\n"); hs = [_line_h(l, size) for l in ls]
    return max(text_path(l, size)[1] for l in ls), sum(u - d for u, d in hs) + size * (leading - 1) * (len(ls) - 1)


def rich(ax, x, y, s, size=10, ha="center", va="center", color="k", transform=None, dx=0, dy=0,
         leading=1.35, zorder=10, rotation=0, bg=None, pad=1.2, fixed=False, over=None, inside=None):
    """在 (x, y)（数据坐标，或 transform 指定的坐标系）处写富文本；dx/dy 为磅偏移。支持 \\n 多行。
    fixed：不参与自动避让；over：允许压住的线条（True 为全部）；inside：避让时不得移出的坐标框。"""
    fig = ax.figure
    lines = str(s).split("\n")
    W, H = text_size(s, size, leading)
    top = {"center": H / 2, "top": 0, "bottom": H}[va]
    left = {"center": -W / 2, "left": 0, "right": -W}[ha]
    base = (transform or ax.transData)
    shift = Affine2D(); rec = dict(s=s, patches=[], shift=shift, fixed=fixed, over=over, inside=inside, bg=bg)
    tr0 = Affine2D().rotate_deg(rotation) + shift + Affine2D().scale(1 / 72) + fig.dpi_scale_trans
    tr = tr0 + ScaledTranslation(x, y, base)
    if bg:
        r = plt.Rectangle((left + dx - pad, top - H + dy - pad), W + 2 * pad, H + 2 * pad, fc=bg, ec="none",
                          transform=tr, clip_on=False, zorder=zorder - 0.1)
        r._txt = True; ax.add_patch(r)
    y0 = top
    for l in lines:
        p, w = text_path(l, size); up, dn = _line_h(l, size); ly = y0 - up; y0 += dn - up - size * (leading - 1)
        if p is None:
            continue
        lx = {"center": -w / 2, "left": left, "right": -w}[ha]
        q = PathPatch(p, fc=color, ec="none", lw=0, clip_on=False, zorder=zorder, transform=Affine2D().translate(lx + dx, ly + dy) + tr)
        q._txt = True; ax.add_patch(q); rec["patches"].append(q)
    fig._texts_nb = getattr(fig, "_texts_nb", []) + [rec]
    return W, H


class Canvas:
    """1 单位 = 1 磅 的画布，纵轴向上；save 时按内容裁切。"""

    def __init__(self):
        self.fig = plt.figure(figsize=(6, 4))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_axis_off()
        self.b = [1e9, 1e9, -1e9, -1e9]

    def grow(self, *pts):
        for x, y in pts:
            self.b = [min(self.b[0], x), min(self.b[1], y), max(self.b[2], x), max(self.b[3], y)]

    def text(self, x, y, s, size=10, ha="center", va="center", **k):
        w, h = rich(self.ax, x, y, s, size, ha, va, **k)
        l = {"center": x - w / 2, "left": x, "right": x - w}[ha]
        b = {"center": y - h / 2, "top": y - h, "bottom": y}[va]
        self.grow((l, b), (l + w, b + h))
        return w, h

    def line(self, xs, ys, lw=1.0, color="k", ls="-", zorder=2, **k):
        deco = k.pop("deco", False)
        l, = self.ax.plot(xs, ys, lw=lw, color=color, ls=ls, zorder=zorder, clip_on=False, solid_capstyle=k.pop("cap", "round"),
                          solid_joinstyle="round", **k)
        l._deco = deco
        self.grow(*zip(xs, ys))

    def patch(self, p, pts=()):
        p.set_clip_on(False)
        self.ax.add_patch(p)
        self.grow(*pts)

    def arrow(self, p, q, lw=1.0, style="-|>", color="k", ls="-", rad=0, ms=8, zorder=3, dbl=False):
        from matplotlib.patches import FancyArrowPatch
        if dbl:     # 可逆号
            import numpy as np
            d = np.subtract(q, p); n = np.array([-d[1], d[0]]) / (np.hypot(*d) or 1) * 1.7
            for a, b, s in ((np.add(p, n), np.add(q, n), 1), (np.subtract(q, n), np.subtract(p, n), 1)):
                self.arrow(tuple(a), tuple(b), lw=lw, ms=ms * .8, color=color)
            return
        self.ax.add_patch(FancyArrowPatch(p, q, arrowstyle=f"{style},head_width=0.28,head_length=0.62" if style in ("-|>", "<|-|>", "->") else style,
                                          mutation_scale=ms, lw=lw, color=color, ls=ls, shrinkA=0, shrinkB=0,
                                          connectionstyle=f"arc3,rad={rad}", clip_on=False, zorder=zorder,
                                          joinstyle="miter", capstyle="butt"))
        self.grow(p, q)

    def save(self, out, dpi=400, pad=6):
        x0, y0, x1, y1 = self.b
        x0 -= pad; y0 -= pad; x1 += pad; y1 += pad
        self.ax.set_xlim(x0, x1); self.ax.set_ylim(y0, y1)
        self.fig.set_size_inches((x1 - x0) / 72, (y1 - y0) / 72)
        for b in guard.settle(self.fig) or []:                # 避让后文字可能移到边缘外，重新算边界
            self.grow((b[0] + x0, b[1] + y0), (b[2] + x0, b[3] + y0))
        x0, y0, x1, y1 = self.b[0] - pad, self.b[1] - pad, self.b[2] + pad, self.b[3] + pad
        self.ax.set_xlim(x0, x1); self.ax.set_ylim(y0, y1); self.fig.set_size_inches((x1 - x0) / 72, (y1 - y0) / 72)
        if str(out).lower().endswith((".svg", ".pdf")):     # 矢量输出时原样嵌入拼入的图片，避免边缘出现灰线
            for im in self.ax.images: im.set_interpolation("none")
        self.fig.savefig(out, dpi=dpi, facecolor="white")
        plt.close(self.fig)
        return (x1 - x0) / 72 * 2.54, (y1 - y0) / 72 * 2.54


    # ---- 物理图常用笔法 ----
    def dash(self, xs, ys, lw=.7, color="k", **k): self.line(xs, ys, lw=lw, color=color, ls=(0, (4, 2.6)), **k)

    def vec(self, p, d, label=None, color="k", lw=1.0, size=10, ms=9, gap=3, side=None, tail=False, ls="-", zorder=6):
        """从 p 出发、位移为 d 的矢量箭头，标签放在箭头末端外侧（side='mid' 放中段旁）。"""
        q = (p[0] + d[0], p[1] + d[1]); self.arrow(p, q, lw=lw, color=color, ms=ms, ls=ls, zorder=zorder)
        if tail: self.dot(p, 1.3, color)
        if label:
            L = np.hypot(*d) or 1; u = np.array(d) / L; w, h = text_size(label, size)
            if side in ("mid", "mid2"): n = np.array([-u[1], u[0]]) * (1 if side == "mid" else -1); c = np.array(p) + np.array(d) * .5 + n * (gap + abs(n[0]) * w / 2 + abs(n[1]) * h / 2)
            else: c = np.array(q) + u * (gap + abs(u[0]) * w / 2 + abs(u[1]) * h / 2)
            self.text(c[0], c[1], label, size)

    def dot(self, p, r=1.6, color="k", fc=None, zorder=7): self.patch(plt.Circle(p, r, fc=fc or color, ec=color, lw=.8, zorder=zorder), [(p[0] - r, p[1] - r), (p[0] + r, p[1] + r)])

    def circ(self, p, r, fc="none", lw=1.0, ls="-", color="k", zorder=3): self.patch(plt.Circle(p, r, fc=fc, ec=color, lw=lw, ls=ls, zorder=zorder), [(p[0] - r, p[1] - r), (p[0] + r, p[1] + r)])

    def poly(self, P, fc="none", lw=1.0, ls="-", color="k", zorder=3, closed=True): self.patch(plt.Polygon(P, closed=closed, fc=fc, ec=color, lw=lw, ls=ls, zorder=zorder, joinstyle="miter"), P)

    def hatch(self, P, side=1, gap=4.2, ln=4.2, lw=.55):
        """沿折线 P 一侧画短斜线（地面、墙面、固定面）。side=1 画在前进方向右侧。"""
        P = np.asarray(P, float); d = np.diff(P, axis=0); L = np.hypot(d[:, 0], d[:, 1]); s = np.r_[0, np.cumsum(L)]
        for t in np.arange(gap * .6, s[-1], gap):
            k = min(np.searchsorted(s, t, "right") - 1, len(L) - 1)
            if L[k] < 1e-9: continue
            u = d[k] / L[k]; p = P[k] + u * (t - s[k]); n = np.array([u[1], -u[0]]) * side; q = p + (n - u * .8) * ln * .78; self.line([p[0], q[0]], [p[1], q[1]], lw=lw, deco=True, zorder=1)

    def dim(self, p, q, label, off=12, size=10, ext=True, lw=.7):
        """尺寸线：从 p 到 q，沿左侧法向移出 off 磅，两端箭头，数值写在中间断开处。"""
        p, q = np.array(p, float), np.array(q, float); u = (q - p) / (np.hypot(*(q - p)) or 1); n = np.array([-u[1], u[0]]); a, b = p + n * off, q + n * off; L = np.hypot(*(b - a))
        if ext:
            for s, e in ((p, a), (q, b)): self.line(*zip(s + (e - s) * .15, e + n * np.sign(off) * 3), lw=.5, deco=True)
        w, h = text_size(label, size); half = (abs(u[0]) * w + abs(u[1]) * h) / 2 + 2.5; m = (a + b) / 2
        if L > 2 * half + 14:
            for s, e in ((m - u * half, a), (m + u * half, b)): self.arrow(tuple(s), tuple(e), lw=lw, ms=6)
            self.text(m[0], m[1], label, size, fixed=True)
        else:
            self.arrow(tuple(m), tuple(a), lw=lw, ms=5); self.arrow(tuple(m), tuple(b), lw=lw, ms=5); c = m + n * np.sign(off) * (3 + abs(n[0]) * w / 2 + abs(n[1]) * h / 2); self.text(c[0], c[1], label, size)

    def arc(self, c, r, a0, a1, lw=.8, color="k", ls="-", label=None, size=10, lr=None, zorder=4, arrow=False):
        """圆弧（角度制，逆时针 a0→a1）；label 写在弧外侧。"""
        t = np.radians(np.linspace(a0, a1, max(8, int(abs(a1 - a0) / 3)))); X, Y = c[0] + r * np.cos(t), c[1] + r * np.sin(t); self.line(X, Y, lw=lw, color=color, ls=ls, zorder=zorder)
        if arrow: self.arrow((X[-3], Y[-3]), (X[-1], Y[-1]), lw=lw, color=color, ms=7)
        if label:
            m = np.radians((a0 + a1) / 2); w, h = text_size(label, size); d = (lr or r) + 2.5 + abs(np.cos(m)) * w / 2 + abs(np.sin(m)) * h / 2; self.text(c[0] + d * np.cos(m), c[1] + d * np.sin(m), label, size)

    def spring(self, p, q, n=None, w=4.2, lead=4, lw=1.0):
        """锯齿弹簧，两端留直段。"""
        p, q = np.array(p, float), np.array(q, float); L = np.hypot(*(q - p)); u = (q - p) / L; m = np.array([-u[1], u[0]]); lead = min(lead, L * .12); n = n or max(5, int(L / 6)); T = np.linspace(lead, L - lead, 2 * n + 1)
        P = [p, p + u * lead] + [p + u * t + m * w * (1 if k % 2 else -1) for k, t in enumerate(T) if 0 < k < 2 * n] + [q - u * lead, q]; self.line(*zip(*P), lw=lw)


def num(v, nd=None):
    """数值 → 不带多余零的文本；nd 指定小数位。"""
    if isinstance(v, str): return v
    if nd is not None: return f"{v:.{nd}f}".replace("-", "−")
    s = f"{v:.10g}"; return s.replace("-", "−")


def sci(v, n=3):
    """n 位有效数字的科学记数法文本，如 3.00×10^8"""
    if v == 0: return "0"
    e = int(np.floor(np.log10(abs(v)) + 1e-12)); m = round(v / 10 ** e, n - 1)
    if abs(m) >= 10: m /= 10; e += 1
    if -3 < e < 4: return f"{v:.{max(0, n - 1 - e)}f}"
    return f"{m:.{n - 1}f}×10^{e}"


BW_STYLES = [dict(ls="-"), dict(ls="--"), dict(ls=(0, (1, 1.2)), lw=1.5), dict(ls="-."), dict(ls=(0, (6, 1.5, 1, 1.5, 1, 1.5))),
             dict(ls="-", lw=2.0), dict(ls=(0, (8, 3)))]
