"""仪器读数图：给出读数，程序按仪器的分度规则算出每条刻线的位置。读数与仪器精度不符时报 ⚠。"""
import math
import numpy as np
import matplotlib.pyplot as plt
from . import guard
from .common import Canvas, num, text_size

F = lambda a: np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])


def draw_meter(spec, out):
    """{"type":"meter","表":"游标卡尺","分度":20,"读数":23.70}（mm，分度 10、20、50）
    {"表":"螺旋测微器","读数":6.725}（mm）      {"表":"刻度尺","读数":[1.20,4.75]}（cm，两端所对刻度）
    {"表":"电流表","量程":0.6,"读数":0.34}（量程 0.6 或 3 A）   {"表":"电压表","量程":15,"读数":8.5}（3 或 15 V）
    {"表":"表头","量程":300,"单位":"μA","大格":6,"小格":5,"读数":180}   灵敏电流计（零点居中）写 "零点居中":true
    {"表":"多用电表","档":"×10","读数":220}（欧姆挡读数写欧姆值）  "档":"直流电压10V|直流电流10mA|直流电压2.5V|直流电压50V|直流电流100mA"
    {"表":"停表","读数":97.5}（s）   {"表":"测力计","读数":2.60}（N，量程 5 N，分度 0.1 N）
    两张表并排用 panel。读数不写进图里，输出的“标准读数”写进答案。"""
    f = {"游标卡尺": _vernier, "螺旋测微器": _micro, "刻度尺": _ruler, "电流表": _dial, "电压表": _dial, "表头": _dial, "多用电表": _multi, "停表": _watch, "测力计": _force}.get(spec["表"])
    if not f: raise ValueError(f"“表”写成了“{spec['表']}”，可写：游标卡尺、螺旋测微器、刻度尺、电流表、电压表、表头、多用电表、停表、测力计")
    cv = Canvas(); info = f(cv, spec, spec.get("fontsize", 9.5)); return cv.save(out, spec.get("dpi", 400)), info


def _vernier(cv, spec, fs):
    N, r = spec.get("分度", 10), spec["读数"]; pr = {10: .1, 20: .05, 50: .02}.get(N)
    if not pr: raise ValueError("分度写 10、20 或 50")
    k = r / pr
    if abs(k - round(k)) > 1e-6: guard.issue(f"{N} 分度游标卡尺的读数只能是 {pr} mm 的整数倍，{r} 读不出来；游标卡尺不估读")
    main, i = int(math.floor(r + 1e-9)), round((r - math.floor(r + 1e-9)) / pr); step = (N - 1) / N; s = spec.get("比例", {10: 9, 20: 7.2, 50: 4.6}[N]); lo = max(0, main - (6 if N < 50 else 5)); hi = main + int(N * step) + (7 if N < 50 else 5); X = lambda v: (v - lo) * s; h = 30
    cv.poly([(X(lo) - 8, 0), (X(hi) + 5, 0), (X(hi) + 5, h), (X(lo) - 8, h)], lw=.9)
    for m in range(lo, hi + 1):
        t = 13 if m % 10 == 0 else 10 if m % 5 == 0 else 7; cv.line([X(m)] * 2, [0, t], lw=.6, deco=True, cap="butt")
        if m % 10 == 0: cv.text(X(m), 20, str(m // 10), fs, fixed=True)
    cv.text(X(hi) - 1, h + 7, "cm", fs - 1, fixed=True); a, b = X(r) - 9, X(r + N * step) + 9; cv.poly([(a, 0), (b, 0), (b, -26), (a, -26)], lw=.9)
    for j in range(N + 1):
        big = j % 5 == 0; cv.line([X(r + j * step)] * 2, [0, -(10 if big else 7)], lw=.6, deco=True, cap="butt")
        if N == 50 and big or N == 20 and big or N == 10 and big: cv.text(X(r + j * step), -17, str(j // 5 % 10) if N == 50 else str(j), fs - (1 if N == 50 else 0), fixed=True)
    nd = 1 if N == 10 else 2; return [f"标准读数：主尺 {main} mm + 游标第 {i} 条刻线对齐 × {pr} mm = {r:.{nd}f} mm（{r / 10:.{nd + 1}f} cm），不估读"]


def _micro(cv, spec, fs):
    r = spec["读数"]
    if abs(r * 1000 - round(r * 1000)) > 1e-6: guard.issue("螺旋测微器读数以 mm 为单位，估读到 0.001 mm，最多三位小数")
    half = int(math.floor(r / .5 + 1e-9)); d = (r - half * .5) / .01; s = 15; hh = 6.2; X = r * s; lo = max(0, int(r) - 6); X0 = lo * s - 14; H = 24
    if d < 1.2 or d > 48.8: guard.note("微分筒零刻度线靠近基线，半毫米刻线是否露出不易看清，换一个读数更稳妥")
    cv.line([X0, X], [H, H], lw=1); cv.line([X0, X], [-H, -H], lw=1); cv.line([X0, X0], [-H, H], lw=1, ls=(0, (3, 2))); cv.line([X0 + 4, X], [0, 0], lw=.9)
    for m in range(lo, int(math.floor(r + 1e-9)) + 1):
        cv.line([m * s] * 2, [0, 9 if m % 5 == 0 else 7], lw=.7, deco=True); m % 5 == 0 and cv.text(m * s, 15.5, str(m), fs, fixed=True)
        if m + .5 <= r + 1e-9: cv.line([(m + .5) * s] * 2, [0, -7], lw=.7, deco=True)
    T = H + 14; cv.poly([(X, -T + 6), (X + 9, -T), (X + 62, -T), (X + 62, T), (X + 9, T), (X, T - 6)], lw=1, zorder=5); cv.line([X + 9] * 2, [-T, T], lw=.5, deco=True, zorder=6)
    n = int((T - 8) / hh)
    for j in range(math.ceil(d - n), math.floor(d + n) + 1):
        y = (j - d) * hh; big = j % 5 == 0; cv.line([X, X + (15 if big else 9)], [y, y], lw=.7, deco=True, zorder=6); big and cv.text(X + 25, y, str(j % 50), fs, fixed=True, zorder=7)
    return [f"标准读数：固定刻度 {half * .5:.1f} mm + 可动刻度 {d:.1f}×0.01 mm = {r:.3f} mm（末位为估读，±0.002 mm 内均可）"]


def _ruler(cv, spec, fs):
    a, b = spec["读数"]; s = 28.35 * spec.get("比例", 1); lo = max(0, math.floor(min(a, b)) - (0 if a < 1 else 1)); hi = math.ceil(max(a, b)) + 1; X = lambda v: (v - lo) * s
    cv.poly([(X(lo) - 8, 0), (X(hi) + 8, 0), (X(hi) + 8, 30), (X(lo) - 8, 30)], lw=.9)
    for m in range(lo * 10, hi * 10 + 1): cv.line([X(m / 10)] * 2, [30, 30 - (12 if m % 10 == 0 else 9 if m % 5 == 0 else 6)], lw=.5, deco=True); m % 10 == 0 and cv.text(X(m / 10), 11, str(m // 10), fs, fixed=True)
    cv.text(X(hi) + 1, 5, "cm", fs - 2, fixed=True); o = spec.get("物", "矩形"); w = X(b) - X(a)
    if o == "球": cv.circ((X(a) + w / 2, 30 + w / 2), w / 2, fc="#eee")
    elif o == "弹簧": cv.spring((X(a), 40), (X(b), 40))
    else: cv.poly([(X(a), 31), (X(b), 31), (X(b), 45), (X(a), 45)], fc="#eee")
    return [f"标准读数：{a:.2f} cm 与 {b:.2f} cm，长度 {b - a:.2f} cm（估读到 0.01 cm）"]


def _scale(cv, R, a0, a1, n, sub, lens, lw=.7):
    """圆弧刻度：n 大格，每大格 sub 小格。"""
    cv.arc((0, 0), R, min(a0, a1), max(a0, a1), lw=.8)
    for i in range(n * sub + 1):
        u = F(a0 + (a1 - a0) * i / (n * sub)); L = lens[0] if i % sub == 0 else lens[1] if sub % 2 == 0 and i % (sub // 2) == 0 else lens[2]; cv.line(*zip(u * R, u * (R + L)), lw=lw, deco=True, cap="butt")


def _needle(cv, a, R, fs, unit):
    u = F(a); cv.line(*zip(u * 14, u * R), lw=1.1, deco=True, zorder=8); cv.circ((0, 0), 5, fc="#222", zorder=8); unit and cv.text(-17 if a <= 90 else 17, 30, "\\raw" + unit, fs + 3, fixed=True, over=True)


def _dial(cv, spec, fs):
    kind, r = spec["表"], spec["读数"]; Q = spec.get("量程"); a0, a1 = 135, 45; R = 78
    if kind in ("电流表", "电压表"):
        U, two = ("A", (.6, 3)) if kind == "电流表" else ("V", (3, 15))
        if Q not in two: raise ValueError(f"{kind}的量程写 {two[0]} 或 {two[1]}（学生用双量程表）；其他量程用 \"表\":\"表头\"")
        n, sub = 3, 10; rows = [[two[1] / 3 * i for i in range(4)], [two[0] / 3 * i for i in range(4)]]; div = Q / 30
    else: U, n, sub = spec.get("单位", ""), spec.get("大格", 5), spec.get("小格", 10); div = Q / (n * sub) * (2 if spec.get("零点居中") else 1); rows = [[Q * i / n for i in range(n + 1)]] if not spec.get("零点居中") else [[-Q + 2 * Q * i / n for i in range(n + 1)]]
    lo = -Q if spec.get("零点居中") else 0
    if not lo <= r <= Q: guard.issue(f"读数 {r} 超出量程 {Q}")
    if kind != "表头" and r < Q / 3: guard.note(f"指针偏转不足满偏的三分之一，误差较大；若题目问量程是否合适，可以保留")
    _scale(cv, R, a0, a1, n, sub, (10, 7.5, 5)); a = a0 + (a1 - a0) * (r - lo) / (Q - lo); _needle(cv, a, R + 3, fs, U)
    for j, row in enumerate(rows):
        for i, v in enumerate(row): p = F(a0 + (a1 - a0) * i / n) * (R + 17 if j == 0 else R - 9); cv.text(p[0], p[1], num(round(v, 6)), fs - .5, fixed=True, over=True, bg=None)
    c = F(135) * (R + 34); cv.poly([(c[0], -14), (-c[0], -14), (-c[0], R + 30), (c[0], R + 30)], lw=1.1, zorder=1)
    for s, t in ((-1, "−"), (1, "+")): cv.circ((s * 52, -4), 2.6, fc="white"); cv.text(s * 52, 7, t, fs, fixed=True)
    lead = f"{div:.0e}"[0]; e = math.floor(math.log10(div) + 1e-9); nd = max(0, -e + (1 if lead == "1" else 0)); est = 10 ** -nd; say = f"{r:.{nd}f}"
    if abs(r / est - round(r / est)) > 1e-6: guard.issue(f"最小分度 {num(div)} {U}，应读到 {num(est)} {U}，{r} 的位数读不出来")
    return [f"标准读数：{say} {U}（最小分度 {num(div)} {U}，" + ("估读到分度值的下一位" if lead == "1" else "读到分度值的本位") + "）"]


def _multi(cv, spec, fs):
    g, r = str(spec["档"]).replace(" ", ""), spec["读数"]; R0 = spec.get("中值", 15); a0, a1 = 138, 42; R = 100; ohm = lambda x: a1 + (a0 - a1) * (1 - R0 / (R0 + x)); cv.arc((0, 0), R, a1, a0, lw=.8); T = [(x, 1) for x in range(0, 21)] + [(x, 2) for x in range(22, 41, 2)] + [(x, 5) for x in range(45, 61, 5)] + [(x, 10) for x in range(70, 101, 10)] + [(150, 0), (200, 0), (500, 0)]; lab = {0, 5, 10, 15, 20, 30, 40, 50, 100, 200, 500}
    for x, _ in T: u = F(ohm(x)); cv.line(*zip(u * R, u * (R + (9 if x in lab else 5))), lw=.6, deco=True, cap="butt"); x in lab and x not in (500,) and cv.text(*(u * (R + 15.5)), str(x) if x != 100 else "100", fs - 2, fixed=True, over=True)
    u = F(a0); cv.line(*zip(u * R, u * (R + 9)), lw=.6, deco=True); cv.text(*(u * (R + 15)), "∞", fs, fixed=True, over=True); cv.text(*(F(a1 - 7) * (R + 13)), "Ω", fs, fixed=True)
    R2 = R - 9; cv.arc((0, 0), R2, a1, a0, lw=.8)
    for i in range(51): u = F(a0 + (a1 - a0) * i / 50); cv.line(*zip(u * R2, u * (R2 - (8 if i % 10 == 0 else 6 if i % 5 == 0 else 4))), lw=.6, deco=True, cap="butt")
    for j, row in enumerate(((0, 50, 100, 150, 200, 250), (0, 10, 20, 30, 40, 50), (0, 2, 4, 6, 8, 10))):
        for i, v in enumerate(row): p = F(a0 + (a1 - a0) * i / 5) * (R2 - 14 - 9 * j); cv.text(p[0], p[1], str(v), fs - 2.5, fixed=True, over=True)
    cv.text(*(F(a1 - 7.5) * (R2 - 4)), "\\rawV", fs - 1, fixed=True); cv.text(*(F(a0 + 7) * (R2 - 4)), "\\rawmA", fs - 1.5, fixed=True)
    if g[0] in "×x":
        m = {"1": 1, "10": 10, "100": 100, "1k": 1000, "1K": 1000}.get(g[1:]); x = r / m if m else None
        if m is None: raise ValueError("欧姆挡写 ×1、×10、×100、×1k")
        if not any(abs(x - t) < 1e-6 for t, _ in T) and not (x <= 20 and abs(x * 10 - round(x * 10)) < 1e-6): guard.issue(f"表盘读数 {x:g} 不在刻线上，且该处刻线稀疏无法准确估读")
        if not 5 <= x <= 45: guard.note(f"表盘读数 {x:g} 偏离中间区域，按规范应换挡；若题目正是考换挡，可以保留")
        a = ohm(x); s = f"标准读数：{x:g} × {m} Ω = {r:g} Ω（刻度左密右疏，中值 {R0 * m} Ω）"
    else:
        import re
        z = re.fullmatch(r"(?:直流电压|直流电流|交流电压)([\d.]+)(mA|V|μA|A)", g)
        if not z: raise ValueError("“档”写 ×10 或 直流电压10V、直流电流10mA 之类")
        Q = float(z[1]); a = a0 + (a1 - a0) * r / Q; div = Q / 50; lead = f"{div:.0e}"[0]; e = math.floor(math.log10(div) + 1e-9); nd = max(0, -e + (1 if lead == "1" else 0)); s = f"标准读数：{r:.{nd}f} {z[2]}（最小分度 {num(div)} {z[2]}）"
        if r > Q: guard.issue(f"读数 {r} 超出量程 {Q}")
        if abs(r * 10 ** nd - round(r * 10 ** nd)) > 1e-6: guard.issue(f"最小分度 {num(div)}，读数 {r} 的位数过多")
    _needle(cv, a, R + 2, fs, ""); x = 102; cv.poly([(-x, -10), (x, -10), (x, R + 26), (-x, R + 26)], lw=1.1, zorder=1); cv.text(-34 if a <= 90 else 34, 14, "\\rawA–V–Ω", fs, fixed=True, over=True); return [s]


def _watch(cv, spec, fs):
    t = spec["读数"]; m, s = int(t // 60), t % 60
    if abs(t * 10 - round(t * 10)) > 1e-6: guard.issue("机械停表最小分度 0.1 s，不估读，读数只能有一位小数")
    if t >= 900: guard.issue("停表分针盘一圈 15 min，读数超出范围")
    R = 70; cv.circ((0, 0), R + 5, lw=1.4); cv.poly([(-5, R + 5), (5, R + 5), (5, R + 15), (-5, R + 15)], lw=1)
    for i in range(300): u = F(90 - i * 1.2); L = 7 if i % 10 == 0 else 5 if i % 5 == 0 else 3; cv.line(*zip(u * R, u * (R - L)), lw=.35 if i % 10 else .7, deco=True, cap="butt")
    for k in range(0, 30, 2 if spec.get("密标") else 5): u = F(90 - k * 12); cv.text(*(u * (R - 13)), str(k if k else 60), fs - 2, fixed=True); cv.text(*(u * (R - 22)), str(k + 30), fs - 3, fixed=True, color="#a00000")
    c = np.array([0, 22.]); q = 17; cv.circ(c, q, lw=.8, fc="white", zorder=5)
    for i in range(30): u = F(90 - i * 12); cv.line(*zip(c + u * q, c + u * (q - (3.5 if i % 2 == 0 else 2))), lw=.5, deco=True, zorder=6)
    for k in range(0, 15, 3): cv.text(*(c + F(90 - k * 24) * (q - 6.5)), str(k if k else 15), fs - 5, fixed=True, zorder=7)
    u = F(90 - t / 60 * 24); cv.line(*zip(c, c + u * (q - 4)), lw=1, deco=True, zorder=8); cv.dot(c, 1.2, zorder=9); u = F(90 - (s % 30) * 12); cv.line(*zip(-u * 12, u * (R - 3)), lw=1, deco=True, zorder=8); cv.circ((0, 0), 2.6, fc="#222", zorder=9)
    return [f"标准读数：{m} min {s:.1f} s = {t:.1f} s（分针{'过' if s >= 30 else '未过'}半格，秒针读 {'31~60' if s >= 30 else '0~30'} 一圈的数字；不估读）"]


def _force(cv, spec, fs):
    r, Q, d = spec["读数"], spec.get("量程", 5), spec.get("分度", .1); h = 130; w = 26; Y = lambda v: -14 - v / Q * (h - 28); cv.poly([(-w / 2, 0), (w / 2, 0), (w / 2, -h), (-w / 2, -h)], lw=1.1)
    if abs(r * 100 - round(r * 100)) > 1e-6 or r > Q: guard.issue(f"测力计分度 {d} N、量程 {Q} N，读数应估读到 0.01 N 且不超量程")
    for i in range(round(Q / d) + 1): v = i * d; mj = i % 10 == 0; L = 8 if mj else 6 if i % 5 == 0 else 4; [cv.line([x, x - np.sign(x) * L], [Y(v)] * 2, lw=.45, deco=True) for x in (-w / 2, w / 2)]; mj and [cv.text(x, Y(v), str(round(v)), fs - 2.5, fixed=True) for x in (-w / 2 - 7, w / 2 + 7)]
    cv.line([-6, 6], [Y(r)] * 2, lw=1.4, deco=True, zorder=6); cv.line([0, 0], [Y(r), -h - 12], lw=.9, zorder=3); cv.arc((0, -h - 16), 4, -180, 90, lw=1); cv.arc((0, 5), 5, 0, 360, lw=1); cv.text(0, -7, "\\rawN", fs - 1, fixed=True); return [f"标准读数：{r:.2f} N（分度 {d} N，估读到 0.01 N）"]
