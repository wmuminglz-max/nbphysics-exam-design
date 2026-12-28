"""天体与卫星轨道（orbit）：椭圆以中心天体为焦点，周期、速率由开普勒定律和能量关系算出。"""
import math
import numpy as np
from . import guard
from .common import Canvas, num, text_size


def draw_orbit(spec, out):
    """{"type":"orbit","中心":{"名":"地球","半径":1},"轨道":[{"r":1.6,"标":"Ⅰ"},{"近":1.6,"远":4.2,"标":"Ⅱ","转":0},{"r":4.2,"标":"Ⅲ"}],"卫星":[{"轨道":0,"角":120,"标":"a"}],"点":{"P":[1,"近"],"Q":[1,"远"]},"扫过":[{"轨道":1,"从":-20,"到":20,"标":"$S_1$"}]}
    圆轨道写 r，椭圆写近、远两点到中心的距离，椭圆的近点默认在左侧，“转”按逆时针转动。角从正右方量起。长度单位自定；写 "GM" 后按国际单位给出速率和周期，否则给出比值。
    变轨时椭圆与圆应在近点或远点相切，程序会核对有没有相切。"""
    O = spec["轨道"]; c = spec.get("中心") or {}; mx = max(o.get("r", o.get("远", 0)) for o in O); k = spec.get("比例", 88 / mx); cv = Canvas(); fs = spec.get("fontsize", 10); info = []; R = c.get("半径", .4); E = []; GM = spec.get("GM")
    for i, o in enumerate(O):
        if "r" in o: a, e = o["r"], 0.
        else:
            a, e = (o["近"] + o["远"]) / 2, (o["远"] - o["近"]) / (o["远"] + o["近"])
            if o["近"] > o["远"]: guard.issue(f"第 {i + 1} 条轨道的近点距离大于远点距离")
        w = math.radians(180 + o.get("转", 0)); E.append((a, e, w)); t = np.linspace(0, 2 * math.pi, 400); r = a * (1 - e * e) / (1 + e * np.cos(t - w)); cv.line(r * np.cos(t) * k, r * np.sin(t) * k, lw=1, ls="-" if o.get("线", "实") == "实" else (0, (4, 2.4)))
        if a * (1 - e) < R - 1e-9: guard.issue(f"第 {i + 1} 条轨道的近点进入了中心天体内部")
    rad = lambda i, ang: E[i][0] * (1 - E[i][1] ** 2) / (1 + E[i][1] * math.cos(math.radians(ang) - E[i][2])); pos = lambda i, ang: np.array((math.cos(math.radians(ang)), math.sin(math.radians(ang)))) * rad(i, ang) * k
    for q in spec.get("扫过", []):
        import matplotlib.pyplot as plt
        T = np.linspace(q["从"], q["到"], 80); P = [np.zeros(2)] + [pos(q["轨道"], t) for t in T]; p = plt.Polygon(P, closed=True, fc="#dcdcdc", ec="k", lw=.7, zorder=1); p._deco = True; cv.ax.add_patch(p); a, e, w = E[q["轨道"]]; rr = np.array([rad(q["轨道"], t) for t in T]); S = float(np.sum((rr[1:] ** 2 + rr[:-1] ** 2) / 4 * np.radians(np.diff(T)))); info.append(f"扫过面积 {q.get('标', '')}：{S:.4g}，占椭圆面积 {S / (math.pi * a * a * math.sqrt(1 - e * e)):.4f}，即所用时间占周期的比例")
        if q.get("标"): m = pos(q["轨道"], (q["从"] + q["到"]) / 2) * .66; cv.text(m[0], m[1], q["标"], fs, over=True)
    cv.circ((0, 0), max(R * k, 2.5), fc=c.get("填充", "#e2e2e2"), zorder=4)
    if c.get("名"):
        w, _ = text_size(c["名"], fs); cv.text(0, 0, c["名"], fs, fixed=True, over=True) if w < 2 * R * k - 3 else cv.text(0, -max(R * k, 2.5) - 8, c["名"], fs)
    for i, o in enumerate(O):
        if o.get("标"): g = o.get("标角", [62, 38, 80, 20][i % 4]); p = pos(i, g); u = p / math.hypot(*p); cv.text(*(p + u * 9), o["标"], fs)
    for s in spec.get("卫星", []):
        i, g = s["轨道"], s["角"]; p = pos(i, g); cv.dot(p, 2.6, zorder=8); u = p / math.hypot(*p); s.get("标") and cv.text(*(p + u * 11), s["标"], fs)
        if s.get("速度"): d = (pos(i, g + .5) - pos(i, g - .5)) * (1 if s.get("绕向", "逆") == "逆" else -1); d = d / math.hypot(*d); cv.vec(tuple(p), tuple(d * 24), s["速度"], size=fs)
    for n, (i, w) in (spec.get("点") or {}).items():
        g = w if isinstance(w, (int, float)) else math.degrees(E[i][2]) + (0 if w == "近" else 180); p = pos(i, g); u = p / math.hypot(*p); cv.dot(p, 1.8); cv.text(*(p + u * 9), n, fs)
    v = lambda i, r: math.sqrt(2 / r - 1 / E[i][0]); a0 = E[0][0]; A = [guard._name(o.get("标") or f"轨道{i + 1}") for i, o in enumerate(O)]
    for i, (a, e, _) in enumerate(E):
        if GM: info.append(f"{A[i]}：半长轴 {a:.4g} m，周期 {2 * math.pi * math.sqrt(a ** 3 / GM):.4g} s，近点速率 {v(i, a * (1 - e)) * math.sqrt(GM):.4g} m/s" + (f"，远点速率 {v(i, a * (1 + e)) * math.sqrt(GM):.4g} m/s" if e else ""))
        else: b = math.sqrt(1 / a0) if not E[0][1] else v(0, a0 * (1 - E[0][1])); info.append(f"{A[i]}：周期为 {A[0]} 的 {(a / a0) ** 1.5:.4g} 倍，近点速率为 {A[0]}{'' if not E[0][1] else '近点'}速率的 {v(i, a * (1 - e)) / b:.4g} 倍" + (f"，远点速率 {v(i, a * (1 + e)) / b:.4g} 倍" if e else ""))
    for i, x in enumerate(E):
        for j, y in enumerate(E):
            if x[1] and not y[1]:
                d = min(abs(x[0] * (1 - x[1]) - y[0]), abs(x[0] * (1 + x[1]) - y[0])) / y[0]
                if 1e-6 < d < .06: guard.issue(f"{A[i]} 与 {A[j]} 看上去相切，实际相差 {d * 100:.1f}%，把近点或远点距离改成与圆半径相等")
    return cv.save(out, spec.get("dpi", 400)), info
