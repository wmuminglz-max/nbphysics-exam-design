"""防错层：纯文本自动排上下标、说明书字段跟踪、出图前的重叠检查与自动避让。"""
import difflib, math, re
import numpy as np

ISSUES, NOTES = [], []          # ISSUES 必须处理；NOTES 供参考


def issue(s):
    if s not in ISSUES: ISSUES.append(s)


def note(s):
    if s not in NOTES: NOTES.append(s)


# ---------- 一、自动排版：调用者写 v0、mg、x/m、m/s^2 也能得到规范的正斜体与上下标 ----------
_VAR = r"(?:Δ|\\Delta )?[A-Za-zαβγδεηθλμνρσφψω]"
_ONE = re.compile(rf"({_VAR})(?:_?(\d{{1,2}}|\{{[^}}]*\}})|_([A-Za-z]+))?(['′]*)")
_PROD = re.compile(r"(?:\d*(?:mg|qE|eE|qvB|qv0B|BIL|BLv|ma|kx|mgh|μmg|2mg|3mg|eU|qU)|[2-9]?[A-Zαθ]|[2-9][vRLdrhBEqlUIxy](?:_?0)?)(?:(?:sin|cos|tan)[θαφ])?")
KEEP = {"N", "S"}          # 磁极、开关不斜体；单独写电荷正负也不动


def autofmt(s):
    """已含 $ 或 <i> 的标签原样保留；整串以 \\raw 开头则完全不处理。"""
    s = str(s)
    if s.startswith("\\raw"): return s[4:]
    if "$" in s or "<i>" in s: return s
    return "\n".join(_line(l) for l in s.split("\n"))


def _line(s):
    if s in KEEP or not s: return s
    if re.fullmatch(rf"{_VAR}(?:_?\d)?(?:[,，、] ?{_VAR}(?:_?\d)?)+", s): return re.sub(rf"{_VAR}(?:_?\d)?", lambda m: _line(m[0]) if m[0] not in KEEP else f"${m[0]}$", s)      # “E, r”
    m = _ONE.fullmatch(s)
    if m: return "$" + _tex(m[1]) + (("_{%s}" % (m[2] or m[3]).strip("{}")) if m[2] or m[3] else "") + "'" * len(m[4]) + "$"
    if _PROD.fullmatch(s): return "$" + re.sub(r"(sin|cos|tan)", r"\\\1 ", re.sub(r"v0", "v_0", s)) + "$"
    m = re.fullmatch(rf"((?:1/)?{_VAR}(?:_?\d|_\{{[^}}]*\}}|_[a-z])?(?:\^[-\d]+)?)\s*(=.*)", s)        # θ=37°、R=0.5 m
    if m and re.search(r"\d", m[2]): return "$" + re.sub(r"(?<=[A-Za-z])(\d)$", r"_\1", m[1]) + "$" + m[2]
    return s


def _tex(v): return v.replace("Δ", "\\Delta ")


def axis_title(s):
    """坐标轴标题：v/(m·s^-1)、1/R、x/m、T^2/s^2 中的物理量自动斜体，单位正体。"""
    s = str(s)
    if "$" in s or "<i>" in s: return s
    m = re.fullmatch(rf"((?:1/)?{_VAR}(?:_?\d|_\{{[^}}]*\}}|_[a-z])?(?:\^\{{?[-\d]+\}}?)?(?:_?\d)?)(?:\s*/\s*(.+))?", s)
    if not m: return s
    q = re.sub(r"^(1/)?((?:Δ)?[A-Za-zαβγδεηθλμνρσφψω])(\d)", r"\1\2_\3", m[1]); return f"${_tex(q)}$" + (f"/{m[2]}" if m[2] else "")


# ---------- 二、字段跟踪：写错的字段名会被指出来 ----------
class Spec(dict):
    """记录哪些字段被读过；没被读过的字段就是没有起作用的字段。"""

    def __init__(self, d=(), path=""):
        super().__init__(); self.path, self.used, self.asked = path, set(), set()
        for k, v in dict(d).items(): super().__setitem__(k, wrap(v, f"{path}.{k}" if path else str(k)))

    def _hit(self, k): self.used.add(k); self.asked.add(k)
    def __getitem__(self, k): self._hit(k); return super().__getitem__(k)
    def get(self, k, d=None): self._hit(k); return super().get(k, d)
    def __contains__(self, k): self._hit(k); return super().__contains__(k)
    def setdefault(self, k, d=None): self._hit(k); return super().setdefault(k, d)
    def pop(self, k, *d): self._hit(k); return super().pop(k, *d)
    def __setitem__(self, k, v): self.used.add(k); super().__setitem__(k, v)      # 程序内部写入的字段不算用户写错
    def __iter__(self): return iter(list(super().keys()))          # 让 {**spec} 逐项读取
    def items(self): self.used |= set(super().keys()); return super().items()

    def merged(self, **base):
        """默认值 + 自身，且继续由原对象记账。"""
        n = Spec(); n.path, n.used, n.asked = self.path, self.used, self.asked
        for k, v in base.items(): dict.__setitem__(n, k, v)
        for k in super().keys(): dict.__setitem__(n, k, super().__getitem__(k))
        return n


def wrap(v, path=""):
    if isinstance(v, Spec): return v
    if isinstance(v, dict): return Spec(v, path)
    if isinstance(v, list): return [wrap(x, f"{path}[{i}]") for i, x in enumerate(v)]
    return v


COMMON_KEYS = {"type", "说明", "备注", "comment", "_", "caption", "dpi", "fontsize", "故意", "图名"}


def unused(v):
    """返回没起作用的字段及最像的正确字段。"""
    out = []
    if isinstance(v, list):
        for x in v: out += unused(x)
    elif isinstance(v, Spec):
        for k in dict.keys(v):
            if k not in v.used and k not in COMMON_KEYS:
                near = difflib.get_close_matches(str(k), [str(a) for a in v.asked - set(dict.keys(v))], 1, .55); w = f"字段“{k}”没有起作用（位置：{v.path or '最外层'}）"
                out.append(w + (f"，是不是想写“{near[0]}”？" if near else f"；这里能用的字段有：{'、'.join(sorted(str(a) for a in v.asked - set(dict.keys(v))))[:160]}"))
            elif k in v.used: out += unused(dict.__getitem__(v, k))
    return out


# ---------- 三、重叠检查与避让 ----------
def _strokes(fig, r):
    """画面上所有可见线条（折线坐标，磅）。淡色装饰线（线宽 < 0.6）与标了 _deco 的不算。"""
    from matplotlib.patches import FancyArrowPatch
    k, S = 72 / fig.dpi, []
    def add(P, lw, closed=False, clip=None, owner=None):
        P = np.asarray(P, float) * k
        if len(P) > 1: S.append((P, lw, clip, owner))
    for ax in fig.axes:
        bb = ax.get_window_extent(r); clip = (bb.x0 * k, bb.y0 * k, bb.x1 * k, bb.y1 * k)
        for l in ax.lines:
            if l.get_visible() and l.get_linestyle() not in ("None", " ", "") and l.get_linewidth() >= .6 and not getattr(l, "_deco", 0):
                add(l.get_transform().transform(np.c_[l.get_xdata(), l.get_ydata()].astype(float)), l.get_linewidth(), clip=clip if l.get_clip_on() else None, owner=l)
        for l in ax.lines:  # 数据点标记与误差线的短横
            m, z = l.get_marker(), l.get_markersize() / 2 / k
            if l.get_visible() and m not in (None, "None", " ", "") and not getattr(l, "_deco", 0):
                for x, y in l.get_transform().transform(np.c_[l.get_xdata(), l.get_ydata()].astype(float)):
                    if np.isfinite((x, y)).all(): add([(x - z, y), (x + z, y)], 1, clip=clip, owner=l); m == "_" or add([(x, y - z), (x, y + z)], 1, clip=clip, owner=l)
        for c in ax.collections:  # 误差线的竖线
            if hasattr(c, "get_segments") and c.get_visible():
                for g in c.get_segments(): add(c.get_transform().transform(g), 1, clip=clip, owner=c)
        for p in list(ax.patches) + [t.arrow_patch for t in ax.texts if getattr(t, "arrow_patch", None)]:
            if getattr(p, "_txt", 0) or getattr(p, "_deco", 0) or not p.get_visible() or not p.get_linewidth() or p.get_linewidth() < .6: continue
            if isinstance(p, FancyArrowPatch):
                try: q = p._get_path_in_displaycoord()[0]
                except Exception: continue
                for q in (q if isinstance(q, (list, tuple)) else [q]):
                    for g in q.to_polygons(closed_only=False): add(g, p.get_linewidth(), owner=p)
            elif p.get_edgecolor()[3] > 0:
                for g in p.get_path().transformed(p.get_transform()).to_polygons(closed_only=False): add(g, p.get_linewidth(), owner=p)
        if ax.axison:
            for s in ax.spines.values():
                if s.get_visible():
                    for g in s.get_path().transformed(s.get_transform()).to_polygons(closed_only=False): add(g, s.get_linewidth(), owner=s)
    return S


def _hits(P, b):
    """折线 P 与矩形 b 是否相交（Liang–Barsky，向量化）。"""
    a, d = P[:-1], P[1:] - P[:-1]; t0, t1 = np.zeros(len(a)), np.ones(len(a)); ok = np.ones(len(a), bool)
    for p, q in ((-d[:, 0], a[:, 0] - b[0]), (d[:, 0], b[2] - a[:, 0]), (-d[:, 1], a[:, 1] - b[1]), (d[:, 1], b[3] - a[:, 1])):
        with np.errstate(divide="ignore", invalid="ignore"): t = q / p
        ok &= ~((np.abs(p) < 1e-9) & (q < 0)); t0 = np.where(p < -1e-9, np.maximum(t0, t), t0); t1 = np.where(p > 1e-9, np.minimum(t1, t), t1)
    return bool(np.any(ok & (t0 <= t1)))


def _box(t, fig, r):
    k = 72 / fig.dpi; e = [p.get_transform().transform_path(p.get_path()).get_extents() for p in t["patches"]]
    return (min(b.x0 for b in e) * k, min(b.y0 for b in e) * k, max(b.x1 for b in e) * k, max(b.y1 for b in e) * k)


def _name(s): return re.sub(r"</?[ib]>|[_^$]\{?|\}|\\raw", "", str(s)).replace("\n", "")[:18]


def settle(fig, where=""):
    """检查文字压线、文字相叠；能挪开的小幅挪开，挪不开的记入 ISSUES。"""
    T = [t for t in getattr(fig, "_texts_nb", []) if t["patches"]]
    if not T: return
    fig.canvas.draw(); r = fig.canvas.get_renderer(); S = _strokes(fig, r); B = [_box(t, fig, r) for t in T]
    def lines(i, b, m=.5):
        q = (b[0] + m, b[1] + m, b[2] - m, b[3] - m)
        for P, lw, clip, owner in S:
            if T[i]["over"] is True or T[i]["over"] is not None and owner is T[i]["over"]: continue
            c = q if clip is None else (max(q[0], clip[0]), max(q[1], clip[1]), min(q[2], clip[2]), min(q[3], clip[3]))
            if c[0] < c[2] and c[1] < c[3] and P[:, 0].min() < c[2] and P[:, 0].max() > c[0] and P[:, 1].min() < c[3] and P[:, 1].max() > c[1] and _hits(P, c): return True
        return False
    def texts(i, b, m=.4): return [j for j, a in enumerate(B) if j != i and min(a[2], b[2]) - max(a[0], b[0]) > m and min(a[3], b[3]) - max(a[1], b[1]) > m]
    k0 = 72 / fig.dpi; H = [p.get_window_extent(r) for ax in fig.axes for p in ax.patches if p.get_hatch() and not getattr(p, "_txt", 0) and not getattr(p, "_deco", 0)]; H = [(h.x0 * k0, h.y0 * k0, h.x1 * k0, h.y1 * k0) for h in H]; plain = lines
    def lines(i, b, m=.5): return plain(i, b, m) or not T[i]["bg"] and any(min(h[2], b[2]) - max(h[0], b[0]) > 1 and min(h[3], b[3]) - max(h[1], b[1]) > 1 for h in H)
    order = sorted(range(len(T)), key=lambda i: (B[i][2] - B[i][0]) * (B[i][3] - B[i][1]))
    for i in order:
        if not (lines(i, B[i]) or texts(i, B[i])): continue
        done = False
        if not T[i]["fixed"]:
            # 先找四周留出 1.5 磅空白的位置；实在没有，再退到“刚好不压”
            for gap, d in [(-1.5, d) for d in (2, 3, 4.5, 6, 8, 10, 12.5, 15)] + [(None, d) for d in (2, 3, 4.5, 6, 8, 10, 12.5, 15, 18, 22)]:
                for a in (90, 270, 0, 180, 45, 135, 225, 315, 67.5, 112.5, 247.5, 292.5):
                    dx, dy = d * math.cos(math.radians(a)), d * math.sin(math.radians(a)); b = (B[i][0] + dx, B[i][1] + dy, B[i][2] + dx, B[i][3] + dy); c = T[i]["inside"]
                    if c is not None:
                        e = c.get_window_extent(r); k = 72 / fig.dpi; o = B[i]
                        if any((o0 - e0 * k) * s >= 0 > (b0 - e0 * k - 1.5 * s) * s for o0, b0, e0, s in ((o[0], b[0], e.x0, 1), (o[1], b[1], e.y0, 1), (o[2], b[2], e.x1, -1), (o[3], b[3], e.y1, -1))): continue
                    if not lines(i, b, .5 if gap is None else gap) and not texts(i, b, .4 if gap is None else gap): done = True; break
                if done: break
        if done: T[i]["shift"].translate(dx, dy); B[i] = b
        else:
            j = texts(i, B[i]); issue(f"文字“{_name(T[i]['s'])}”" + (f"与文字“{_name(T[j[0]]['s'])}”重叠" if j else "压在线条上") + "，请缩短文字、换位置或加大图幅")
    return B
