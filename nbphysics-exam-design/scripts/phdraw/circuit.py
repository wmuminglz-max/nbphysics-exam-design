"""电路图：三种写法（模板、串并联描述、网格），统一转成网格后画出；自动查断点、短路，并可解出各元件的电压、电流。"""
import math, re
import numpy as np
from . import guard
from .common import Canvas, num, text_size

U = 40            # 一格的长度（磅）
KIND = {"电阻": "R", "定值电阻": "R", "待测电阻": "R", "电阻箱": "box", "滑动变阻器": "rheo", "变阻器": "rheo", "电源": "E", "电池": "E", "电池组": "E2", "交流电源": "ac", "恒流源": "I", "开关": "S", "双掷开关": "S2",
        "电流表": "A", "毫安表": "mA", "微安表": "μA", "电压表": "V", "灵敏电流计": "G", "电流传感器": "cs", "电压传感器": "vs", "灯": "lamp", "灯泡": "lamp", "电容": "C", "电容器": "C", "电感": "L", "线圈": "L", "二极管": "D", "发光二极管": "LED",
        "热敏电阻": "RT", "光敏电阻": "RG", "压敏电阻": "RF", "应变片": "RF", "电动机": "M", "变压器": "T", "接线柱": "port", "框": "blk", "导线": "wire"}
METER = {"A": "A", "mA": "mA", "μA": "μA", "V": "V", "G": "G", "cs": "A", "vs": "V", "M": "M"}
W = {"R": 24, "box": 24, "rheo": 28, "E": 5, "E2": 13, "ac": 16, "I": 16, "S": 18, "lamp": 16, "C": 5, "L": 30, "D": 11, "LED": 11, "RT": 24, "RG": 24, "RF": 24, "blk": 34}


def _el(e):
    """"电阻 R1" / {"件":"电阻","标":"R1","值":10} → 统一的字典。"""
    if isinstance(e, str):
        k, _, l = e.strip().partition(" ")
        if "|" in k: k = k.split("|")[0]
        e = guard.wrap({"件": k, **({"标": l} if l else {})})
    if e["件"] not in KIND: raise ValueError(f"元件“{e['件']}”不认识，可写：{'、'.join(KIND)}")
    return e


# ================================================================ 三种写法 → 网格
def _loop(spec):
    """{"上":[…],"下":[…],"左":[…],"右":[…]}：矩形回路，每边依次串联；并联写 {"并":[[支路1],[支路2]]}，第一条在回路边上，其余向外排。"""
    def size(e):
        if isinstance(e, dict) and "并" in e: return max(sum(size(x)[0] for x in b) for b in e["并"]) + .5, sum(max([size(x)[1] for x in b] or [0]) + .95 for b in e["并"][1:]) + max([size(x)[1] for x in e["并"][0]] or [0])
        return 1.25, 0
    P, L = [], []; g = {s: spec.get(s) or [] for s in ("上", "下", "左", "右")}
    need = lambda a: sum(size(e)[0] for e in a); w = max(need(g["上"]), need(g["下"]), 2.2); h = max(need(g["左"]), need(g["右"]), 1.3 + (max([size(e)[1] for e in g["下"]] or [0]) * 0))
    def place(E, p, d, n, full):
        """沿 d 方向从 p 排 E，总长 full，富余均分。n 为向外法向。"""
        p = np.array(p, float); need_ = need(E); gap = (full - need_) / (len(E) or 1)
        if not E: L.append((p, p + d * full)); return
        for e in E:
            s = size(e)[0] + gap
            if isinstance(e, dict) and "并" in e:
                a, b = p + d * .15, p + d * (s - .15); L.append((p, a)); L.append((b, p + d * s)); off = 0
                for j, br in enumerate(e["并"]):
                    if j: off += .95
                    q = a + n * off; place(list(br), q, d, n, s - .3); j and (L.append((a, q)), L.append((b, b + n * off))); off += max([size(x)[1] for x in br] or [0])
            else: P.append((e, p.copy(), p + d * s))
            p = p + d * s
    x, y = np.array([1., 0]), np.array([0, 1.]); place(list(g["上"]), (0, h), x, y, w); place(list(g["下"]), (0, 0), x, -y, w); place(list(g["左"]), (0, 0), y, -x, h); place(list(g["右"]), (w, 0), y, x, h)
    return [guard.wrap({**_flat(e), "从": list(a), "到": list(b)}) for e, a, b in P], [[*a, *b] for a, b in L if np.hypot(*(np.subtract(b, a))) > 1e-6]


def _flat(e): e = _el(e); return {k: e[k] for k in dict.keys(e)}


def _tpl(spec):
    """教材与高考常用电路的现成网格。标签用 "标签":{"Rx":"R_{x}"} 改写；"值":{"E":3,"r":1,"Rx":10} 给数值后可解电路。"""
    n = spec["模板"]; t = lambda k, d=None: (spec.get("标签") or {}).get(k, k if d is None else d); v = spec.get("值") or {}; P, L = [], []
    def add(kind, a, b, key=None, lab=None, **k):
        d = {"件": kind, "从": list(a), "到": list(b), **k}
        if key: d["标"] = t(key, lab)
        if key and v.get(key) is not None: d["值"] = v[key]
        if kind in ("电源", "电池组") and v.get("r") is not None: d["内阻"] = v["r"]
        P.append(d)
    if n in ("伏安法", "描绘小灯泡伏安特性"):
        out = spec.get("接法", "外接") == "外接"; div = spec.get("控制", "分压" if n != "伏安法" else "限流") == "分压"; X = spec.get("待测", "灯" if n != "伏安法" else "电阻"); xl = "L" if X == "灯" else "R_{x}"; y = 2.7 if div else 1.9
        add(X, (1.9, y), (3.4, y), "Rx", xl); add("电流表", (.2, y), (1.6, y), "A", "")
        a = 1.75 if out else .1; L += [[.0, y, .2, y], [1.6, y, 1.9, y], [3.4, y, 3.7, y], [a, y, a, y + 1], [3.55, y, 3.55, y + 1]]; add("电压表", (a, y + 1), (3.55, y + 1), "V", "")
        if div: add("滑动变阻器", (.4, 1), (3.0, 1), "R", 滑片=[1.8, 1.75]); L += [[0, y, 0, 1], [0, 1, .4, 1], [0, 1, 0, 0], [3.0, 1, 3.7, 1], [3.7, 1, 3.7, 0], [1.8, 1.75, 3.7, 1.75], [3.7, 1.75, 3.7, y]]; add("电源", (.2, 0), (1.7, 0), "E"); add("开关", (2.0, 0), (3.5, 0), "S"); L += [[0, 0, .2, 0], [1.7, 0, 2, 0], [3.5, 0, 3.7, 0]]
        else: add("电源", (0, 0), (1.1, 0), "E"); add("开关", (1.1, 0), (2.2, 0), "S"); add("滑动变阻器", (2.3, 0), (3.7, 0), "R", 滑片="右"); L += [[2.2, 0, 2.3, 0], [0, 0, 0, y], [3.7, 0, 3.7, y]]
    elif n == "测电动势和内阻":
        m = str(spec.get("方法", 1)); add("电源", (.3, 0), (1.6, 0), "E", "E,\u2009r"); add("开关", (1.8, 0), (3.1, 0), "S"); L += [[0, 0, .3, 0], [1.6, 0, 1.8, 0], [3.1, 0, 3.4, 0]]
        if m == "1":
            near = spec.get("电流表", "电压表外") == "电压表外"      # 电压表直接并在电源与开关两端，电流表在外
            add("电压表", (0, 1.1), (3.4, 1.1), "V", "") if near else add("电压表", (0, 1.1), (3.4, 1.1), "V", ""); L += [[0, 0, 0, 1.1], [3.4, 0, 3.4, 1.1]]
            if near: L += [[0, 1.1, 0, 2.2], [3.4, 1.1, 3.4, 2.2], [0, 2.2, .2, 2.2], [3.3, 2.2, 3.4, 2.2]]; add("电流表", (.2, 2.2), (1.5, 2.2), "A", ""); add("滑动变阻器", (1.8, 2.2), (3.3, 2.2), "R", 滑片="右"); L += [[1.5, 2.2, 1.8, 2.2]]
            else:
                P.clear(); L.clear(); add("电源", (.2, 0), (1.3, 0), "E", "E,\u2009r"); add("电流表", (1.3, 0), (2.4, 0), "A", ""); add("开关", (2.4, 0), (3.6, 0), "S"); add("电压表", (0, 1.1), (3.8, 1.1), "V", ""); add("滑动变阻器", (.8, 2.2), (3, 2.2), "R", 滑片="右"); L += [[0, 0, .2, 0], [3.6, 0, 3.8, 0], [0, 0, 0, 2.2], [3.8, 0, 3.8, 2.2], [0, 2.2, .8, 2.2], [3, 2.2, 3.8, 2.2]]
        elif m == "2": add("电流表", (.2, 1.5), (1.6, 1.5), "A", ""); add("电阻箱", (1.8, 1.5), (3.2, 1.5), "R"); L += [[0, 0, 0, 1.5], [3.4, 0, 3.4, 1.5], [0, 1.5, .2, 1.5], [1.6, 1.5, 1.8, 1.5], [3.2, 1.5, 3.4, 1.5]]
        else: add("电阻箱", (.6, 1.1), (2.8, 1.1), "R"); add("电压表", (.6, 2.1), (2.8, 2.1), "V", ""); L += [[0, 0, 0, 2.1], [3.4, 0, 3.4, 2.1], [0, 1.1, .6, 1.1], [2.8, 1.1, 3.4, 1.1], [0, 2.1, .6, 2.1], [2.8, 2.1, 3.4, 2.1]]
    elif n == "电容器充放电":
        add("电源", (0, 1.6), (0, .2), "E"); add("双掷开关", (1.6, 2), (.8, 2), "S", 掷点=[[.8, 2.0], [2.4, 2.0]], 刀=[1.6, 1.4], 掷向=spec.get("掷向", "空"), 掷名=spec.get("掷名", ["1", "2"]))
        add("电容", (1.6, 1.2), (1.6, .1), "C"); add("电阻", (3.4, 1.7), (3.4, .4), "R"); add("电流传感器", (2.5, 2.0), (3.4, 2.0), "A", ""); L += [[0, 1.6, 0, 2.0], [0, 2.0, .8, 2.0], [2.4, 2.0, 2.5, 2.0], [3.4, 2.0, 3.4, 1.7], [1.6, 1.4, 1.6, 1.2], [0, .2, 0, 0], [0, 0, 3.4, 0], [1.6, .1, 1.6, 0], [3.4, .4, 3.4, 0]]
    elif n == "半偏法":
        add("灵敏电流计", (.4, 2), (2, 2), "G", ""); add("电阻箱", (.4, 3), (1.7, 3), "R2", "R_2"); add("开关", (1.7, 3), (2.7, 3), "S2", "S_2"); L += [[0, 2, .4, 2], [2, 2, 3, 2], [0, 2, 0, 3], [0, 3, .4, 3], [2.7, 3, 3, 3], [3, 3, 3, 2], [0, 2, 0, 0], [3, 2, 4.3, 2], [4.3, 2, 4.3, 0]]
        add("电源", (0, 0), (1.2, 0), "E"); add("开关", (1.4, 0), (2.6, 0), "S1", "S_1"); add("滑动变阻器", (2.8, 0), (4.3, 0), "R1", "R_1", 滑片="右"); L += [[1.2, 0, 1.4, 0], [2.6, 0, 2.8, 0]]
    elif n == "电桥":
        add("电阻", (0, 2), (1.6, 2), "R1", "R_1"); add("电阻", (1.6, 2), (3.2, 2), "R2", "R_2"); add("电阻", (0, .8), (1.6, .8), "R3", "R_3"); add("电阻", (1.6, .8), (3.2, .8), "R4", "R_4"); add("灵敏电流计", (1.6, .8), (1.6, 2), "G", ""); add("电源", (.2, -.3), (1.6, -.3), "E"); add("开关", (1.7, -.3), (3, -.3), "S")
        L += [[0, 2, 0, -.3], [3.2, 2, 3.2, -.3], [0, -.3, .2, -.3], [1.6, -.3, 1.7, -.3], [3, -.3, 3.2, -.3]]
    elif n == "欧姆表":
        add("灵敏电流计", (1.4, 1.6), (0, 1.6), "G", ""); add("滑动变阻器", (2.9, 1.6), (1.5, 1.6), "R0", "R_0", 滑片="左"); add("电源", (2.9, .3), (2.9, 1.5), "E", "E,\u2009r"); L += [[1.4, 1.6, 1.5, 1.6], [2.9, 1.5, 2.9, 1.6], [0, 1.6, 0, 0], [2.9, .3, 2.9, 0]]; P += [{"件": "接线柱", "从": [0, 0], "到": [0, 0], "标": t("红", "红表笔")}, {"件": "接线柱", "从": [2.9, 0], "到": [2.9, 0], "标": t("黑", "黑表笔")}]
    elif n == "变压器":
        add("交流电源", (0, .3), (0, 1.5), "U1", "U_1"); add("变压器", (1.5, .1), (2.7, 1.7), "T", "", 匝=[t("n1", "n_1"), t("n2", "n_2")]); add("电阻", (4, 1.6), (4, .2), "R"); L += [[0, 1.5, 0, 1.8], [0, 1.8, 1.5, 1.8], [1.5, 1.8, 1.5, 1.7], [0, .3, 0, 0], [0, 0, 1.5, 0], [1.5, 0, 1.5, .1], [2.7, 1.7, 2.7, 1.8], [2.7, 1.8, 4, 1.8], [4, 1.8, 4, 1.6], [2.7, .1, 2.7, 0], [2.7, 0, 4, 0], [4, 0, 4, .2]]
    else: raise ValueError(f"没有模板“{n}”。可用：伏安法、描绘小灯泡伏安特性、测电动势和内阻、电容器充放电、半偏法、电桥、欧姆表、变压器")
    return [guard.wrap(p) for p in P], L


# ================================================================ 画元件
def _sym(cv, e, k, a, b, fs):
    """在 a→b 之间画元件，a、b 为磅坐标。返回标签的锚点（中心、半高）。"""
    d = b - a; L = math.hypot(*d); t = d / (L or 1); n = np.array([-t[1], t[0]]); m = (a + b) / 2; w = W.get(k, 17); lead = lambda x: (cv.line([a[0], (m - t * x)[0]], [a[1], (m - t * x)[1]], lw=1), cv.line([(m + t * x)[0], b[0]], [(m + t * x)[1], b[1]], lw=1))
    rect = lambda hw, hh, fc="white": cv.poly([m - t * hw - n * hh, m + t * hw - n * hh, m + t * hw + n * hh, m - t * hw + n * hh], fc=fc, zorder=4)
    if k in METER: r = 8.5; lead(r); cv.circ(m, r, fc="white", zorder=4); s = METER[k]; cv.text(m[0], m[1], "\\raw" + s, fs if len(s) == 1 else fs - 2.5, fixed=True, over=True); return r
    if k in ("R", "box", "RT", "RF", "RG", "rheo"):
        lead(w / 2); rect(w / 2, 4)
        if k == "box": p, q = m - t * 10 - n * 9, m + t * 10 + n * 9; cv.arrow(tuple(p), tuple(q), lw=.8, ms=7, zorder=5); return 10
        if k in ("RT", "RF"): p, q = m - t * 13 - n * 9, m + t * 9 + n * 9; e0 = p - t * 6; cv.line([e0[0], p[0], q[0]], [e0[1], p[1], q[1]], lw=.8, zorder=5); c = e0 - n * 0 - t * 4; cv.text(c[0], c[1] - 1, "t" if k == "RT" else "F", fs - 2.5); return 10
        if k == "RG":
            cv.circ(m, 15, fc="none", zorder=3)
            for s in (-3, 4): p = m + n * 24 + t * (s - 9); cv.arrow(tuple(p), tuple(p - n * 9 + t * 6), lw=.7, ms=5)
            return 16
        return 4
    if k in ("E", "E2"):
        # a 端为负极（短粗线），b 端为正极（长细线）；"反接": true 则对调
        s = -1 if e.get("反接") else 1; lead(w / 2); pairs = [0] if k == "E" else [-4, 4]
        for c in pairs: p = m + t * (c - 2.5 * s) if k == "E" else m + t * (c - 2.5 * s); q = m + t * (c + 2.5 * s); cv.line(*zip(p - n * 4.5, p + n * 4.5), lw=2.2, cap="butt"); cv.line(*zip(q - n * 9, q + n * 9), lw=1, cap="butt")
        if k == "E2": cv.line(*zip(m - t * 1.5, m + t * 1.5), lw=1)
        return 9
    if k == "ac": lead(8); cv.circ(m, 8, fc="white", zorder=4); x = np.linspace(-4.5, 4.5, 30); cv.line(m[0] + x, m[1] + 2.6 * np.sin(x / 4.5 * math.pi), lw=.9, zorder=5); return 8
    if k == "I": lead(8); cv.circ(m, 8, fc="white", zorder=4); cv.arrow(tuple(m - t * 6), tuple(m + t * 6.5), lw=.9, ms=7, zorder=5); return 8
    if k == "S":
        lead(9); p, q = m - t * 9, m + t * 9; on = e.get("合"); cv.dot(p, 1.5, fc="white"); cv.dot(q, 1.5, fc="white"); g = (0, 1) if abs(t[0]) > .5 else (-1, 0); up = n if np.dot(n, g) > 0 else -n; f = q if on else p + t * 16 + up * 8; cv.line([p[0], f[0]], [p[1], f[1]], lw=1.1, zorder=5); return 8
    if k == "lamp": lead(8); cv.circ(m, 8, fc="white", zorder=4); s = 8 * .7071; [cv.line([m[0] - s, m[0] + s], [m[1] - q * s, m[1] + q * s], lw=.9, zorder=5) for q in (1, -1)]; return 8
    if k == "C":
        lead(2.5); [cv.line(*zip(m + t * s - n * 8, m + t * s + n * 8), lw=1.6, cap="butt") for s in (-2.5, 2.5)]
        if e.get("极性"): c = m + t * 8 + n * 7; cv.text(c[0], c[1], "+", fs - 2)
        return 8
    if k == "L":
        lead(15); x = np.linspace(0, math.pi, 16)
        for j in range(4): c = m + t * (-11.25 + 7.5 * j); P = np.array([c - t * 3.75 * math.cos(y) + n * 3.9 * math.sin(y) * 1.25 for y in x]); cv.line(P[:, 0], P[:, 1], lw=1.1)
        if e.get("铁芯"): cv.line(*zip(m - t * 14 + n * 8, m + t * 14 + n * 8), lw=1); return 10
        return 6
    if k in ("D", "LED"):
        lead(5); s = -1 if e.get("反接") else 1; cv.poly([m - t * 5 * s - n * 5.5, m - t * 5 * s + n * 5.5, m + t * 5 * s], fc="white", zorder=4); cv.line(*zip(m + t * 5 * s - n * 5.5, m + t * 5 * s + n * 5.5), lw=1.3, zorder=5)
        if k == "LED":
            for x in (-2, 4): p = m + n * 7 + t * x; cv.arrow(tuple(p), tuple(p + n * 8 + t * 5), lw=.7, ms=5)
            return 15
        return 6
    if k == "blk": tw = text_size(e.get("标", ""), fs)[0]; hw = max(16, tw / 2 + 5); lead(hw); rect(hw, 9); cv.text(m[0], m[1], e.get("标", ""), fs, fixed=True, over=True); return None
    if k == "wire": cv.line([a[0], b[0]], [a[1], b[1]], lw=1); return None
    raise ValueError(f"元件类型 {k} 还不能画")


def draw_circuit(spec, out):
    """三种写法任选其一：
    ① {"type":"circuit","模板":"伏安法","接法":"外接|内接","控制":"分压|限流"}；其余模板：描绘小灯泡伏安特性、测电动势和内阻(方法 1/2/3)、电容器充放电、半偏法、电桥、欧姆表、变压器
    ② {"type":"circuit","上":["电阻 R1",{"并":[["灯 L"],["电压表"]]}],"下":["电源 E","开关 S"],"左":[],"右":["电流表"]}      矩形回路，每边依次串联
    ③ {"type":"circuit","元件":[{"件":"电阻","标":"R1","从":[0,2],"到":[2,2]}],"导线":[[0,0,0,2],[0,0,2,0]]}      网格坐标，1 格 = 40 磅
    电源的“到”端为正极。元件写 "值"（欧、伏）后，程序解出各元件的电压和电流。滑动变阻器：“滑片”写 "左"/"右"（限流）或 [x,y]（分压，滑片引线到该点），"滑片位置" 0~1。
    ③ 的三端元件：双掷开关写 "刀":[x,y],"掷点":[[x,y],[x,y]],"掷向":"1|2|空"；变压器写 从（原线圈下端）到（副线圈上端）。"""
    if spec.get("模板"): P, L = _tpl(spec)
    elif spec.get("元件"): P, L = [_el(e) for e in spec["元件"]], [list(map(float, w)) for w in spec.get("导线", [])]
    else: P, L = _loop(spec)
    cv = Canvas(); fs = spec.get("fontsize", 10); k = spec.get("格", U); info = []; pt = lambda p: np.array(p, float) * k; term = []; N = []
    for e in P:      # 登记接线端
        kd = KIND[e["件"]]; a, b = list(map(float, e["从"])), list(map(float, e["到"]))
        if kd == "T": T = [(a[0], b[1]), (a[0], a[1]), (b[0], b[1]), (b[0], a[1])]
        elif kd == "S2": T = [tuple(e["刀"])] + [tuple(x) for x in e["掷点"]]
        elif kd == "port": T = [tuple(a)]
        elif kd == "rheo" and isinstance(e.get("滑片"), list): T = [tuple(a), tuple(b), tuple(e["滑片"])]
        else: T = [tuple(a), tuple(b)]
        N.append((e, kd, T)); term += [(q, kd == "port") for q in T]
        if kd not in ("port", "S2", "T") and a[0] != b[0] and a[1] != b[1]: guard.issue(f"元件“{e.get('标') or e['件']}”的两端不在同一横线或竖线上")
        if kd not in ("port", "S2", "T", "wire") and math.hypot(b[0] - a[0], b[1] - a[1]) * k < W.get(kd, 17) + 4: guard.issue(f"元件“{e.get('标') or e['件']}”两端太近，画不下，至少隔 {(W.get(kd, 17) + 8) / k:.1f} 格")
    for x0, y0, x1, y1 in L:
        if x0 != x1 and y0 != y1: guard.issue(f"导线 {[x0, y0, x1, y1]} 是斜的，改成横线或竖线")
        cv.line([x0 * k, x1 * k], [y0 * k, y1 * k], lw=1)
    # 连接关系：端点落在导线上即相连；仅交叉不相连
    pts = {(round(q[0], 4), round(q[1], 4)) for q, _ in term} | {(round(w[i], 4), round(w[i + 1], 4)) for w in L for i in (0, 2)}; idx = {p: i for i, p in enumerate(pts)}; par = list(range(len(pts)))
    def root(i):
        while par[i] != i: i = par[i]
        return i
    on = lambda p, w: min(w[0], w[2]) - 1e-3 <= p[0] <= max(w[0], w[2]) + 1e-3 and min(w[1], w[3]) - 1e-3 <= p[1] <= max(w[1], w[3]) + 1e-3 and abs((w[2] - w[0]) * (p[1] - w[1]) - (w[3] - w[1]) * (p[0] - w[0])) < 1e-3
    deg_ = {p: 0 for p in pts}; arms = {p: set() for p in pts}
    for w in L:
        hit = [p for p in pts if on(p, w)]
        for p in hit:
            par[root(idx[p])] = root(idx[hit[0]])
            for q in ((w[0], w[1]), (w[2], w[3])):
                if math.hypot(p[0] - q[0], p[1] - q[1]) > 1e-3: arms[p].add((round(math.atan2(q[1] - p[1], q[0] - p[0]), 2))); deg_[p] += 1
    ports = {(round(q[0], 4), round(q[1], 4)) for q, f in term if f}; key = lambda q: (round(q[0], 4), round(q[1], 4))
    for e, kd, T in N:
        for q in T:
            if kd != "port": deg_[key(q)] += 1; c = np.mean([T[0], T[1]], axis=0) if len(T) > 1 else q; arms[key(q)].add((id(e), key(q)))
    for p, c in deg_.items():
        if c < 2 and p not in ports: guard.issue(f"接点 {list(p)} 只连了一根线，电路在这里断开；需要引出端子时在该处放一个“接线柱”")
        if len(arms[p]) >= 3: cv.dot((p[0] * k, p[1] * k), 1.8)
    # 画元件与标签
    for e, kd, T in N:
        a, b = pt(e["从"]), pt(e["到"]); lab = e.get("标") or ""
        if kd in ("S", "S2"): lab = re.sub(r"^S_?\{?(\d)\}?$", r"\\raw S_{\1}", lab).replace("raw ", "raw")      # 开关符号正体
        if kd == "port":
            cv.circ(a, 2.2, fc="white", zorder=8); w, h = text_size(lab, fs); sd = {"上": (0, 1), "下": (0, -1), "左": (-1, 0), "右": (1, 0)}[e.get("字位", "下")]
            if lab: cv.text(a[0] + sd[0] * (5 + w / 2), a[1] + sd[1] * (5 + h / 2), lab, fs)
            continue
        if kd == "T":
            x0, x1, y0, y1 = a[0], b[0], a[1], b[1]; H = y1 - y0; cx = (x0 + x1) / 2
            for x, s in ((x0, 1), (x1, -1)):
                j = np.linspace(0, math.pi, 12); r = H / 10; cv.line([x, x], [y1, y1 - H * .1], lw=1); cv.line([x, x], [y0, y0 + H * .1], lw=1)
                for i in range(4): c = y1 - H * .1 - r * (2 * i + 1); cv.line(x + s * r * 1.1 * np.sin(j), c + r * np.cos(j), lw=1.1)
            [cv.line([cx + s, cx + s], [y0 + 4, y1 - 4], lw=1.2) for s in (-2.5, 2.5)]
            for x, s, m in zip((x0, x1), (-1, 1), e.get("匝") or ("", "")): m and cv.text(x + s * 9, (y0 + y1) / 2, m, fs)
            continue
        if kd == "S2":
            c = pt(e["刀"]); Q = [pt(x) for x in e["掷点"]]; to = {"1": Q[0], "2": Q[1]}.get(str(e.get("掷向", "空"))); up = (Q[0] + Q[1]) / 2 - c; f = to if to is not None else c + up / math.hypot(*up) * math.hypot(*(Q[0] - c)) * .95
            for q, nm in zip(Q, e.get("掷名") or ["1", "2"]): cv.dot(q, 1.6, fc="white"); cv.text(q[0], q[1] + 8, nm, fs - 1)
            cv.dot(c, 1.6, fc="white"); cv.line([c[0], f[0]], [c[1], f[1]], lw=1.2, zorder=5); lab and cv.text(c[0] - 9, c[1] + 2, lab, fs); continue
        hh = _sym(cv, e, kd, a, b, fs); t = (b - a) / math.hypot(*(b - a)); n = np.array([-t[1], t[0]]); m = (a + b) / 2; up = n if n[1] > .1 or abs(n[1]) <= .1 and n[0] > 0 else -n; flip = e.get("字位") in ("下", "左")
        if kd == "rheo":
            s = e.get("滑片", "右"); f = e.get("滑片位置", .5); q = m + t * (f - .5) * 26
            if isinstance(s, list): g = pt(s); q = np.array([g[0], a[1]]) if abs(t[0]) > .5 else np.array([a[0], g[1]]); cv.arrow(tuple(g), tuple(q + (g - q) / math.hypot(*(g - q)) * 4), lw=.9, ms=7); e.get("滑片标") and cv.text(q[0] + 8, q[1] + 12, e["滑片标"], fs)
            else: z = up * 13; r = (b if s in ("右", "上") else a) * 1.; r = (b - t * 3) if np.dot(b - a, (1, 1)) > 0 and s in ("右", "上") or np.dot(b - a, (1, 1)) < 0 and s in ("左", "下") else a + t * 3; cv.line([r[0], (r + z)[0], (q + z)[0]], [r[1], (r + z)[1], (q + z)[1]], lw=1); cv.arrow(tuple(q + z), tuple(q + up * 4), lw=.9, ms=7); cv.dot(r, 1.6); e.get("滑片标") and cv.text(*(q + up * 20), e["滑片标"], fs)
            flip = not flip if "字位" not in dict.keys(e) else flip
        if lab and hh is not None:
            v = -up if flip else up
            if kd == "RG" and np.dot(v, n) > 0 or kd == "LED" and np.dot(v, n) > 0: v = -v; hh = 15 if kd == "RG" else 6
            w, h = text_size(lab, fs); c = m + v * (hh + 3 + abs(v[0]) * w / 2 + abs(v[1]) * h / 2); cv.text(c[0], c[1], lab, fs)
        if e.get("正极"): s = 1 if e["正极"] == "到" else -1; [cv.text(*(m + t * 13 * q * s + up * 6), c, fs - 1) for q, c in ((1, "+"), (-1, "−"))]
    info += _solve(N, lambda q: root(idx[key(q)]))
    return cv.save(out, spec.get("dpi", 400)), info


# ================================================================ 解电路（节点法）
def _solve(N, node):
    """有数值就按数值算；没有数值也用假设值跑一遍，专查短路与电表误接。"""
    real = any(e.get("值") is not None for e, _, _ in N); B = []; nm = lambda e, kd: guard._name(e.get("标") or e["件"])
    for e, kd, T in N:
        v = e.get("值"); q = [node(x) for x in T]
        if kd in ("port",): continue
        if kd in ("E", "E2", "ac"):
            if q[0] == q[1]: guard.issue(f"电源“{nm(e, kd)}”两端被导线直接连在一起，短路"); return []
            s = -1 if e.get("反接") else 1; B.append((e, kd, q, "V", (v if v is not None else 3) * s, e.get("内阻") or 0)); continue
        if kd not in ("S2", "T", "wire", "rheo") and len(q) == 2 and q[0] == q[1]: guard.issue(f"元件“{nm(e, kd)}”两端被导线短接，不起作用"); continue
        if kd == "S2":
            z = str(e.get("掷向", "空"))
            if z in "12": B.append((e, kd, [q[0], q[int(z)]], "R", 1e-6, 0))
            continue
        if kd == "S": B.append((e, kd, q, "R", 1e-6, 0)); continue            # 分析时按闭合处理
        if kd == "T": B.append((e, kd, q, "T", v or [1, 1], 0)); continue
        if kd == "I": B.append((e, kd, q, "I", v or 1, 0)); continue
        if kd == "C" or kd == "wire": continue
        if kd == "rheo":
            R = v if v is not None else 10; f = e.get("滑片位置", .5)
            if len(q) == 3: B += [(e, "rheo", [q[0], q[2]], "R", max(R * f, 1e-6), 0), (e, "rheo", [q[2], q[1]], "R", max(R * (1 - f), 1e-6), 0)]
            else: a, b = e["从"], e["到"]; tie = (e.get("滑片", "右") in ("右", "上")) == (b[0] - a[0] + b[1] - a[1] > 0); B.append((e, "rheo", q, "R", max(R * (f if tie else 1 - f), 1e-6), 0))
            continue
        d = {"A": 1e-3, "mA": 1e-3, "μA": 1e-3, "cs": 1e-3, "V": 1e7, "vs": 1e7, "G": 1e-1 if not real else 1e-3, "L": 1e-6, "D": 1e-6, "LED": 1e-6}.get(kd, 10); r = e.get("内阻") if kd in ("A", "mA", "μA", "V", "G") else v; B.append((e, kd, q, "R", r if r else d, 0))
    if not any(b[3] in "VI" for b in B): return []
    off = set()
    for _ in range(6):
        nd = sorted({x for b in B for x in b[2]}); ix = {x: i for i, x in enumerate(nd)}; ex = [b for b in B if b[3] in "VT"]; n = len(nd); A = np.zeros((n + len(ex), n + len(ex))); z = np.zeros(n + len(ex))
        for i, b in enumerate(B):
            q = [ix[x] for x in b[2]]
            if b[3] == "R": g = 1e-12 if i in off else 1 / b[4]; A[q[0], q[0]] += g; A[q[1], q[1]] += g; A[q[0], q[1]] -= g; A[q[1], q[0]] -= g
            elif b[3] == "I": z[q[0]] -= b[4]; z[q[1]] += b[4]
        for j, b in enumerate(ex):
            q = [ix[x] for x in b[2]]; r = n + j
            if b[3] == "V": A[q[1], r] -= 1; A[q[0], r] += 1; A[r, q[1]] = 1; A[r, q[0]] = -1; A[r, r] = b[5]; z[r] = b[4]      # 未知量为流出正极的电流
            else: n1, n2 = b[4]; A[q[0], r] += 1; A[q[1], r] -= 1; A[q[2], r] -= n1 / n2; A[q[3], r] += n1 / n2; A[r, q[0]] = 1; A[r, q[1]] = -1; A[r, q[2]] -= n1 / n2; A[r, q[3]] += n1 / n2
        A[:n, :n] += np.eye(n) * 1e-13
        try: x = np.linalg.solve(A, z)
        except np.linalg.LinAlgError: return ["电路方程无解，检查是否有断开或短接"]
        V = lambda q: x[ix[q[0]]] - x[ix[q[1]]]; new = {i for i, b in enumerate(B) if b[1] in ("D", "LED") and (V(b[2]) * (-1 if b[0].get("反接") else 1) < 0)}
        if new == off: break
        off = new
    out = []; Imax = max([abs(x[n + j]) for j, b in enumerate(ex) if b[3] == "V"] or [0]); E0 = max([abs(b[4]) for b in B if b[3] == "V"] or [0])
    for i, b in enumerate(B):
        if b[1] in ("A", "mA", "μA", "cs") and E0 and abs(V(b[2])) > .4 * E0 and not real: guard.issue(f"电流表“{nm(b[0], b[1])}”相当于直接接在电源两端，会烧坏")
        if b[1] in ("V", "vs") and E0 and Imax < 1e-4 * E0 and abs(V(b[2])) > .9 * E0 and any(c[1] in ("R", "lamp", "rheo", "box") for c in B) and not any(set(c[2]) == set(b[2]) for c in B if c is not b): guard.note(f"电压表“{nm(b[0], b[1])}”串在干路中，回路几乎没有电流，确认是否有意如此")
    if not real: return out
    f = lambda v: num(float(f"{v:.4g}"))
    for i, b in enumerate(B):
        if b[1] in ("S", "S2"): continue
        if b[3] == "R": v = V(b[2]); c = 0 if i in off else v / b[4]; out.append(f"{nm(b[0], b[1])}：U = {f(abs(v))} V，I = {f(abs(c))} A，P = {f(abs(v * c))} W" + ("（截止）" if i in off else ""))
        elif b[3] == "V": j = ex.index(b); out.append(f"{nm(b[0], b[1])}：输出电流 {f(x[n + j])} A，路端电压 {f(-V(b[2]))} V")
        elif b[3] == "T": j = ex.index(b); out.append(f"变压器：U1 = {f(abs(x[ix[b[2][0]]] - x[ix[b[2][1]]]))} V，U2 = {f(abs(x[ix[b[2][2]]] - x[ix[b[2][3]]]))} V，I1 = {f(abs(x[n + j]))} A，I2 = {f(abs(x[n + j] * b[4][0] / b[4][1]))} A")
    return out
