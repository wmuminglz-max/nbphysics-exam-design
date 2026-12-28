"""力学图：轨道拼接（track）、受力分析（force）、纸带（tape）、抛体频闪（projectile）、悬挂与摆（hang）。坐标全部由程序按几何关系算出。"""
import math
import numpy as np
from . import guard
from .common import Canvas, num, sci, text_size

rad, deg = math.radians, math.degrees


def _u(a): return np.array([math.cos(rad(a)), math.sin(rad(a))])
def _left(t): return np.array([-t[1], t[0]])


def _block(cv, p, t, w=13, h=13, label=None, fs=10, fc="white", inside=True):
    """贴着表面放一个矩形，p 为底边中点，t 为表面切向。返回中心。"""
    n = _left(t); c = p + n * h / 2; cv.poly([p - t * w / 2, p + t * w / 2, p + t * w / 2 + n * h, p - t * w / 2 + n * h], fc=fc, zorder=5)
    if label:
        tw, th = text_size(label, fs - 1)
        if inside and tw < w - 2 and th < h: cv.text(c[0], c[1], label, fs - 1, fixed=True, over=True)
        else: q = c + n * (h / 2 + 3 + abs(n[0]) * tw / 2 + abs(n[1]) * th / 2); cv.text(q[0], q[1], label, fs)
    return c


# ================================================================ 轨道
def draw_track(spec, out):
    """轨道按“段”依次相接，圆弧自动与前一段相切；相接处方向不连续会报 ⚠（确为拐角时在该段写 "拐角": true）。
    段：平直{长}  斜面{角,长}（角为前进方向与水平向右的夹角，下坡为负）  圆弧{半径,转角}（正为向左上弯，负为向下弯）
        竖直圆{半径}  竖直{长}（负为向下）  传送带{长,角,方向,速度}  空{dx,dy}（不画，表示腾空或间隔）
    各段可写：名、纹（画地面短线）、体（斜面画成斜面体，角标写在底角）、虚线、标（写在段旁）
    点："A B C D"，依次给各接点命名，不命名的写 -
    物体：滑块、小球、小车、木板、弹簧、滑轮；位置写接点名 "A"，或 ["AB",0.3] 表示从 A 到 B 的三成处。"""
    k = spec.get("比例", 40); cv = Canvas(); fs = spec.get("fontsize", 10); info = []
    p = np.array(spec.get("起点", [0, 0]), float) * k; segs = spec["段"]; J = [p.copy()]; S = []; head = None
    names = str(spec.get("点", "")).split(); names += ["-"] * (len(segs) + 1 - len(names))
    if len(names) > len(segs) + 1: raise ValueError(f"“点”写了 {len(names)} 个名字，{len(segs)} 段轨道只有 {len(segs) + 1} 个接点")
    for i, s in enumerate(segs):
        f = s["形"]; a = {"平直": 0, "竖直": 90}.get(f); arc = None; free = f in ("竖直", "空")
        if f == "斜面": a = s["角"]
        if f == "传送带": a = s.get("角", 0)
        if f in ("平直", "斜面", "竖直", "传送带"):
            L = s["长"] * k; h0 = a if L >= 0 else a - 180; P = np.array([p, p + _u(a) * L]); h1 = h0
        elif f == "圆弧":
            h0 = s.get("起角", head if head is not None else 0); r, w = s["半径"] * k, s["转角"]; sg = 1 if w > 0 else -1; c = p + _left(_u(h0)) * r * sg; b0 = h0 - 90 * sg
            T = np.radians(np.linspace(b0, b0 + w, max(8, int(abs(w) / 2)))); P = np.c_[c[0] + r * np.cos(T), c[1] + r * np.sin(T)]; h1 = h0 + w; arc = (c, r, b0, b0 + w)
        elif f == "竖直圆":
            h0 = h1 = head if head is not None else 0; r = s["半径"] * k; c = p + _left(_u(h0)) * r; cv.circ(c, r, lw=1.3); P = np.array([p, p]); arc = (c, r, h0 - 90, h0 + 270); info.append(f"竖直圆最高点高出最低点 {num(2 * s['半径'])}（用于判断能否过最高点）")
        elif f == "空": P = np.array([p, p + np.array([s.get("dx", 0), s.get("dy", 0)], float) * k]); h0 = h1 = None
        else: raise ValueError(f"“形”写成了“{f}”，可写：平直、斜面、圆弧、竖直圆、竖直、传送带、空")
        if head is not None and h0 is not None and not free and segs[i - 1]["形"] not in ("竖直", "空") and not s.get("拐角") and abs((h0 - head + 180) % 360 - 180) > .6:
            guard.issue(f"第 {i} 段末端方向 {head:.1f}°，第 {i + 1} 段起始方向 {h0:.1f}°，接点 {names[i]} 不相切，物块经过时会损失机械能。要平滑连接就改角度或加圆弧；确为拐角写 \"拐角\": true")
        head = h1; ls = (0, (4, 2.6)) if s.get("虚线") else "-"
        if f == "传送带":
            t, n = _u(a), _left(_u(a)); rp = min(8, abs(L) * .1); d = 1 if s.get("方向", "右") in ("右", "顺", "顺时针") else -1; c1, c2 = P[0] + t * rp * .2 - n * rp, P[1] - t * rp * .2 - n * rp
            for c in (c1, c2): cv.circ(c, rp, lw=1.0); cv.dot(c, .9)
            for q in (1, -1): cv.line(*zip(c1 + n * rp * q, c2 + n * rp * q), lw=1.3)
            m = (c1 + c2) / 2 - n * (rp + 7)
            if s.get("速度"): cv.vec(tuple(m - t * 13 * d), tuple(t * 26 * d), s["速度"], size=fs)
        elif f not in ("竖直圆", "空"):
            cv.line(P[:, 0], P[:, 1], lw=1.3, ls=ls)
            if s.get("纹"): cv.hatch(P, 1)
            if s.get("体"):
                lo, hi = (P[0], P[-1]) if P[0][1] < P[-1][1] else (P[-1], P[0]); foot = np.array([hi[0], lo[1]]); cv.line([lo[0], foot[0], hi[0]], [lo[1], foot[1], hi[1]], lw=1.3); q = abs(a) if abs(a) < 90 else 180 - abs(a)
                if s.get("角标"): r0 = min(20, .35 * abs(foot[0] - lo[0])); cv.arc(lo, r0, *((0, q) if foot[0] > lo[0] else (180 - q, 180)), label=s["角标"], size=fs)
        if arc and s.get("半径标") or arc and s.get("圆心标"):
            c, r, b0, b1 = arc; cv.dot(c, 1.2)
            if s.get("圆心标"): cv.text(c[0], c[1] + 8, s["圆心标"], fs)
            for b in ((b0, b1) if f == "圆弧" else (b0,)):
                e = c + _u(b) * r; cv.dash([c[0], e[0]], [c[1], e[1]])
            if s.get("半径标"): b = b0 if f == "竖直圆" or s.get("标在", "起") == "起" else b1; e = c + _u(b) * r / 2; w, h = text_size(s["半径标"], fs); nn = _left(_u(b)) * (1 if (b1 < b0) == (b == b0) else -1); q = e + nn * (3 + abs(nn[0]) * w / 2 + abs(nn[1]) * h / 2); cv.text(q[0], q[1], s["半径标"], fs)
            if s.get("角标"): cv.arc(c, min(13, r * .4), min(b0, b1), max(b0, b1), label=s["角标"], size=fs)
        if s.get("标"):
            j = len(P) // 2; m = (P[0] + P[-1]) / 2 if len(P) == 2 else P[j]; t = P[min(j + 1, len(P) - 1)] - P[max(j - 1, 0)] if len(P) > 2 else P[1] - P[0]; n = -_left(t / (np.hypot(*t) or 1)); w, h = text_size(s["标"], fs); d = 8 if s.get("纹") else 4; q = m + n * (d + abs(n[0]) * w / 2 + abs(n[1]) * h / 2); cv.text(q[0], q[1], s["标"], fs)
        S.append(dict(P=P, f=f, h0=h0, h1=h1, name=s.get("名") or names[i] + names[i + 1], arc=arc)); p = P[-1].copy(); J.append(p.copy())

    def at(ref):
        """接点名或 [段名, 比例] → (点, 切向)。"""
        if isinstance(ref, str):
            if ref not in names: raise ValueError(f"没有名为“{ref}”的接点，已有：{'、'.join(n for n in names if n != '-') or '无'}")
            i = names.index(ref); s = next((S[j] for j in (i, i - 1) if 0 <= j < len(S) and S[j]["h0"] is not None and S[j]["f"] != "竖直"), None); h = 0 if s is None else s["h0"] if s is (S[i] if i < len(S) else None) else s["h1"]; return J[i], _u(h)
        nm, x = ref; s = next((s for s in S if s["name"] == nm), None) or (S[nm] if isinstance(nm, int) and nm < len(S) else None)
        if s is None: raise ValueError(f"没有名为“{nm}”的段，已有：{'、'.join(str(s['name']) for s in S)}")
        if s["f"] == "竖直圆": c, r, b0, _ = s["arc"]; b = b0 + 360 * x; return c + _u(b) * r, _u(b + 90)
        P = s["P"]; d = np.diff(P, axis=0); L = np.r_[0, np.cumsum(np.hypot(d[:, 0], d[:, 1]))]; v = x * L[-1]; j = min(np.searchsorted(L, v, "right") - 1, len(d) - 1); t = d[j] / (np.hypot(*d[j]) or 1); return P[j] + t * (v - L[j]), t

    for i, nm in enumerate(names):
        if nm == "-": continue
        P0, hs = J[i], [S[j]["h0" if j == i else "h1"] for j in (i - 1, i) if 0 <= j < len(S) and S[j]["h0"] is not None]; n = -_left(_u(np.mean(hs) if hs else 0)); solid = any(segs[j].get("纹") or segs[j].get("体") for j in (i - 1, i) if 0 <= j < len(S))
        side = {"上": np.array([0, 1.]), "下": np.array([0, -1.]), "左": np.array([-1., 0]), "右": np.array([1., 0])}.get((spec.get("点位") or {}).get(nm)); n = side if side is not None else n; w, h = text_size(nm, fs); d = (9 if solid and side is None else 4) + abs(n[0]) * w / 2 + abs(n[1]) * h / 2; q = P0 + n * d; cv.text(q[0], q[1], nm, fs)
    C = {}; low = min([P[1] for s in S for P in s["P"]] + [s["P"][:, 1].min() - (34 if q.get("速度") else 20) for s, q in zip(S, segs) if s["f"] == "传送带"] + [s["P"][:, 1].min() - (14 if q.get("标") else 0) - (6 if q.get("纹") else 0) for s, q in zip(S, segs)])
    for i, o in enumerate(spec.get("物体", [])):
        f = o["形"]
        if f == "弹簧":
            (a, t), (b, _) = at(o["从"]), at(o["到"]); n = _left(t); h = o.get("高", 7); cv.spring(a + n * h, b + n * h)
            if o.get("墙"): q = a if o["墙"] == "从" else b; e = q + n * 22; cv.line([q[0], e[0]], [q[1], e[1]], lw=1.3); cv.hatch([q, e], 1 if o["墙"] == "到" else -1)
            if o.get("标"): m = (a + b) / 2 + n * (h + 13); cv.text(m[0], m[1], o["标"], fs)
            continue
        if f == "滑轮":
            q, t = at(o["在"]); n = _left(t); src = C.get(o["连"]); r = 7
            if src is None: raise ValueError(f"滑轮的“连”要写前面某个物体的“标”或序号，已有：{'、'.join(map(str, C))}")
            hc = float(np.dot(src - q, n)); c = q + t * (r + 3) + n * (hc - r); cv.circ(c, r, fc="white", zorder=5); cv.dot(c, 1.2); cv.line([q[0], c[0]], [q[1], c[1]], lw=1.2, zorder=4)
            top = c + n * r; dn = 1 if t[0] >= 0 else -1; side = c + np.array([dn * r, 0.]); L = o.get("垂", .6) * k; s0 = src + t * 6.5; cv.line([s0[0], top[0]], [s0[1], top[1]], lw=.8); cv.line([side[0], side[0]], [side[1], side[1] - L], lw=.8)
            b = side + np.array([0, -L - 13.]); _block(cv, b, np.array([1., 0]), label=o.get("悬挂"), fs=fs); C[o.get("悬挂", f"悬挂{i}")] = b + np.array([0, 6.5]); low = min(low, b[1]); continue
        q, t = at(o["在"]); n = _left(t)
        if f == "滑块": c = _block(cv, q, t, *(o.get("尺寸") or (13, 13)), o.get("标"), fs, "#d9d9d9" if o.get("灰") else "white"); hw = (o.get("尺寸") or (13,))[0] / 2
        elif f == "小球":
            r = o.get("径", 4.5); c = q + n * r; cv.circ(c, r, fc="#d9d9d9" if o.get("灰", True) else "white", zorder=5); hw = r
            if o.get("标"): w, h = text_size(o["标"], fs); e = c + n * (r + 3 + abs(n[0]) * w / 2 + abs(n[1]) * h / 2); cv.text(e[0], e[1], o["标"], fs)
        elif f == "小车":
            r = 3; w = o.get("长", .7) * k; c = _block(cv, q + n * 2 * r, t, w, 9, o.get("标"), fs, inside=False); hw = w / 2
            for x in (-.3, .3): cv.circ(q + n * r + t * x * w, r, fc="white", zorder=6)
        elif f == "木板":
            L, H = o["长"] * k, o.get("厚", 7); c = _block(cv, q + t * L / 2, t, L, H); hw = L / 2
            if o.get("标"): e = q + t * (L - 8) + n * H / 2; cv.text(e[0], e[1], o["标"], fs - 1, over=True) if H >= 11 else cv.text(*(q + t * L * .75 + n * (H + 7)), o["标"], fs)
            for j, m in enumerate(o.get("上", [])):
                e = q + t * L * m.get("位", .5) + n * H; cc = _block(cv, e, t, 13, 13, m.get("标"), fs) if m.get("形", "滑块") == "滑块" else e + n * 4.5
                if m.get("形") == "小球": cv.circ(cc, 4.5, fc="#d9d9d9", zorder=5)
                C[m.get("标", f"上{j}")] = cc; _push(cv, m, cc, t, 6.5, fs)
        else: raise ValueError(f"物体的“形”写成了“{f}”，可写：滑块、小球、小车、木板、弹簧、滑轮")
        C[o.get("标", i)] = c; _push(cv, o, c, t, hw, fs)
    for m in spec.get("标注", []):
        if "文字" in m: q, t = at(m["在"]); n = _left(t) * (-1 if m.get("侧") == "下" else 1); w, h = text_size(m["文字"], fs); q = q + n * (m.get("离", 5) + abs(n[0]) * w / 2 + abs(n[1]) * h / 2); cv.text(q[0], q[1], m["文字"], fs); continue
        (a, _), (b, _) = at(m["从"]), at(m["到"]); sty = m.get("式", "沿线"); off = m.get("离", 16)
        if sty == "水平": y = low - off; a, b = sorted((a, b), key=lambda v: v[0]); [cv.line([v[0]] * 2, [v[1] - 3, y - 3], lw=.5, deco=True) for v in (a, b) if v[1] - y > 6]; cv.dim((a[0], y), (b[0], y), m["标"], 0, fs, ext=False)
        elif sty == "竖直":
            x = (max(a[0], b[0]) + off) if m.get("侧", "右") == "右" else min(a[0], b[0]) - off; a, b = sorted((a, b), key=lambda v: v[1]); [cv.line([v[0], x + (3 if x > v[0] else -3)], [v[1]] * 2, lw=.6) for v in (a, b)]; cv.dim((x, a[1]), (x, b[1]), m["标"], 0, fs, ext=False)
        else: cv.dim(tuple(a), tuple(b), m["标"], -off, fs)
    for i, s in enumerate(S):
        if s["f"] != "空": info.append(f"{s['name']}：{s['f']}，起点({s['P'][0][0] / k:.3g}, {s['P'][0][1] / k:.3g})，终点({s['P'][-1][0] / k:.3g}, {s['P'][-1][1] / k:.3g})，末端方向 {s['h1']:.1f}°")
    return cv.save(out, spec.get("dpi", 400)), info


def _push(cv, o, c, t, hw, fs):
    """速度、力箭头：{"速度":"v0"} 或 {"速度":{"标":"v0","向":"后"}}；{"力":{"标":"F","角":37}}（角从前进方向量起）。"""
    for key, col, up in (("速度", "k", 0), ("力", "r", 0)):
        v = o.get(key)
        if not v: continue
        v = guard.wrap({"标": v}) if isinstance(v, str) else v; d = t * (-1 if v.get("向") == "后" else 1); a = rad(v.get("角", 0)); d = np.array([d[0] * math.cos(a) - d[1] * math.sin(a), d[0] * math.sin(a) + d[1] * math.cos(a)]); L = v.get("长", 26); up = _left(t) * (4 if key == "速度" and o.get("力") else 0)
        cv.vec(tuple(c + d * (hw + .5) + up), tuple(d * L), v["标"], color=col, size=fs)


# ================================================================ 受力图
def draw_force(spec, out):
    """受力图：箭头长度按大小画，自动核对合力。
    {"type":"force","物体":"滑块","斜面角":37,"力":[{"标":"mg","大小":10,"向":"下"},{"标":"F_{N}","大小":8,"向":"垂直斜面"},{"标":"F_{f}","大小":6,"向":"沿斜面上"}],"合力":0}
    向：上 下 左 右、角度数值、沿斜面上、沿斜面下、垂直斜面、压斜面。合力写 0、[Fx,Fy] 或 "不核对"；共点时 "作用点":"中心"。"""
    th = spec.get("斜面角", 0); cv = Canvas(); fs = spec.get("fontsize", 10); F = spec["力"]; body = spec.get("物体", "质点"); mx = max(f["大小"] for f in F); k = spec.get("最长", 52) / mx; up = 1 if spec.get("斜面朝", "右高") == "右高" else -1; t = _u(th) if up > 0 else _u(-th); n = _left(t)
    D = {"上": 90, "下": -90, "左": 180, "右": 0, "沿斜面上": th if up > 0 else 180 - th, "沿斜面下": th + 180 if up > 0 else -th, "垂直斜面": deg(math.atan2(n[1], n[0])), "压斜面": deg(math.atan2(-n[1], -n[0]))}
    c = np.zeros(2); r = 0
    if body in ("滑块", "物块"):
        s = 9; c = n * s; cv.poly([t * -s, t * s, t * s + n * 2 * s, t * -s + n * 2 * s], fc="white", zorder=4); r = s
        if spec.get("画面", True):
            if th: L = 62; a, b = -t * L * .62, t * L * .62; lo, hi = (a, b) if up > 0 else (b, a); foot = np.array([hi[0], lo[1]]); cv.poly([lo, hi, foot], zorder=2, lw=1.2); cv.arc(lo, 17, *((0, th) if up > 0 else (180 - th, 180)), label=spec.get("角标", "θ"), size=fs)
            else: cv.line([-40, 40], [0, 0], lw=1.2); cv.hatch([(-40, 0), (40, 0)])
    elif body == "小球": r = 7; cv.circ((0, 0), r, fc="#e6e6e6")
    elif body == "质点": cv.dot((0, 0), 2)
    else: raise ValueError(f"“物体”写成了“{body}”，可写：滑块、小球、质点")
    tot = np.zeros(2)
    for f in F:
        a = f["向"]
        if isinstance(a, str) and a not in D: raise ValueError(f"方向“{a}”不认识，可写角度数值或：{'、'.join(D)}")
        a = D.get(a, a) if isinstance(a, str) else a; d = _u(a); tot += d * f["大小"]
        o = c; cv.vec(tuple(o), tuple(d * f["大小"] * k), f["标"], color=f.get("色", "r"), size=fs, tail=True)
        if f.get("分解"): e = o + d * f["大小"] * k; q1 = o + t * np.dot(e - o, t); q2 = o + n * np.dot(e - o, n); [cv.dash([e[0], q[0]], [e[1], q[1]]) for q in (q1, q2)]; [cv.arrow(tuple(o), tuple(q), color="k", ls=(0, (4, 2.4)), lw=.8, ms=7) for q in (q1, q2)]
    want = spec.get("合力", 0); info = [f"合力 Fx = {num(round(float(tot[0]), 3))}，Fy = {num(round(float(tot[1]), 3))}；沿斜面 {num(round(float(np.dot(tot, t)), 3))}，垂直斜面 {num(round(float(np.dot(tot, n)), 3))}"]
    if want != "不核对":
        w = np.zeros(2) if want in (0, None) else np.array(want, float)
        if np.hypot(*(tot - w)) > .02 * mx: guard.issue(f"各力合成得 ({num(round(float(tot[0]), 2))}, {num(round(float(tot[1]), 2))})，与声明的合力 {want} 不符。检查力的大小、方向，或补上漏画的力")
    if spec.get("运动"): m = spec["运动"]; a = D.get(m["向"], m["向"]) if isinstance(m["向"], str) else m["向"]; q = c + _u(a) * 0 + np.array([r + 34, r + 30]); cv.vec(tuple(q), tuple(_u(a) * 24), m["标"], size=fs)
    return cv.save(out, spec.get("dpi", 400)), info


# ================================================================ 纸带
def draw_tape(spec, out):
    """纸带：由运动规律算点位，或直接给计数点到首点的距离（cm）。
    {"type":"tape","间隔":0.1,"初速度":0.20,"加速度":0.50,"点数":6,"点名":"0 1 2 3 4 5","刻度尺":true,"标距":"累计|相邻|无"}  或  "位置":[0,1.20,...]
    程序按显示的距离（两位小数）反算逐差法加速度并核对，防止图上数据与答案对不上。"""
    T = spec.get("间隔", .1); cv = Canvas(); fs = spec.get("fontsize", 9.5); X = spec.get("位置"); n = spec.get("点数", 6)
    if X is None: v0, a = spec["初速度"], spec["加速度"]; X = [100 * (v0 * i * T + a * (i * T) ** 2 / 2) for i in range(n)]
    X = [float(x) for x in X]; n = len(X); k = 28.35 * spec.get("比例", min(1, 14 / max(X[-1], 1))); nd = spec.get("小数", 2); R = [round(x, nd) for x in X]; names = str(spec.get("点名", " ".join(map(str, range(n))))).split(); H = 21
    if any(b <= a for a, b in zip(X, X[1:])): guard.issue("计数点位置没有逐个增大")
    cv.poly([(-14, 0), (X[-1] * k + 16, 0), (X[-1] * k + 16, H), (-14, H)], lw=1); sty = spec.get("标距", "累计")
    for x, nm in zip(X, names): cv.dot((x * k, H * .42), 1.5); cv.text(x * k, H * .42 + 8.5, nm if not nm.isdigit() else nm, fs - 1, fixed=True)
    if sty == "累计":
        for j, r in enumerate(R[1:]): y = -9 - 13 * j; cv.line([X[j + 1] * k] * 2, [-1, y - 3], lw=.5, deco=True); cv.dim((0, y), (X[j + 1] * k, y), f"{r:.{nd}f}", 0, fs - 1, ext=False)
        cv.line([0, 0], [-1, -9 - 13 * (n - 2) - 3], lw=.5, deco=True); cv.text(X[-1] * k + 6, -9 - 13 * (n - 2), "单位：cm", fs - 1, ha="left")
    elif sty == "相邻":
        for j in range(n - 1): cv.dim((X[j] * k, 0), (X[j + 1] * k, 0), f"{R[j + 1] - R[j]:.{nd}f}", -11, fs - 1)
        cv.text(X[-1] * k + 14, -11, "单位：cm", fs - 1, ha="left")
    if spec.get("刻度尺"):
        y0 = -6 if sty == "无" else cv.b[1] - 8; e = int(X[-1]) + 2; cv.poly([(-14, y0 - 24), (e * k, y0 - 24), (e * k, y0), (-14, y0)], lw=1)
        for m in range(0, e * 10 - 2): h = 9 if m % 10 == 0 else 6.5 if m % 5 == 0 else 4; cv.line([m * k / 10] * 2, [y0, y0 - h], lw=.45, deco=True); m % 10 == 0 and cv.text(m * k / 10, y0 - 15, str(m // 10), fs - 2, fixed=True)
        cv.text(e * k - 8, y0 - 15, "cm", fs - 2, fixed=True)
    d = np.diff(R) / 100; m = (n - 1) // 2; info = [f"相邻间隔(cm)：{'、'.join(f'{x * 100:.{nd}f}' for x in d)}"]
    if m: a = (sum(d[-m:]) - sum(d[-2 * m:-m])) / (m * m * T * T); info.append(f"按图上数据用逐差法：a = {a:.3f} m/s²"); info += [f"点 {names[i]} 的瞬时速度 = {(R[i + 1] - R[i - 1]) / 100 / (2 * T):.3f} m/s" for i in range(1, n - 1)]
    if m and spec.get("加速度") and abs(a - spec["加速度"]) > .03 * abs(spec["加速度"]) + .005: guard.issue(f"按图上两位小数的数据算得 a = {a:.3f} m/s²，与设定 {spec['加速度']} 相差超过 3%，加大间隔或点数")
    return cv.save(out, spec.get("dpi", 400)), info


# ================================================================ 抛体频闪
def draw_projectile(spec, out):
    """平抛、斜抛的频闪点或轨迹，可带方格：{"type":"projectile","v0":1.5,"角":0,"g":10,"T":0.1,"点数":4,"从第几点":1,"格":0.05,"点名":"A B C","轨迹":true,"坐标轴":true}
    “格”是方格边长（m），点落不到格点时会提示。程序输出各点坐标、速度。"""
    v, g, T, n, s0 = spec["v0"], spec.get("g", 10), spec["T"], spec.get("点数", 4), spec.get("从第几点", 0); a = rad(spec.get("角", 0)); cv = Canvas(); fs = spec.get("fontsize", 10); I = np.arange(s0, s0 + n) * T
    f = lambda t: np.c_[v * math.cos(a) * t, v * math.sin(a) * t - g * t * t / 2]; Q = f(I); o = Q[0].copy(); Q = Q - o; W, H = np.ptp(Q[:, 0]), np.ptp(Q[:, 1]); k = spec.get("比例", min(230 / max(W, 1e-9), 200 / max(H, 1e-9))); c = spec.get("格"); info = []; names = str(spec.get("点名", "")).split()
    if c:
        nx, ny = math.ceil(W / c - 1e-6) + 1, math.ceil(H / c - 1e-6) + 1; top = Q[:, 1].max(); k = spec.get("比例", min(16 / c, 230 / (nx * c), 230 / (ny * c)))
        for i in range(nx + 1): cv.line([i * c * k] * 2, [(top - ny * c) * k, top * k], lw=.5, color="#8a8a8a", deco=True)
        for j in range(ny + 1): cv.line([0, nx * c * k], [(top - j * c) * k] * 2, lw=.5, color="#8a8a8a", deco=True)
        off = [(x, y) for x, y in Q if abs(x / c - round(x / c)) > .02 or abs(y / c - round(y / c)) > .02]
        if off: guard.note(f"有 {len(off)} 个点不在格点上，学生读不准；使 v0·T 与 g·T² 都是方格边长的整数倍即可")
    if spec.get("轨迹"): t = np.linspace(I[0], I[-1], 200); P = f(t) - o; cv.line(P[:, 0] * k, P[:, 1] * k, lw=1.0, ls=(0, (4, 2.4)) if spec["轨迹"] == "虚" else "-")
    for i, (x, y) in enumerate(Q):
        cv.dot((x * k, y * k), 2.6)
        if i < len(names): cv.text(x * k + 6, y * k + 6, names[i], fs, ha="left")
    if spec.get("坐标轴"): X, Y = Q[:, 0].max() * k + 26, Q[:, 1].min() * k - 22; cv.arrow((0, 0), (X, 0), lw=.9); cv.arrow((0, 0), (0, Y), lw=.9); cv.text(X, -9, spec.get("x标", "x"), fs); cv.text(-8, Y + 2, spec.get("y标", "y"), fs); cv.text(-7, 7, "O", fs)
    if spec.get("v0标"): cv.vec((3, 0), (30, 0) if not a else (30 * math.cos(a), 30 * math.sin(a)), spec["v0标"], size=fs)
    for i, t in enumerate(I): vy = v * math.sin(a) - g * t; info.append(f"{names[i] if i < len(names) else '点' + str(i + 1)}：t = {t:.3g} s，x = {Q[i, 0]:.4g} m，y = {Q[i, 1]:.4g} m（以首点为原点，向上为正），速率 {math.hypot(v * math.cos(a), vy):.4g} m/s")
    return cv.save(out, spec.get("dpi", 400)), info


# ================================================================ 悬挂与摆
def draw_hang(spec, out):
    """天花板下的绳、杆与小球。每根绳写与竖直方向的夹角（向右偏为正）和长度：
    {"type":"hang","绳":[{"角":30,"长":1.2,"标":"L","角标":"θ","另一侧":"虚"}],"球":"m","速度":"v0"}      单摆、圆锥摆（"圆轨迹":true）
    {"type":"hang","结点":true,"绳":[{"角":-30,"长":1},{"角":45,"长":0.8}],"重物":"m"}                    两绳共结点，程序求出两根绳的拉力之比"""
    cv = Canvas(); fs = spec.get("fontsize", 10); k = spec.get("比例", 70); R = spec["绳"]; info = []
    if spec.get("结点"):
        a, b = R[0], R[1]; A = [np.array([-math.sin(rad(-r["角"])), 0]) for r in R]; O = np.zeros(2); T = []
        for r in R: T.append(np.array([math.sin(rad(r["角"])), math.cos(rad(r["角"]))]) * r["长"] * k)
        if abs(T[0][1] - T[1][1]) > .5: guard.note(f"两根绳的悬点高度不同（{T[0][1] / k:.3g} 与 {T[1][1] / k:.3g}），程序分别画了固定点；要同一天花板，请使 长×cos角 相等")
        for r, e in zip(R, T):
            cv.line([0, e[0]], [0, e[1]], lw=1); cv.line([e[0] - 18, e[0] + 18], [e[1]] * 2, lw=1.3); cv.hatch([(e[0] - 18, e[1]), (e[0] + 18, e[1])], -1)
            if r.get("标"): m = e * .42; n = np.array([1, 0]) * np.sign(e[0]) * (-1 if r.get("角标") else 1); cv.text(m[0] + n[0] * 10, m[1], r["标"], fs)      # 有角标时字放在内侧，免得挤在一起
            if r.get("角标"): cv.dash([e[0]] * 2, [e[1], e[1] - 44]); b0 = deg(math.atan2(-e[1], -e[0])); cv.arc(e, 20, *sorted((b0 % 360, 270)), label=r["角标"], size=fs - 1, lr=24)
        d = rad(R[0]["角"]), rad(R[1]["角"]); D = math.sin(d[1] - d[0])
        if D * 1 <= 0: guard.issue("两根绳应分列结点两侧，角一负一正")
        else: info.append(f"平衡时拉力：第一根 {math.sin(d[1]) / D:.4g} mg，第二根 {-math.sin(d[0]) / D:.4g} mg")
        L = spec.get("垂", .4) * k; cv.line([0, 0], [0, -L], lw=1); _block(cv, np.array([0, -L - 14.]), np.array([1., 0]), 14, 14, spec.get("重物"), fs); cv.dot((0, 0), 1.5)
        if spec.get("结点标"): cv.text(9, -7, spec["结点标"], fs)
        return cv.save(out, spec.get("dpi", 400)), info
    r = R[0]; a = r["角"]; L = r["长"] * k; e = np.array([math.sin(rad(a)), -math.cos(rad(a))]) * L; cv.line([-26, 26], [0, 0], lw=1.3); cv.hatch([(-26, 0), (26, 0)], -1); cv.line([0, e[0]], [0, e[1]], lw=1); br = 5.5; q = e + e / L * br; cv.circ(q, br, fc="#d9d9d9", zorder=5)
    if a: cv.dash([0, 0], [0, -L - (br if spec.get("圆轨迹") else 0)])
    if r.get("角标"): cv.arc((0, 0), min(24, L * .35), *sorted((270, 270 + a)), label=r["角标"], size=fs)
    if r.get("标"): n = np.array([math.cos(rad(a)), math.sin(rad(a))]) * (1 if a >= 0 else -1); m = e * .55 + n * 9; cv.text(m[0], m[1], r["标"], fs)
    if spec.get("悬点标"): cv.text(-9, -8, spec["悬点标"], fs)
    if spec.get("圆轨迹"):
        import matplotlib.pyplot as plt
        from matplotlib.patches import Ellipse
        w = abs(q[0]); cv.patch(Ellipse((0, q[1]), 2 * w, w * .55, fc="none", ec="k", lw=.8, ls=(0, (4, 2.6)), zorder=1), [(-w, q[1] - w * .28), (w, q[1] + w * .28)]); cv.dot((0, q[1]), 1.2); g = 9.8; info.append(f"圆锥摆：角速度 ω = √(g/(L cosθ)) = {math.sqrt(g / (r['长'] * math.cos(rad(a)))):.4g} rad/s（g 取 9.8 m/s²，L 取 {r['长']} m）")
    elif spec.get("弧"): cv.arc((0, 0), L + br, 270 - abs(a), 270 + abs(a), ls=(0, (4, 2.6)), lw=.7)
    if spec.get("球"): cv.text(q[0] + (11 if a >= 0 else -11), q[1] - 6, spec["球"], fs)
    if spec.get("速度"): t = np.array([math.cos(rad(a)), math.sin(rad(a))]); cv.vec(tuple(q + t * br), tuple(t * 26), spec["速度"], size=fs)
    if spec.get("障碍"): d = spec["障碍"]; y = -d["深"] * k; cv.dot((0, y), 2); d.get("标") and cv.text(-9, y, d["标"], fs)
    return cv.save(out, spec.get("dpi", 400)), info
