"""立体装置图（solid）：只写三维坐标，投影、遮挡、明暗、标注由程序计算。
坐标约定：x 向右，y 向里（离开看图人），z 向上；单位任取，全图统一。"""
import math
import numpy as np
from matplotlib.path import Path
from . import guard
from .common import Canvas, text_size, num

GRAY = {"白": 1.0, "浅灰": .95, "灰": .86, "深灰": .68, "黑": .3}
PX = 5                      # 消隐用的网格：每磅 5 格
A = lambda *v: np.array(v[0] if len(v) == 1 else v, float)


def unit(v):
    v = A(v); n = np.linalg.norm(v)
    if n < 1e-12: raise ValueError("有一个方向向量写成了零向量，或两个端点重合")
    return v / n


def basis(n):
    """与法向 n 垂直的一对单位向量。竖直法向：0° 朝 x、90° 朝 y；其余：0° 水平（尽量朝右）、90° 朝上。"""
    n = unit(n)
    if abs(n[2]) > .999: return A(1, 0, 0), A(0, 1, 0)
    e1 = unit(np.cross([0, 0, 1], n)); e1 = -e1 if e1[0] < -1e-9 or (abs(e1[0]) < 1e-9 and e1[1] < 0) else e1; e2 = np.cross(n, e1); return e1, e2 if e2[2] > 0 else -e2


def outline(segs, step=5):
    """平面轮廓：[a,b] 为点；{"圆弧":[圆心],"半径":r,"角":[a0,a1]} 为圆弧。返回 (点, 是否尖角)。"""
    P, S = [], []
    for s in segs:
        if isinstance(s, dict):
            if "圆弧" not in s: raise ValueError('轮廓里的一段应写成 [a,b]，或 {"圆弧":[圆心],"半径":r,"角":[起,止]}')
            c, r, (a, b) = s["圆弧"], s["半径"], s["角"]; T = np.radians(np.linspace(a, b, max(4, int(abs(b - a) / step) + 1))); Q = [(c[0] + r * math.cos(t), c[1] + r * math.sin(t)) for t in T]
        else: Q = [tuple(map(float, s[:2]))]
        for q in Q:
            if P and math.dist(P[-1], q) < 1e-9: continue
            P.append(q)
    return np.array(P, float)


def corners(P, closed, lim=18):
    """每个点是否为尖角（相邻两段转角大于 lim 度）；开口折线的两端算尖角。"""
    n = len(P); out = []
    for i in range(n):
        if not closed and i in (0, n - 1): out.append(True); continue
        a, b = P[i] - P[i - 1], P[(i + 1) % n] - P[i]; c = np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) or 1); out.append(math.degrees(math.acos(max(-1, min(1, c)))) > lim)
    return out


class World:
    def __init__(w, spec):
        v = spec.get("视角", [30, 20])
        if v == "斜二测": w.M = A([[1, .354, 0], [0, .354, 1]]); w.f = A(.354, -1, .354); w.f /= np.linalg.norm(w.f); w.eye = unit(A(.354, -1, .354))
        else:
            if not isinstance(v, list) or len(v) != 2: raise ValueError('“视角”写 [水平角, 俯角]，如 [30,20]（站在正前方偏右 30°、俯视 20°）；或写 "斜二测"')
            a, e = map(math.radians, v); w.M = A([[math.cos(a), math.sin(a), 0], [-math.sin(a) * math.sin(e), math.cos(a) * math.sin(e), math.cos(e)]]); w.eye = w.f = A(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))
        w.k = 1.0; w.F, w.S, w.names, w.cur, w.style, w.light = [], [], {}, None, {}, unit(A(-.35, -.45, .82))

    def xy(w, P): return w.k * (np.atleast_2d(A(P)) @ w.M.T)
    def dep(w, P): return w.k * (np.atleast_2d(A(P)) @ w.f)

    # ---- 收集面与线 ----
    def face(w, P, n=None):
        P = np.atleast_2d(A(P))
        if n is None:
            n = np.zeros(3)
            for i in range(len(P)): n += np.cross(P[i] - P[0], P[(i + 1) % len(P)] - P[0])
        L = np.linalg.norm(n)
        if L > 1e-15: w.F.append((P, n / L, w.cur))

    def line(w, P, lw=1.0, **k): w.S.append(dict(P=np.atleast_2d(A(P)), lw=lw, o=w.cur, **{**w.style, **k}))

    def sweep(w, prof, frames, closed, smooth_path=True, caps=True, lw=1.0):
        """截面 prof（m×2）沿一列 (原点, u, v) 扫出实体。截面尖角、路径尖角、轮廓转折处画线。"""
        G = np.array([[o + a * u + b * v for a, b in prof] for o, u, v in frames]); n, m = G.shape[:2]; pc = corners(prof, closed); mm = m if closed else m - 1; path = G.mean(1)
        ring = np.linalg.norm(path[0] - path[-1]) < 1e-9; fc = [False] * n if smooth_path else corners(path, False); N = np.zeros((n - 1, mm, 3))
        for j in range(n - 1):
            for i in range(mm):
                a, b, c, d = G[j, i], G[j, (i + 1) % m], G[j + 1, (i + 1) % m], G[j + 1, i]; q = np.cross(c - a, d - b); L = np.linalg.norm(q); N[j, i] = q / L if L > 1e-15 else 0; w.face([a, b, c, d], q)
        s = np.sign(np.round(N @ w.eye, 9)); idx = list(range(m)) + ([0] if closed else [])
        for i in range(m):
            if pc[i]: w.line(G[:, i], lw)
            elif closed or 0 < i < m - 1:                             # 光滑曲面的外形线
                for j in range(n - 1):
                    if s[j, (i - 1) % mm] * s[j, i % mm] < 0: w.line(G[j:j + 2, i], lw)
        for j in range(n):
            if (j in (0, n - 1) and not ring) or fc[j]: w.line(G[j, idx], lw)
            elif 0 < j < n - 1 or ring:
                a, b = (j - 1) % (n - 1), j % (n - 1)
                for i in range(mm):
                    if s[a, i] * s[b, i] < 0: w.line(G[j, [i, (i + 1) % m]], lw)
        if caps and closed and not ring: w.face(G[0]); w.face(G[-1])
        return G

    def prism(w, P, d, closed=True, lw=1.0):
        """平面多边形 P（三维点）沿 d 拉伸。"""
        P = A(P); d = A(d); o = P[0]; u = unit(P[1] - P[0]); nn = np.zeros(3)
        for i in range(1, len(P) - 1): nn += np.cross(P[i] - o, P[i + 1] - o)
        v = np.cross(unit(nn), u) if np.linalg.norm(nn) > 1e-12 else unit(np.cross(unit(d), u)); prof = np.c_[(P - o) @ u, (P - o) @ v]; w.sweep(prof, [(o, u, v), (o + d, u, v)], closed, lw=lw)

    # ---- 光栅消隐 ----
    def zbuf(w, faces, box, shade=False):
        x0, y0, x1, y1 = box; W, H = int((x1 - x0) * PX) + 3, int((y1 - y0) * PX) + 3; Z = np.full((H, W), -np.inf); I = np.full((H, W), np.nan) if shade else None
        for P, n, o in faces:
            q = w.xy(P); d = w.dep(P); lo, hi = q.min(0), q.max(0); ar = abs(np.sum(q[:, 0] * np.roll(q[:, 1], -1) - q[:, 1] * np.roll(q[:, 0], -1))) / 2
            if ar < 1e-3: continue
            c, *_ = np.linalg.lstsq(np.c_[q - q[0], np.ones(len(q))], d, rcond=None); i0, i1 = max(0, int((lo[0] - x0) * PX)), min(W, int((hi[0] - x0) * PX) + 2); j0, j1 = max(0, int((lo[1] - y0) * PX)), min(H, int((hi[1] - y0) * PX) + 2)
            if i1 <= i0 or j1 <= j0: continue
            X, Y = np.meshgrid(x0 + (np.arange(i0, i1) + .5013) / PX, y0 + (np.arange(j0, j1) + .4987) / PX); m = Path(np.vstack([q, q[:1]])).contains_points(np.c_[X.ravel(), Y.ravel()]).reshape(X.shape); z = c[0] * (X - q[0, 0]) + c[1] * (Y - q[0, 1]) + c[2]; m &= z > Z[j0:j1, i0:i1]; Z[j0:j1, i0:i1][m] = z[m]
            if shade:
                b = o["灰度"]; n = n if n @ w.eye > 0 else -n; I[j0:j1, i0:i1][m] = b if b >= 1 else np.clip(b * (.80 + .22 * max(0, n @ w.light)), 0, 1)
        return Z, I

    @staticmethod
    def soft(Z):
        """每格取邻域最小深度：线贴在自己的面上时不会被误判为遮挡。"""
        E = np.pad(Z, 1, constant_values=-np.inf); return np.min([E[1 + a:E.shape[0] - 1 + a, 1 + b:E.shape[1] - 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)], 0)

    def vis(w, P, Z, box, eps=.7):
        q, d = w.xy(P), w.dep(P); i, j = ((q[:, 0] - box[0]) * PX).astype(int), ((q[:, 1] - box[1]) * PX).astype(int); ok = (i >= 0) & (j >= 0) & (i < Z.shape[1]) & (j < Z.shape[0]); r = np.ones(len(q), bool); r[ok] = d[ok] >= Z[j[ok], i[ok]] - eps; return r

    def dense(w, P, step=.4):
        q = w.xy(P); out = []
        for a, b, p, r in zip(P[:-1], P[1:], q[:-1], q[1:]): n = max(1, int(np.hypot(*(r - p)) / step)); out.append(a + (b - a) * np.linspace(0, 1, n, endpoint=False)[:, None])
        return np.vstack(out + [P[-1:]])


def runs(m):
    """布尔列 → [(起, 止, 值)]"""
    c = np.flatnonzero(np.diff(m.astype(int))) + 1; e = np.r_[0, c, len(m)]; return [(a, b, bool(m[a])) for a, b in zip(e[:-1], e[1:])]


KINDS = ["长方体", "板", "拉伸体", "轨道", "传送带", "圆柱", "圆筒", "球", "螺绕环", "螺线管", "弹簧", "圆", "面", "条", "导线", "曲线", "箭头", "磁场", "坐标轴", "尺寸", "角", "粒子轨迹", "安培力", "洛伦兹力", "点", "粒子", "标注", "文字"]
SOLID = {"长方体", "板", "拉伸体", "轨道", "传送带", "圆柱", "圆筒", "球", "螺绕环", "螺线管", "弹簧", "圆", "面", "条"}
SIDE = {"上": (0, 1), "下": (0, -1), "左": (-1, 0), "右": (1, 0), "左上": (-.75, .75), "右上": (.75, .75), "左下": (-.75, -.75), "右下": (.75, -.75)}
COMPASS = ["右", "右上", "上", "左上", "左", "左下", "下", "右下"]


def circle(c, n, r, a0=0, a1=360, m=None):
    e1, e2 = basis(n); T = np.radians(np.linspace(a0, a1, m or max(12, int(abs(a1 - a0) / 4) + 1))); return A(c) + r * (np.cos(T)[:, None] * e1 + np.sin(T)[:, None] * e2)


def smooth(P):
    from scipy.interpolate import splprep, splev
    P = np.asarray(P, float); t = splprep(P.T, s=0, k=min(3, len(P) - 1))[0]; return np.array(splev(np.linspace(0, 1, 30 * len(P)), t)).T


def trace(e, info):
    """三维匀强区域里的带电粒子轨迹（四阶龙格—库塔）。"""
    x, v = A(e["起点"]), A(e["v"]); qm = float(e["比荷"]); Z = e["场"]; stop = e.get("到"); T = e.get("时长")
    def fld(p):
        E, B = np.zeros(3), np.zeros(3)
        for z in Z:
            if "柱" in z: (c0, c1), r = map(A, z["柱"]), z["半径"]; u = unit(c1 - c0); s = (p - c0) @ u; hit = 0 <= s <= np.linalg.norm(c1 - c0) and np.linalg.norm(p - c0 - s * u) <= r
            elif "范围" in z: hit = all(a <= t <= b for t, (a, b) in zip(p, z["范围"]))
            else: raise ValueError('“场”里每一项要写 "范围":[[x0,x1],[y0,y1],[z0,z1]] 或 "柱":[[轴端],[轴端]] 加 "半径"')
            if hit: E = E + A(z.get("E", [0, 0, 0])); B = B + A(z.get("B", [0, 0, 0]))
        return E, B
    if stop is None and T is None: raise ValueError('“粒子轨迹”要写 "到":["y",4.0]（到达哪个平面停下）或 "时长"')
    span = abs(stop[1] - x["xyz".index(stop[0])]) if stop else np.linalg.norm(v) * T; h = span / np.linalg.norm(v) / 4000; f = lambda x, v: (v, qm * (lambda EB: EB[0] + np.cross(v, EB[1]))(fld(x))); P = [x]; t = 0
    for _ in range(200000):
        a = f(x, v); b = f(x + h / 2 * a[0], v + h / 2 * a[1]); c = f(x + h / 2 * b[0], v + h / 2 * b[1]); d = f(x + h * c[0], v + h * c[1]); y, u = x + h / 6 * (a[0] + 2 * b[0] + 2 * c[0] + d[0]), v + h / 6 * (a[1] + 2 * b[1] + 2 * c[1] + d[1]); t += h
        if stop:
            i = "xyz".index(stop[0]); s0, s1 = x[i] - stop[1], y[i] - stop[1]
            if s0 * s1 <= 0 and abs(s0) > 1e-15: g = s0 / (s0 - s1); x = x + g * (y - x); P.append(x); break
        x, v = y, u; P.append(x)
        if T is not None and t >= T: break
        if np.linalg.norm(x - A(e["起点"])) > 60 * span: raise ValueError("粒子没有到达“到”所写的平面，请核对电性、磁场方向和场区范围")
    else: raise ValueError("粒子没有到达“到”所写的平面，请核对电性、磁场方向和场区范围")
    info.append({"粒子轨迹终点": [float(f"{q:.4g}") for q in x], "用时": float(f"{t:.4g}"), "末速度": [float(f"{q:.4g}") for q in v]}); return np.array(P[::max(1, len(P) // 400)] + [P[-1]])


def draw_solid(spec, out):
    w = World(spec); fs = spec.get("fontsize", 10); info, late, objs = [], [], spec["物体"]; hid0 = spec.get("隐藏线", "不画"); line_only = spec.get("线稿", False)
    if hid0 not in ("不画", "虚线"): raise ValueError('“隐藏线”只能写 "不画" 或 "虚线"')

    def pt(v):
        """坐标，或 "名.始/末/心/顶"。"""
        if isinstance(v, str):
            n, _, a = v.partition(".")
            if n not in w.names or (a or "心") not in w.names[n]: raise ValueError(f"接点“{v}”不存在。可用：" + "；".join(f"{k}.{'/'.join(d)}" for k, d in w.names.items()))
            return w.names[n][a or "心"]
        if not isinstance(v, list) or len(v) != 3: raise ValueError(f"三维坐标要写成 [x, y, z]，现在是 {v}")
        return A(v)

    for i, e in enumerate(objs):
        kind = next((k for k in KINDS if dict.__contains__(e, k)), None)
        if kind is None: raise ValueError(f"第 {i + 1} 个物体没有写种类。可用：{'、'.join(KINDS)}")
        v = e[kind]; name = e.get("名", f"第{i + 1}项（{kind}）"); g = e.get("填充", "白" if line_only else "浅灰"); clear = e.get("透明", False)
        if g not in GRAY and g != "无": raise ValueError(f"“{name}”的填充可写：{'、'.join(GRAY)}、无")
        w.cur = {"灰度": 1.0 if line_only and g != "黑" else GRAY.get(g, 1.0), "名": name, "透明": clear or g == "无", "种类": kind}; lw = e.get("线宽", 1.0); w.style = dict(hid=e.get("隐藏线", hid0), top=e.get("总在前", False)); nm = {}
        if kind == "长方体":
            o, (a, b, c) = pt(v), e["尺寸"]; t = math.radians(e.get("转", 0)); m = o + A(a, b, 0) / 2; R = A([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1]]); w.prism([m + R @ (o + A(p) - m) for p in ((0, 0, 0), (a, 0, 0), (a, b, 0), (0, b, 0))], [0, 0, c], lw=lw); nm = {"心": o + A(a, b, c) / 2, "顶": o + A(a / 2, b / 2, c)}
        elif kind == "板":
            P = [pt(p) for p in v]; n = unit(np.cross(P[1] - P[0], P[2] - P[0])); t = e.get("厚", 0)
            if any(abs((p - P[0]) @ n) > 1e-6 * (1 + np.linalg.norm(P[1] - P[0])) for p in P): raise ValueError(f"“{name}”的几个顶点不在同一平面")
            if t: w.prism(P, n * t, lw=lw)
            else: w.face(P); w.line(P + P[:1], lw)
            nm = {"心": np.mean(P, 0)}
        elif kind == "拉伸体":
            pl = e.get("平面", "xz"); z0, L, op = e.get("位置", 0), e["拉伸"], e.get("开口", False); Q = outline(v); f = {"xz": lambda a, b: (a, z0, b), "xy": lambda a, b: (a, b, z0), "yz": lambda a, b: (z0, a, b)}.get(pl)
            if f is None: raise ValueError('“平面”只能写 "xz"、"xy"、"yz"')
            d = A({"xz": (0, L, 0), "xy": (0, 0, L), "yz": (L, 0, 0)}[pl]); o, u, vv = A(f(0, 0)), A(f(1, 0)) - A(f(0, 0)), A(f(0, 1)) - A(f(0, 0))
            if not op and np.linalg.norm(Q[0] - Q[-1]) < 1e-9: Q = Q[:-1]
            w.sweep(Q, [(o, u, vv), (o + d, u, vv)], not op, lw=lw); nm = {"心": o + d / 2 + Q.mean(0)[0] * u + Q.mean(0)[1] * vv}
        elif kind == "轨道":
            Q = outline(v, 4); z = e.get("高度", 0); b, h, t, wl = e["内宽"], e.get("壁高", 0), e.get("壁厚", e["内宽"] * .06), e.get("壁", "两侧"); bt = e.get("底厚", t); L = wl in ("两侧", "左") and h > 0; R = wl in ("两侧", "右") and h > 0
            if wl not in ("两侧", "左", "右", "无"): raise ValueError('“壁”可写 两侧、左、右、无（左右按前进方向分）')
            s = [(-b / 2 - (t if L else 0), 0), (b / 2 + (t if R else 0), 0)] + ([(b / 2 + t, bt + h), (b / 2, bt + h)] if R else []) + [(b / 2, bt), (-b / 2, bt)] + ([(-b / 2, bt + h), (-b / 2 - t, bt + h)] if L else [])
            D = np.diff(Q, axis=0); D = D / np.linalg.norm(D, axis=1)[:, None]; fr = []
            for j, q in enumerate(Q): a, c = D[max(0, j - 1)], D[min(len(D) - 1, j)]; k = (a + c) / (np.linalg.norm(a + c) or 1); r = A(k[1], -k[0], 0) / max(.3, k @ c); fr.append((A(q[0], q[1], z - bt), r, A(0, 0, 1)))
            w.sweep(np.array(s, float), fr, True, smooth_path=not any(corners(Q, False)[1:-1]), lw=lw); nm = {"始": A(*Q[0], z), "末": A(*Q[-1], z)}
        elif kind == "传送带":
            p, q = map(pt, v); r, b = e["轮半径"], e["宽"]; u = unit(q - p); s = unit(np.cross(u, [0, 0, 1])); up = np.cross(s, u); L = np.linalg.norm(q - p); T = np.radians(np.linspace(-90, 90, 19)); prof = [(L + r * math.cos(t), r * math.sin(t)) for t in T] + [(-r * math.cos(t), -r * math.sin(t)) for t in T]
            w.sweep(np.array(prof), [(p - r * up + s * b / 2, u, up), (p - r * up - s * b / 2, u, up)], True, lw=lw); near = s if s @ w.eye > 0 else -s
            for c in (p, q): w.line(circle(c - r * up + near * b / 2 * 1.001, s, r * .8), .8); w.line(circle(c - r * up + near * b / 2 * 1.001, s, r * .12), .8)
            nm = {"始": p, "末": q}
        elif kind in ("圆柱", "圆筒"):
            p, q = map(pt, v); r = e["半径"]; n = q - p; e1, e2 = basis(n); T = np.radians(np.arange(0, 360, 5)); C = np.c_[r * np.cos(T), r * np.sin(T)]; w.sweep(C, [(p, e1, e2), (q, e1, e2)], True, caps=kind == "圆柱", lw=lw); nm = {"始": p, "末": q, "心": (p + q) / 2}
            if kind == "圆筒":
                ri = e.get("内半径", r * .9); w.sweep(C * ri / r, [(p, e1, e2), (q, e1, e2)], True, caps=False, lw=lw)
                for c in (p, q):
                    for a, b in zip(range(72), list(range(1, 72)) + [0]): w.face([c + C[a] @ [e1, e2], c + C[b] @ [e1, e2], c + C[b] @ [e1, e2] * ri / r, c + C[a] @ [e1, e2] * ri / r])
        elif kind == "球":
            c, r = pt(v), e["半径"]; T, U = np.radians(np.arange(0, 361, 10)), np.radians(np.arange(-90, 91, 10)); S = lambda t, p: c + r * A(math.cos(p) * math.cos(t), math.cos(p) * math.sin(t), math.sin(p))
            for a, b in zip(T[:-1], T[1:]):
                for m, n in zip(U[:-1], U[1:]): w.face([S(a, m), S(b, m), S(b, n), S(a, n)] if abs(m) < 1.57 and abs(n) < 1.57 else [S(a, m), S(b, m), S(b, n)] if abs(n) > 1.57 else [S(a, m), S(b, n), S(a, n)])
            w.line(circle(c, w.eye, r) + w.eye * r * .02, lw); nm = {"心": c, "顶": c + A(0, 0, r)}
        elif kind == "螺绕环":
            c, n, N = pt(v), unit(e["法向"]), int(e["匝数"]); e1, e2 = basis(n); a0, a1 = e.get("绕线范围", [0, 360]); rad = lambda t: math.cos(t) * e1 + math.sin(t) * e2; wl = e.get("绕线粗", .7)
            if "截面半径" in e:
                R, r = e["半径"], e["截面半径"]; T = np.radians(np.linspace(0, 360, 97)); U = np.radians(np.arange(0, 360, 10)); prof = np.c_[r * np.cos(U), r * np.sin(U)]
                G = np.array([[c + (R + x) * rad(t) + y * n for x, y in prof] for t in T])
                for j in range(96):
                    for i2 in range(36): w.face([G[j, i2], G[j, (i2 + 1) % 36], G[j + 1, (i2 + 1) % 36], G[j + 1, i2]])
                for s in (0, math.pi):
                    P = []
                    for t in np.radians(np.linspace(0, 360, 361)): th = math.atan2(-(rad(t) @ w.eye), n @ w.eye) + s; P.append(c + R * rad(t) + r * 1.004 * (math.cos(th) * rad(t) + math.sin(th) * n))
                    w.line(P, lw)
                loop = lambda t: [c + R * rad(t) + r * 1.02 * (math.cos(x) * rad(t) + math.sin(x) * n) for x in np.linspace(0, 2 * math.pi, 41)]; mid = R
            else:
                ra, rb, b = e["内半径"], e["外半径"], e["厚"]; T = np.radians(np.arange(0, 360, 5))
                for r in (ra, rb): w.sweep(np.c_[r * np.cos(T), r * np.sin(T)], [(c - n * b / 2, e1, e2), (c + n * b / 2, e1, e2)], True, caps=False, lw=lw)
                for z in (-b / 2, b / 2):
                    for t, u in zip(T, np.roll(T, -1)): w.face([c + z * n + ra * rad(t), c + z * n + rb * rad(t), c + z * n + rb * rad(u), c + z * n + ra * rad(u)])
                d = .004 * rb; loop = lambda t: [c + x * rad(t) + z * n for x, z in ((ra - d, -b / 2 - d), (rb + d, -b / 2 - d), (rb + d, b / 2 + d), (ra - d, b / 2 + d), (ra - d, -b / 2 - d))]; mid = (ra + rb) / 2
            full = abs(a1 - a0) >= 360; K = [a0 + (a1 - a0) * j / (N if full else max(1, N - 1)) for j in range(N)]
            for t in K: w.line(loop(math.radians(t)), wl)
            nm = {"心": c, "始": A(loop(math.radians(K[0]))[-1]), "末": A(loop(math.radians(K[-1]))[-1])}
        elif kind in ("螺线管", "弹簧"):
            p, q = map(pt, v); r, N = e["半径"], e["匝数"]; e1, e2 = basis(q - p); T = np.linspace(0, 2 * math.pi * N, int(48 * N) + 1); a = math.radians(e.get("起始角", -90)); H = p + (q - p) * (T / T[-1])[:, None] + r * (np.cos(T + a)[:, None] * e1 + np.sin(T + a)[:, None] * e2)
            if kind == "螺线管":
                core = e.get("芯"); C = np.radians(np.arange(0, 360, 10)); ext = unit(q - p) * np.linalg.norm(q - p) * (.08 if core else 0); keep = w.cur; ln = len(w.S)
                w.cur = {**keep, "透明": not core, "灰度": GRAY.get(core, .95) if core else 1.0}; w.sweep(np.c_[np.cos(C), np.sin(C)] * r * .97, [(p - ext, e1, e2), (q + ext, e1, e2)], True, lw=.8)
                if not core: del w.S[ln:]
                w.line(H, e.get("线宽", 1.1), **({} if core else dict(back="细"))); w.cur = keep
            else: w.line(H, e.get("线宽", .9), back="细")
            nm = {"始": H[0], "末": H[-1], "心": (p + q) / 2}
        elif kind == "圆":
            c, n, r = pt(v), e["法向"], e["半径"]; a = e.get("弧", [0, 360]); P = circle(c, n, r, *a); w.line(P, e.get("线宽", 1.3)); nm = {"心": c, "始": P[0], "末": P[-1]}
            if dict.__contains__(e, "填充") and g != "无": w.face(P[:-1] if a[1] - a[0] >= 360 else P)
        elif kind == "面":
            P = [pt(p) for p in v]; nm = {"心": np.mean(P, 0)}
            if g != "无": w.face(P)
            w.line(P + P[:1], e.get("线宽", .8), dash=e.get("虚线", False))
        elif kind == "条":
            p, q = map(pt, v); a, b = e["截面"]; u = unit(q - p); s = unit(np.cross(u, [0, 0, 1]) if abs(u[2]) < .999 else A(1, 0, 0)); t = np.cross(s, u); w.sweep(A([[-a / 2, -b / 2], [a / 2, -b / 2], [a / 2, b / 2], [-a / 2, b / 2]]), [(p, s, t), (q, s, t)], True, lw=lw); nm = {"始": p, "末": q, "心": (p + q) / 2}
        elif kind in ("导线", "曲线"):
            P = A([pt(p) for p in v]); P = smooth(P) if e.get("平滑", kind == "曲线") and len(P) > 2 else P; w.line(P, e.get("线宽", 1.0), dash=e.get("虚线", False)); nm = {"始": P[0], "末": P[-1]}
            if e.get("箭头位置") is not None: late.append(("mid", e, P, name))
        elif kind == "粒子轨迹":
            v2 = guard.wrap(v) if not isinstance(v, guard.Spec) else v; P = trace(v2, info); w.line(P, e.get("线宽", 1.0), dash=e.get("虚线", False)); nm = {"始": P[0], "末": P[-1]}; late.append(("mid", {"箭头位置": e.get("箭头位置", .5)}, P, name))
        else: late.append((kind, e, v, name))
        if "名" in e or nm: w.names[name] = nm
        if "文字" in e and kind in SOLID and kind != "文字": late.append(("label", e, nm.get("心", next(iter(nm.values()), None)), name))

    # ---- 矢量、轴、尺寸：先换成端点，参与定比例 ----
    V, ext = [], []
    for kind, e, v, name in late:
        if kind == "箭头":
            if "方向" in e: p = pt(v); q = p + unit(e["方向"]) * e["长"]
            else:
                if len(v) != 2: raise ValueError(f"“{name}”：箭头写 [起点, 终点]，或写起点再加“方向”“长”")
                p, q = map(pt, v)
            V.append((p, q, e, name, e.get("线宽", 1.1)))
        elif kind == "磁场":
            d = unit(v); R, nn = e["区域"], e["排"]; L = e["长"]; k = 0
            for x in _sp(R[0], nn[0]):
                for y in _sp(R[1], nn[1]):
                    for z in _sp(R[2], nn[2]): V.append((A(x, y, z) - d * L / 2, A(x, y, z) + d * L / 2, e if k == 0 else {}, name if k == 0 else "", .8)); k += 1
        elif kind == "坐标轴":
            o = pt(v); L = e["长"]; neg = e.get("负向", 0); N = e.get("名称", ["x", "y", "z"])
            for j in range(3):
                if L[j]: u = np.eye(3)[j]; V.append((o - u * neg * L[j], o + u * L[j], {"文字": N[j]}, f"坐标轴 {N[j]}", .8))
            if e.get("原点", "O"): ext.append(("点", {"文字": e.get("原点", "O"), "偏": e.get("原点偏", "左下"), "无点": True, "允许遮挡": True}, o, "原点"))
        elif kind in ("安培力", "洛伦兹力"):
            B = A(e["B"])
            if kind == "安培力": p, q = map(pt, v); F = np.cross(q - p, B); s = (p + q) / 2; what = "电流方向按两端点的先后"
            else:
                s = pt(v); sg = {"正": 1, "负": -1}.get(e["电性"])
                if sg is None: raise ValueError('“电性”写 "正" 或 "负"')
                F = sg * np.cross(A(e["v"]), B); what = f"带{e['电性']}电"
            if np.linalg.norm(F) < 1e-12: guard.issue(f"“{name}”：导线（或速度）与磁场平行，不受力，不应画这个力"); continue
            u = unit(F); V.append((s, s + u * e["长"], e, name, 1.2)); info.append({name: "方向 " + _dir(u), "依据": what})
        else: ext.append((kind, e, v, name))
    pts = [P for P, *_ in w.F] + [s["P"] for s in w.S] + [A([p, q]) for p, q, *_ in V] + [np.atleast_2d(x[2] if isinstance(x[2], np.ndarray) else pt(x[2])) for x in ext if x[0] in ("点", "粒子")]
    if not pts: raise ValueError("“物体”里没有可画的东西")
    q = w.xy(np.vstack(pts)); span = q.max(0) - q.min(0); W0, H0 = spec.get("宽度", 230), spec.get("高度上限", 260); w.k = spec.get("比例") or min(W0 / max(span[0], 1e-9), H0 / max(span[1], 1e-9)); q = w.xy(np.vstack(pts)); lo, hi = q.min(0) - 6, q.max(0) + 6; box = (*lo, *hi)

    # ---- 遮挡与填色 ----
    solid = [f for f in w.F if not f[2]["透明"]]; Z, I = w.zbuf(solid, box, True); Zs = w.soft(Z); cv = Canvas()
    if solid:
        m = np.isnan(I); C = np.dstack([np.where(m, 1, I)] * 3 + [~m]); cv.ax.imshow(C, extent=(box[0], box[0] + I.shape[1] / PX, box[1], box[1] + I.shape[0] / PX), origin="lower", aspect="auto", zorder=1, interpolation="antialiased"); cv.grow(*q[[0]])
    own = {}

    def pen(X, ls, lw, col="k", z=3): cv.line(X[:, 0], X[:, 1], lw=lw, color=col, ls=ls, zorder=z)

    def stroke(s):
        P = w.dense(s["P"]); X = w.xy(P); o = s["o"]; dash = (0, (4, 2.6)) if s.get("dash") else "-"
        if s.get("top"): pen(X, dash, s["lw"]); return 1.0
        see = w.vis(P, Zs, box); back = None
        if o and o["透明"]:
            if id(o) not in own: own[id(o)] = w.soft(w.zbuf([f for f in w.F if f[2] is o], box)[0])
            back = ~w.vis(P, own[id(o)], box)
        code = see.astype(int) * (2 if back is None else 1) + (see & ~back if back is not None else 0); tot = 0       # 0 被别的物体挡住，1 在自身背面，2 看得见
        c = np.flatnonzero(np.diff(code)) + 1; E = np.r_[0, c, len(code)]
        for a, b in zip(E[:-1], E[1:]):
            Y = X[max(0, a - (a > 0)):b + (b < len(X))]; L = np.hypot(*np.diff(Y, axis=0).T).sum() if len(Y) > 1 else 0
            if len(Y) < 2 or (L < 1.1 and b - a < len(X)): continue
            if code[a] == 2: pen(Y, dash, s["lw"]); tot += L
            elif code[a] == 1:
                if s.get("back") == "细": pen(Y, "-", s["lw"] * .55, "#555555", 2.6)
                elif s["hid"] == "虚线" or s.get("back") == "虚线": pen(Y, (0, (3, 2)), .7, z=2.6)
                else: pen(Y, "-", s["lw"] * .6, "#666666", 2.6)
                tot += L
            elif s["hid"] == "虚线": pen(Y, (0, (3, 2)), .7, z=2.6)
        return tot
    seen = {}
    for s in w.S:
        k = s["o"]["名"] if s["o"] else ""; seen[k] = seen.get(k, 0) + stroke(s)
    for k, t in seen.items():
        if t < 3 and k: guard.issue(f"“{k}”几乎看不见（被挡住或太小），请换视角、移动位置或放大尺寸")

    # ---- 矢量 ----
    def shown(p): return bool(w.vis(A([p]), Zs, box, 1.2)[0])
    for p, q3, e, name, lw in V:
        a, b = w.xy([p, q3]); d = b - a; L = np.hypot(*d); true = w.k * np.linalg.norm(q3 - p); P = w.dense(A([p, q3])); m = w.vis(P, Zs, box) if not e.get("总在前") else np.ones(len(P), bool); X = w.xy(P); col = "k"
        if true > 1 and L < max(9, .28 * true) and name: guard.issue(f"“{name}”几乎正对看图人，看不出方向（画出来只有 {L:.0f} 磅），请换“视角”")
        if name and m.mean() < .35: guard.issue(f"“{name}”大部分被物体挡住，请换位置、换视角，或写 \"总在前\": true")
        ls = (0, (4, 2.6)) if e.get("虚线") else "-"
        for i0, i1, ok in runs(m):
            if ok and i1 - i0 > 1:
                if i1 == len(P): cv.arrow(tuple(X[i0]), tuple(X[-1]), lw=lw, ms=8.5, ls=ls, zorder=5)
                else: pen(X[i0:i1 + 1], ls, lw, z=5)
        if e.get("双向"): cv.arrow(tuple(X[min(len(X) - 1, 8)]), tuple(X[0]), lw=lw, ms=8.5, zorder=5)
        t = e.get("文字")
        if t:
            u = d / (L or 1); ws, hs = text_size(t, fs); where = e.get("文字在", "末端")
            if where == "中间": n = A(-u[1], u[0]) if u[0] >= 0 else A(u[1], -u[0]); c = (a + b) / 2 + n * (3 + abs(n[0]) * ws / 2 + abs(n[1]) * hs / 2)
            elif where == "起点": c = a - u * (3 + abs(u[0]) * ws / 2 + abs(u[1]) * hs / 2)
            else: c = b + u * (3 + abs(u[0]) * ws / 2 + abs(u[1]) * hs / 2)
            cv.text(c[0], c[1], t, fs)
        if name: info.append({name + (f" {t}" if t else ""): f"三维方向 {_dir(unit(q3 - p))}；图上朝{COMPASS[int(round(math.degrees(math.atan2(d[1], d[0])) / 45)) % 8]}"})

    # ---- 标注 ----
    def put(p2, s, side, gap=3.5):
        u = A(SIDE[side]) if isinstance(side, str) else A(side); ws, hs = text_size(s, fs)
        if isinstance(side, str): cv.text(p2[0] + u[0] * (gap + ws / 2), p2[1] + u[1] * (gap + hs / 2), s, fs)
        else: cv.text(p2[0] + u[0], p2[1] + u[1], s, fs)
    for kind, e, v, name in ext:
        if kind in ("点", "粒子"):
            p = v if isinstance(v, np.ndarray) else pt(v); a = w.xy(p)[0]; t = e.get("文字"); side = e.get("偏", "右上")
            if isinstance(side, str) and side not in SIDE: raise ValueError(f"“偏”可写 {'、'.join(SIDE)}，或 [右移磅数, 上移磅数]")
            ok = e.get("允许遮挡")
            if not shown(p) and not ok: guard.issue(f"点“{t or name}”被前面的物体挡住，图上看不见。换视角、移动位置；确实要透视标出时写 \"允许遮挡\": true")
            if kind == "粒子":
                r = e.get("半径", 4.6); sy = e.get("符号", ""); cv.circ(a, r, fc=e.get("色", "white") if e.get("色") != "黑" else "k", lw=.9, zorder=7)
                if sy in ("+", "＋", "正"): cv.line([a[0] - r * .55, a[0] + r * .55], [a[1]] * 2, lw=.9, zorder=8, deco=True); cv.line([a[0]] * 2, [a[1] - r * .55, a[1] + r * .55], lw=.9, zorder=8, deco=True)
                elif sy in ("-", "−", "负"): cv.line([a[0] - r * .55, a[0] + r * .55], [a[1]] * 2, lw=.9, zorder=8, deco=True)
                if t: put(a, t, side, r + 2.5)
            else:
                if not e.get("无点"): cv.dot(a, 1.5)
                if t: put(a, t, side)
        elif kind == "mid":
            P = v; X = w.xy(P); s = np.r_[0, np.cumsum(np.hypot(*np.diff(X, axis=0).T))]
            for f in (e["箭头位置"] if isinstance(e["箭头位置"], list) else [e["箭头位置"]]):
                j = min(len(X) - 2, max(0, int(np.searchsorted(s, abs(f) * s[-1])) - 1)); u = X[j + 1] - X[j]; u = u / (np.hypot(*u) or 1) * (1 if f >= 0 else -1); c = X[j] + u * 3.4; cv.arrow(tuple(c - u * 6), tuple(c), lw=.9, ms=8.5, zorder=6)
        elif kind == "尺寸":
            p, q3 = map(pt, v); off = A(e.get("偏", [0, 0, 0])); a, b, c, d = w.xy([p, q3, p + off, q3 + off])
            if np.linalg.norm(off) > 0:
                for x, y in ((a, c), (b, d)): u = (y - x) / (np.hypot(*(y - x)) or 1); cv.line(*zip(x + u * 1.5, y + u * 3), lw=.5, deco=True)
            u = (d - c); L = np.hypot(*u); u = u / (L or 1); t = e["文字"]; ws, hs = text_size(t, fs); half = (abs(u[0]) * ws + abs(u[1]) * hs) / 2 + 2; m = (c + d) / 2
            if L < 6: guard.issue(f"尺寸“{t}”几乎正对看图人，请换视角或换一条棱标注")
            if L > 2 * half + 14: cv.arrow(tuple(m - u * half), tuple(c), lw=.7, ms=6); cv.arrow(tuple(m + u * half), tuple(d), lw=.7, ms=6); cv.text(m[0], m[1], t, fs, fixed=True)
            else: cv.arrow(tuple(m), tuple(c), lw=.7, ms=5); cv.arrow(tuple(m), tuple(d), lw=.7, ms=5); n = A(-u[1], u[0]); s = e.get("文字侧", 1); cv.text(*(m + n * s * (3 + abs(n[0]) * ws / 2 + abs(n[1]) * hs / 2)), t, fs)
            info.append({f"尺寸 {t}": float(f"{np.linalg.norm(q3 - p):.4g}")})
        elif kind == "角":
            o, p, q3 = map(pt, v); a, b = unit(p - o), unit(q3 - o); th = math.acos(np.clip(a @ b, -1, 1)); deg = math.degrees(th); val = e.get("角值"); n = b - (a @ b) * a; n = unit(n); r = e["半径"]; T = np.linspace(0, th, 24); X = w.xy(o + r * (np.cos(T)[:, None] * a + np.sin(T)[:, None] * n)); pen(X, "-", .8, z=5); info.append({f"角 {e.get('文字', '')}": f"{deg:.1f}°"})
            if val is not None and abs(val - deg) > .6: guard.issue(f"角“{e.get('文字', '')}”写的是 {val}°，按坐标算是 {deg:.1f}°")
            if e.get("文字"): c = w.xy(o)[0]; m = X[12]; u = (m - c) / (np.hypot(*(m - c)) or 1); ws, hs = text_size(e["文字"], fs); cv.text(*(m + u * (2.5 + abs(u[0]) * ws / 2 + abs(u[1]) * hs / 2)), e["文字"], fs)
        elif kind == "标注":
            a = w.xy(pt(e["指向"]))[0]; dx = e.get("偏", [22, 16]); c = a + A(dx); cv.line([a[0], c[0]], [a[1], c[1]], lw=.6); ws, hs = text_size(v, fs)
            ok = e.get("允许遮挡")
            if not shown(pt(e["指向"])) and not ok: guard.issue(f"标注“{v}”指向的位置被挡住，引线会指到别的物体上")
            cv.text(c[0] + (ws / 2 + 2) * (1 if dx[0] >= 0 else -1) if abs(dx[0]) >= abs(dx[1]) * .5 else c[0], c[1] if abs(dx[0]) >= abs(dx[1]) * .5 else c[1] + (hs / 2 + 2) * (1 if dx[1] >= 0 else -1), v, fs)
        elif kind == "文字": a = w.xy(pt(e["在"]))[0]; cv.text(a[0], a[1], v, fs, bg=None)
        elif kind == "label": a = w.xy(v)[0]; side = e.get("文字偏", [0, 0]); put(a, e["文字"], side)
    info.append(f"比例：1 单位 = {w.k:.3g} 磅；视角 {spec.get('视角', [30, 20])}。x 向右、y 向里、z 向上")
    return cv.save(out, spec.get("dpi", 400)), info


def _sp(r, n): return [sum(r) / 2] if n <= 1 else np.linspace(r[0], r[1], int(n))


def _dir(u):
    """单位向量 → 文字方向。"""
    N = (("右", "左"), ("里", "外"), ("上", "下")); s = [N[i][0 if u[i] > 0 else 1] for i in range(3) if abs(u[i]) > .02]
    return ("沿" + "xyz"[int(np.argmax(np.abs(u)))] + ("轴正向" if u[int(np.argmax(np.abs(u)))] > 0 else "轴负向") + f"（向{s[0]}）") if len(s) == 1 else f"({', '.join(num(round(float(x), 3)) for x in u)})（偏{'、'.join(s)}）"
