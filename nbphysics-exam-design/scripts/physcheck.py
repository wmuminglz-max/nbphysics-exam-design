#!/usr/bin/env python3
"""物理量与答案的核算：带单位计算、量纲、方程求根、核反应、光子与能级、数值模拟（第二条路）。
  python physcheck.py eval "m*v/(q*B)" m=1.67e-27kg v=3e6m/s q=qe B=0.5T      带单位求值，给出 2、3、4 位有效数字
  python physcheck.py eval "sqrt(2*g*h)" g=10m/s^2 h=0.8m --to km/h            --to 换成指定单位
  python physcheck.py units "m*g*h = m*v^2/2 + q*U" m=kg g=m/s^2 h=m v=m/s q=C U=V   查各项量纲；不写单位的字母按无量纲
  python physcheck.py limit "v0*(m-M)/(m+M)" v0=2 m=1 M=1 --vary M=0,1,1e9     逐个取特殊值，看极限情形是否合理
  python physcheck.py solve "20*t - 5*t^2 - 15" t=0:4                          区间内全部实根
  python physcheck.py round "h/(lam*c)" --exact lam=486.13e-9 --given lam=486e-9 h=6.63e-34 c=3e8   题给修约值与精确值各算一遍
  python physcheck.py collide m1=1 v1=4 m2=3 v2=0 [--e 1]                       碰撞：e=1 弹性，0 完全非弹性
  python physcheck.py nuclear "235U + n -> 144Ba + 89Kr + 3n"                  质量数、电荷数；--mass 时按自带质量表算能量
  python physcheck.py photon 2.55eV | 589nm | 5e14Hz                           光子能量、波长、频率、动量
  python physcheck.py levels [--z 1] [--n 5] [--photon 12.75] [--electron 12.5]  氢及类氢能级；能否被该光子、电子激发
  python physcheck.py sim 模拟.json                                            任意常微分方程，可设停止事件（写法见 --help-sim）
  python physcheck.py const [名字]                                             常数表
g 不设默认值，必须写明 10 或 9.8。角度写 37deg 或 37°；公式里乘号写 *，乘方写 ^ 或 **。
常数名：qe c h hbar kB G me mp mn u eps0 mu0 NA R ke（同名变量以命令行给的为准）。"""
import ast, json, math, re, sys

DIM = ("m", "kg", "s", "A", "K", "mol", "cd")
def D(**k): return tuple(float(k.get(x, 0)) for x in DIM)
_0 = D()
BASE = {"m": (1, D(m=1)), "g": (1e-3, D(kg=1)), "s": (1, D(s=1)), "A": (1, D(A=1)), "K": (1, D(K=1)), "mol": (1, D(mol=1)), "cd": (1, D(cd=1)),
        "N": (1, D(kg=1, m=1, s=-2)), "J": (1, D(kg=1, m=2, s=-2)), "W": (1, D(kg=1, m=2, s=-3)), "Pa": (1, D(kg=1, m=-1, s=-2)), "Hz": (1, D(s=-1)), "C": (1, D(A=1, s=1)), "V": (1, D(kg=1, m=2, s=-3, A=-1)),
        "Ω": (1, D(kg=1, m=2, s=-3, A=-2)), "F": (1, D(kg=-1, m=-2, s=4, A=2)), "Wb": (1, D(kg=1, m=2, s=-2, A=-1)), "T": (1, D(kg=1, s=-2, A=-1)), "H": (1, D(kg=1, m=2, s=-2, A=-2)), "eV": (1.602176634e-19, D(kg=1, m=2, s=-2)),
        "L": (1e-3, D(m=3)), "u": (1.66053906660e-27, D(kg=1)), "Bq": (1, D(s=-1))}
ONLY = {"min": (60, D(s=1)), "h": (3600, D(s=1)), "d": (86400, D(s=1)), "a": (365.25 * 86400, D(s=1)), "deg": (math.pi / 180, _0), "°": (math.pi / 180, _0), "rad": (1, _0), "r": (2 * math.pi, _0), "%": (.01, _0), "atm": (101325, D(kg=1, m=-1, s=-2)), "cmHg": (1333.22, D(kg=1, m=-1, s=-2)), "mmHg": (133.322, D(kg=1, m=-1, s=-2)), "t": (1e3, D(kg=1)), "l": (1e-3, D(m=3)), "au": (1.495978707e11, D(m=1)), "ly": (9.4607e15, D(m=1)), "ohm": BASE["Ω"], "Ohm": BASE["Ω"], "Ω": BASE["Ω"], "1": (1, _0)}
PRE = {"f": 1e-15, "p": 1e-12, "n": 1e-9, "μ": 1e-6, "µ": 1e-6, "m": 1e-3, "c": 1e-2, "d": 1e-1, "k": 1e3, "M": 1e6, "G": 1e9, "T": 1e12}


class Q:
    """带量纲的数。"""
    def __init__(s, v, d=_0): s.v, s.d = v, d
    def same(s, o, op):
        if any(abs(a - b) > 1e-9 for a, b in zip(s.d, o.d)): raise ValueError(f"量纲不同的量不能相{op}：{name(s.d)} 与 {name(o.d)}")
    def __add__(s, o): o = q(o); s.same(o, "加"); return Q(s.v + o.v, s.d)
    def __sub__(s, o): o = q(o); s.same(o, "减"); return Q(s.v - o.v, s.d)
    def __mul__(s, o): o = q(o); return Q(s.v * o.v, tuple(a + b for a, b in zip(s.d, o.d)))
    def __truediv__(s, o): o = q(o); return Q(s.v / o.v, tuple(a - b for a, b in zip(s.d, o.d)))
    def __pow__(s, o):
        o = q(o)
        if o.d != _0: raise ValueError("指数必须是纯数")
        return Q(s.v ** o.v, tuple(a * o.v for a in s.d))
    def __neg__(s): return Q(-s.v, s.d)


def q(x): return x if isinstance(x, Q) else Q(float(x))
def unit(s):
    """单位式 → Q。支持 m/s^2、kg*m/s、N·m、J/(kg*K)、m·s^-1。"""
    s = s.strip().replace("·", "*").replace("⋅", "*").replace("²", "^2").replace("³", "^3").replace("−", "-").replace(" ", "*").replace("℃", "K")
    T = re.findall(r"[A-Za-zμµΩ°%]+|\^?-?\d+(?:\.\d+)?|[*/()]", s); i = 0
    def atom(t):
        if t in ONLY and t not in BASE: return Q(*ONLY[t])
        if t in BASE: return Q(*BASE[t])
        if t[:1] in PRE and t[1:] in BASE: a, d = BASE[t[1:]]; return Q(PRE[t[0]] * a, d)
        raise ValueError(f"不认识单位“{t}”")
    def term():
        nonlocal i
        if T[i] == "(": i += 1; r = expr(); i += 1
        else: r = Q(float(T[i])) if re.match(r"-?\d", T[i]) else atom(T[i]); i += 1
        if i < len(T) and re.match(r"\^?-?\d", T[i]): r = r ** float(T[i].lstrip("^")); i += 1
        return r
    def expr():
        nonlocal i
        r = term()
        while i < len(T) and T[i] in "*/":
            o = T[i]; i += 1; x = term(); r = r * x if o == "*" else r / x
        return r
    return expr()


SI = [("N", "N"), ("J", "J"), ("W", "W"), ("Pa", "Pa"), ("V", "V"), ("Ω", "Ω"), ("F", "F"), ("Wb", "Wb"), ("T", "T"), ("H", "H"), ("C", "C"), ("Hz(或 s^-1)", "Hz"), ("m/s", "m/s"), ("m/s^2", "m/s^2"), ("N·s(或 kg·m/s)", "N*s"), ("N/C(或 V/m)", "N/C"), ("N/m", "N/m"), ("kg/m^3", "kg/m^3"), ("J/K", "J/K"), ("J/(kg·K)", "J/(kg*K)"), ("J·s", "J*s"), ("Ω·m", "Ω*m"), ("m^2", "m^2"), ("m^3", "m^3"), ("C/kg", "C/kg")]
def name(d):
    if all(abs(x) < 1e-9 for x in d): return "无量纲"
    raw = "·".join(f"{n}" + ("" if abs(x - 1) < 1e-9 else f"^{x:g}") for n, x in zip(DIM, d) if abs(x) > 1e-9)
    for n, u in SI:
        if all(abs(a - b) < 1e-9 for a, b in zip(unit(u).d, d)): return n
    return raw


CONST = {"qe": ("1.602176634e-19", "C", "元电荷"), "c": ("2.99792458e8", "m/s", "真空中光速"), "h": ("6.62607015e-34", "J*s", "普朗克常量"), "hbar": ("1.054571817e-34", "J*s", "h/2π"), "kB": ("1.380649e-23", "J/K", "玻耳兹曼常量"), "G": ("6.67430e-11", "N*m^2/kg^2", "引力常量"),
         "me": ("9.1093837e-31", "kg", "电子质量"), "mp": ("1.67262192e-27", "kg", "质子质量"), "mn": ("1.67492750e-27", "kg", "中子质量"), "u": ("1.66053907e-27", "kg", "原子质量单位，相当于 931.494 MeV"), "eps0": ("8.8541878e-12", "F/m", "真空电容率"), "mu0": ("1.25663706e-6", "H/m", "真空磁导率"),
         "NA": ("6.02214076e23", "mol^-1", "阿伏加德罗常数"), "R": ("8.314462618", "J/(mol*K)", "摩尔气体常量"), "ke": ("8.9875518e9", "N*m^2/C^2", "静电力常量")}
FN = {"sqrt": lambda a: a ** .5, "abs": lambda a: Q(abs(a.v), a.d)}
for _f in ("sin", "cos", "tan", "asin", "acos", "atan", "exp", "log", "log10", "sinh", "cosh", "tanh"): FN[_f] = _f


def val(s):
    """“3e6m/s”“0.5 T”“37deg”“qe”“m/s” → Q"""
    s = str(s).strip().replace("×10^", "e").replace("−", "-"); m = re.match(r"([-+]?\d+(?:\.\d*)?(?:[eE][-+]?\d+)?)\s*(.*)$", s)
    if m: return Q(float(m.group(1))) * (unit(m.group(2)) if m.group(2) else Q(1.))
    if re.fullmatch(r"-?[A-Za-z]\w*", s) and s.lstrip("-") in CONST: v = CONST[s.lstrip("-")]; r = Q(float(v[0])) * unit(v[1]); return -r if s[0] == "-" else r
    return unit(s)


def parse(e):
    e = e.strip()
    e = e.replace("^", "**").replace("×", "*").replace("·", "*").replace("−", "-").replace("（", "(").replace("）", ")").replace("π", "pi").replace("′", "_1"); e = re.sub(r"(\d(?:\.\d+)?)\s*(?:°|deg)", r"(\1*pi/180)", e)
    try: return ast.parse(e, mode="eval").body
    except SyntaxError: raise ValueError(f"算式“{e}”写法有误（乘号不能省略）")


def ev(n, V):
    if isinstance(n, str): n = parse(n)
    if isinstance(n, ast.Constant): return Q(float(n.value))
    if isinstance(n, ast.Name):
        if n.id in V: return V[n.id]
        if n.id == "pi": return Q(math.pi)
        if n.id in CONST: return val(n.id)
        raise ValueError(f"没有给出 {n.id} 的值" + ("（g 要写明 g=10m/s^2 或 g=9.8m/s^2）" if n.id == "g" else ""))
    if isinstance(n, ast.UnaryOp): x = ev(n.operand, V); return -x if isinstance(n.op, ast.USub) else x
    if isinstance(n, ast.BinOp):
        a, b = ev(n.left, V), ev(n.right, V); t = type(n.op)
        return a + b if t is ast.Add else a - b if t is ast.Sub else a * b if t is ast.Mult else a / b if t is ast.Div else a ** b
    if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in FN:
        x = ev(n.args[0], V); f = FN[n.func.id]
        if callable(f): return f(x)
        if any(abs(k) > 1e-9 for k in x.d): raise ValueError(f"{f} 的自变量必须无量纲，现在是 {name(x.d)}")
        return Q(getattr(math, f)(x.v))
    raise ValueError("算式里有不支持的写法")


def sig(v, n):
    """n 位有效数字，按试卷写法。"""
    if v == 0: return "0"
    e = math.floor(math.log10(abs(v)) + 1e-12); r = round(v, n - 1 - e); e = math.floor(math.log10(abs(r)) + 1e-12)
    return f"{r:.{max(0, n - 1 - e)}f}" if -3 <= e < n else f"{r / 10 ** e:.{n - 1}f}×10^{e}"


def show(x, to=None):
    u = unit(to) if to else None
    if u: x.same(u, "换算")
    v, n = (x.v / u.v, to) if u else (x.v, name(x.d)); n = "" if n == "无量纲" else " " + n
    warn = "  ⚠ 超过光速" if name(x.d) == "m/s" and abs(x.v) > 2.998e8 else ""; return f"{v:.6g}{n}　｜2 位 {sig(v, 2)}，3 位 {sig(v, 3)}，4 位 {sig(v, 4)}{warn}"


EL = "n H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og".split()
ALIAS = {"n": (1, 0), "p": (1, 1), "质子": (1, 1), "中子": (1, 0), "α": (4, 2), "alpha": (4, 2), "β": (0, -1), "β-": (0, -1), "beta": (0, -1), "e": (0, -1), "e-": (0, -1), "e+": (0, 1), "β+": (0, 1), "γ": (0, 0), "gamma": (0, 0), "ν": (0, 0), "nu": (0, 0), "D": (2, 1), "T": (3, 1), "d": (2, 1), "t": (3, 1)}
# 原子质量（u），用于核能估算；其余核素请自带质量数据
MASS = {(1, 0): 1.008665, (1, 1): 1.007825, (2, 1): 2.014102, (3, 1): 3.016049, (3, 2): 3.016029, (4, 2): 4.002602, (6, 3): 6.015123, (7, 3): 7.016003, (9, 4): 9.012183, (10, 5): 10.012937, (11, 5): 11.009305, (12, 6): 12.0, (13, 6): 13.003355, (14, 6): 14.003242, (14, 7): 14.003074, (16, 8): 15.994915, (17, 8): 16.999132, (27, 13): 26.981538, (30, 15): 29.978313, (30, 14): 29.973770, (56, 26): 55.934936, (92, 36): 91.926156, (89, 36): 88.917636, (141, 56): 140.914411, (144, 56): 143.922953, (206, 82): 205.974465, (210, 84): 209.982874, (226, 88): 226.025410, (222, 86): 222.017578, (234, 90): 234.043601, (235, 92): 235.043930, (238, 92): 238.050788}


def nuc(t):
    t = t.strip(); m = re.match(r"^(\d+)\s*(?=[^\d_^])(?![A-Z][a-z]?\s*-)", t); k = 1
    if t in ALIAS: return 1, *ALIAS[t], t
    m = re.fullmatch(r"(?:(\d+)\s*[*×]\s*)?\^?\{?(\d+)\}?(?:_\{?(-?\d+)\}?)?\s*([A-Z][a-z]?)", t) or re.fullmatch(r"(?:(\d+)\s*[*×]\s*)?(?:_\{?(-?\d+)\}?)\^?\{?(\d+)\}?\s*([A-Z][a-z]?)", t)
    if m:
        z0, a = (m.group(3), m.group(2)) if "^" in t.split("_")[0] or not t.lstrip("0123456789*× ").startswith("_") else (m.group(2), m.group(3)); s = m.group(4)
        if s not in EL: raise ValueError(f"没有元素 {s}")
        z = EL.index(s)
        if z0 is not None and int(z0) != z: raise ValueError(f"{s} 的电荷数是 {z}，写成了 {z0}")
        return int(m.group(1) or 1), int(a), z, f"{a}{s}"
    m = re.fullmatch(r"(\d+)\s*[*×]?\s*(\S+)", t)
    if m and m.group(2) in ALIAS: return int(m.group(1)), *ALIAS[m.group(2)], m.group(2)
    m = re.fullmatch(r"(\d+)\s*[*×]?\s*(\d+)\s*([A-Z][a-z]?)", t)
    if m and m.group(3) in EL: return int(m.group(1)), int(m.group(2)), EL.index(m.group(3)), m.group(2) + m.group(3)
    raise ValueError(f"看不懂“{t}”。核素写 235U 或 ^235_92U，多个写 3n、2*4He，另有 n p e- e+ α γ")


def reactions(text):
    """从试卷文字里找出核反应方程，逐个查守恒。→ (可核的方程数, [问题])；含未知核 X、Y、Z 的方程不判。"""
    S = r"(?:\\mathrm\{\s*([A-Za-z]+)\s*\}|([A-Z][a-z]?|[npeα](?![A-Za-z])))"; N = lambda a, z, m: f"\\nuc{{{a}}}{{{z}}}{{{m[3] or m[4]}}}"
    t = re.sub(r"(?:\{\})?_\{\s*([-−]?\d+)\s*\}\s*\^\{\s*([-−]?\d+)\s*\}\s*" + S, lambda m: N(m[2], m[1], m), text); t = re.sub(r"(?:\{\})?\^\{\s*([-−]?\d+)\s*\}\s*_\{\s*([-−]?\d+)\s*\}\s*" + S, lambda m: N(m[1], m[2], m), t).replace("−", "-")
    n, bad = 0, []
    for f in re.findall(r"\$([^$]*\\nuc[^$]*(?:\\to|→|=)[^$]*)\$", t):
        A = []
        for side in re.split(r"\\to|→|=", f)[:2]:
            a = z = 0
            for c, x, y, s in re.findall(r"(?:(?<![\d}])(\d+)\s*)?\\nuc\{([^{}]*)\}\{([^{}]*)\}\{([^{}]*)\}", side):
                if not re.fullmatch(r"\d+", x) or not re.fullmatch(r"-?\d+", y): a = None; break
                a += int(c or 1) * int(x); z += int(c or 1) * int(y)
                if s in EL and s != "n" and EL.index(s) != int(y): bad.append(f"核素 {x}{s} 的电荷数写成了 {y}，应为 {EL.index(s)}")
            if a is None: break
            A.append((a, z))
        if len(A) == 2 and not re.search(r"(?<![A-Za-z])[XYZ](?![a-z])", re.sub(r"\\nuc\{[^}]*\}\{[^}]*\}\{\w*\}", "", f)):
            n += 1
            if A[0] != A[1]: bad.append(f"核反应方程不守恒：左 A={A[0][0]}、Z={A[0][1]}，右 A={A[1][0]}、Z={A[1][1]}")
    return n, bad


def nuclear(eq, mass=False):
    a, b = re.split(r"->|→|=", eq); L, R = ([nuc(t) for t in re.split(r"\s\+\s|\+(?=\s)|(?<=\s)\+", s) if t.strip()] for s in (a, b)); A = [sum(k * x for k, x, *_ in S) for S in (L, R)]; Z = [sum(k * z for k, _, z, _ in S) for S in (L, R)]; ok = A[0] == A[1] and Z[0] == Z[1]
    print(("✓ " if ok else "✗ ") + f"质量数 {A[0]} → {A[1]}，电荷数 {Z[0]} → {Z[1]}")
    if not ok:
        da, dz = A[0] - A[1], Z[0] - Z[1]; print(f"  右侧还差质量数 {da}、电荷数 {dz}" + (f"，相当于 {next((n for n, v in ALIAS.items() if v == (da, dz)), '') or (str(da) + EL[dz] if da > 0 and 0 < dz < len(EL) else '')}" if da >= 0 else ""))
    if mass:
        miss = [n for S in (L, R) for k, x, z, n in S if x and (x, z) not in MASS]
        if miss: print("  质量表里没有：" + "、".join(miss) + "，请用 eval 自带质量计算"); return ok
        m = lambda S: sum(k * MASS.get((x, z), 0) for k, x, z, n in S); e = sum(k for S in (L, R) for k, x, z, n in S if (x, z) == (0, 1)); dm = m(L) - m(R) - 2 * e * 5.4858e-4
        print(f"  质量亏损 {dm:.6f} u，{'放出' if dm > 0 else '吸收'}能量 {abs(dm) * 931.494:.3f} MeV（用原子质量算，电子质量已相消" + ("，正电子另扣两个电子质量" if e else "") + "）")
    return ok


SIM = """数值模拟说明书（JSON）：
{"常量":{"m":0.1,"k":4,"g":10,"mu":0.2}, "初值":{"x":0,"v":2}, "导数":{"x":"v","v":"-k/m*x - mu*g*sign(v)"},
 "到":5, "停止":{"v 减为 0":"v","到达 x=1":"x-1"}, "输出":["x","v","m*v**2/2"], "过零方向":{"v 减为 0":-1}}
“停止”里任一表达式过零即停，报告时刻和各输出量；"记录" 与 "停止" 写法相同，但只记下时刻、不停止。可用 sin cos sqrt exp sign abs pi 与 where(条件, a, b)。"""


def sim(path):
    import numpy as np
    from scipy.integrate import solve_ivp
    s = json.load(open(path, encoding="utf-8")); C = {k: float(v) for k, v in s.get("常量", {}).items()}; X = list(s["初值"]); y0 = [float(s["初值"][k]) for k in X]; F = {k: getattr(np, k) for k in ("sin", "cos", "tan", "sqrt", "exp", "log", "sign", "abs", "where", "pi", "arctan2", "hypot")}
    miss = [k for k in X if k not in s["导数"]]
    if miss: sys.exit(f"缺少 {'、'.join(miss)} 的导数")
    code = lambda e: compile(ast.parse(e.replace("^", "**"), mode="eval"), "<式>", "eval"); f = {k: code(s["导数"][k]) for k in X}; run = lambda c, t, y: eval(c, {"__builtins__": {}}, dict(F, t=t, **C, **dict(zip(X, y)))); E = []; names = []
    for kind in ("停止", "记录"):
        for n, e in s.get(kind, {}).items():
            c = code(e); g = (lambda c: lambda t, y: float(run(c, t, y)))(c); g.terminal = kind == "停止"; g.direction = s.get("过零方向", {}).get(n, 0); E.append(g); names.append((kind, n))
    r = solve_ivp(lambda t, y: [float(run(f[k], t, y)) for k in X], (0, float(s["到"])), y0, events=E or None, rtol=1e-9, atol=1e-11, max_step=float(s["到"]) / 400); out = [(e, code(e)) for e in s.get("输出", X)]
    if not r.success: sys.exit("积分失败：" + r.message)
    rep = lambda t, y: f"t = {t:.6g}：" + "，".join(f"{e} = {float(run(c, t, y)):.6g}" for e, c in out); print("初始　" + rep(0, y0))
    for (kind, n), T, Y in zip(names, r.t_events or [], r.y_events or []):
        for t, y in list(zip(T, Y))[:8]:
            if t > 1e-9: print(f"{kind}｜{n}　{rep(t, y)}")
    print("终了　" + rep(r.t[-1], r.y[:, -1])); print("把这里的结果与解析解对照，相差应在末位修约之内。")


def main():
    A = sys.argv[1:]
    if not A or A[0] in ("-h", "--help"): print(__doc__); return 0
    if "--help-sim" in A: print(SIM); return 0
    cmd, A = A[0], A[1:]; opt = {}; pos, kv = [], []; i = 0; mode = None
    while i < len(A):
        a = A[i]
        if a in ("--exact", "--given"): mode = a[2:]; opt.setdefault(mode, [])
        elif a == "--mass": opt["mass"] = True
        elif a.startswith("--"): opt[a[2:]] = A[i + 1]; i += 1
        elif re.match(r"^[A-Za-zα-ωΑ-Ω]\w*=(?!=)", a) and not (cmd in ("eval", "units", "limit", "round", "solve", "nuclear") and not pos): (opt[mode] if mode else kv).append(a.split("=", 1))
        else: pos.append(a)
        i += 1
    V = lambda L: {k: val(v) for k, v in L}
    if cmd == "eval":
        if len(pos) != 1: raise ValueError("算式要用引号括起来，写成一个参数")
        print(show(ev(pos[0], V(kv)), opt.get("to")))
    elif cmd == "units":
        vs = V(kv); sides = [ev(x, {k: Q(1.2345 + .37 * i, v.d) for i, (k, v) in enumerate(vs.items())}) for x in re.split(r"(?<![<>=!])=(?!=)", pos[0])]
        for x, t in zip(sides, pos[0].split("=")): print(f"{t.strip()}：{name(x.d)}")
        if len(sides) > 1: ok = all(all(abs(a - b) < 1e-9 for a, b in zip(x.d, sides[0].d)) for x in sides); print("✓ 两边量纲相同" if ok else "✗ 两边量纲不同"); return 0 if ok else 1
    elif cmd == "limit":
        k, L = opt["vary"].split("=")
        for x in L.split(","):
            try: r = f"{ev(pos[0], dict(V(kv), **{k: val(x)})).v:.6g}"
            except (ZeroDivisionError, OverflowError): r = "无定义"
            print(f"{k} = {x:<8} → {r}")
        print("看一看：趋于 0、相等、趋于无穷时，结果与直觉或已知规律是否一致。")
    elif cmd == "solve":
        k, r = next((a, b) for a, b in kv if ":" in b); lo, hi = map(float, r.split(":")); W = {a: Q(val(b).v) for a, b in kv if a != k}; e = pos[0]
        if "=" in e: a, b = e.split("="); e = f"({a})-({b})"
        n = parse(e)
        def f(x):
            try: v = ev(n, dict(W, **{k: Q(x)})).v; return v if not isinstance(v, complex) else float("nan")
            except (ZeroDivisionError, ValueError, OverflowError): return float("nan")
        N = 4000; X = [lo + (hi - lo) * i / N for i in range(N + 1)]; Y = [f(x) for x in X]; R = [x for x, y in zip(X, Y) if y == 0]
        for a, b, p, w in zip(X, X[1:], Y, Y[1:]):
            if p * w < 0 and abs(p - w) < 1e3 * (abs(p) + abs(w)) :
                for _ in range(80):
                    m = (a + b) / 2; y = f(m)
                    if p * y <= 0: b = m
                    else: a, p = m, y
                if abs(f(a)) < 1e-3 * max(1e-9, *(abs(y) for y in Y if y == y)): R.append(a)
        R = sorted(set(round(x, 10) for x in R)); print(f"{k} 在 [{lo:g}, {hi:g}] 内有 {len(R)} 个根：" + "，".join(f"{x:.6g}" for x in R) + ("" if R else "（重根不会变号，可能漏掉，可缩小区间或看图）"))
        if len(R) > 1: print("有多个根：逐个对照题意取舍，解析里写明舍去的理由。")
    elif cmd == "round":
        b = V(kv); g = V(opt.get("given", [])); e = V(opt.get("exact", [])); x, y = ev(pos[0], {**b, **e, **{k: v for k, v in g.items() if k not in e}}), ev(pos[0], {**b, **e, **g}); print(f"精确值算：{show(x)}\n题给值算：{show(y)}"); d = abs(x.v - y.v) / (abs(x.v) or 1)
        for n in (2, 3): print(f"{n} 位有效数字：{'一致' if sig(x.v, n) == sig(y.v, n) else '不一致，改题给数据或放宽答案范围'}")
        print(f"相对差 {d:.2%}")
    elif cmd == "collide":
        v = {k: float(x) for k, x in kv}; m, M, a, b = v["m1"], v["m2"], v["v1"], v["v2"]; e = float(opt.get("e", 1)); c = (m * a + M * b) / (m + M); p, w = c - M * e * (a - b) / (m + M), c + m * e * (a - b) / (m + M); loss = m * M / (m + M) * (a - b) ** 2 / 2 * (1 - e * e)
        print(f"碰后 v1' = {p:.6g}，v2' = {w:.6g}，质心速度 {c:.6g}\n动量 {m * a + M * b:.6g} → {m * p + M * w:.6g}；动能 {(m * a * a + M * b * b) / 2:.6g} → {(m * p * p + M * w * w) / 2:.6g}，损失 {loss:.6g}")
        if a <= b: print("⚠ v1 不大于 v2，两物体不会这样相碰")
        print(f"可能的碰撞：v2' 介于 {c:.6g}（完全非弹性）与 {c + m * (a - b) / (m + M):.6g}（弹性）之间")
    elif cmd == "nuclear": return 0 if nuclear(" ".join(pos), "mass" in opt) else 1
    elif cmd == "photon":
        x = val(pos[0]); n = name(x.d); H, c, e = 6.62607015e-34, 2.99792458e8, 1.602176634e-19; E = x.v if n == "J" else H * c / x.v if n == "m" else H * x.v if n.startswith("Hz") else None
        if E is None: raise ValueError("写成 2.55eV、589nm 或 5e14Hz")
        lam = H * c / E; print(f"E = {E / e:.5g} eV = {E:.4g} J；λ = {lam * 1e9:.5g} nm（{'可见光' if 380e-9 <= lam <= 760e-9 else '紫外或更短' if lam < 380e-9 else '红外或更长'}）；ν = {E / H:.4g} Hz；p = {E / c:.4g} kg·m/s")
    elif cmd == "levels":
        z, n = int(opt.get("z", 1)), int(opt.get("n", 5)); E = [-13.6 * z * z / k ** 2 for k in range(1, n + 1)]; print("  ".join(f"E{k + 1} = {x:.4g}" for k, x in enumerate(E)) + "（eV）")
        for i in range(n):
            for j in range(i): d = E[i] - E[j]; print(f"  {i + 1}→{j + 1}：{d:.4g} eV，{1239.84 / d:.4g} nm" + ("，可见光" if 380 <= 1239.84 / d <= 760 else ""))
        if "photon" in opt: p = float(opt["photon"]); L = [k + 2 for k, x in enumerate(-13.6 * z * z / k ** 2 for k in range(2, 60)) if abs(x - E[0] - p) < .006]; print(f"基态吸收 {p} eV 光子：" + (f"跃迁到 n = {L[0]}" if L else f"电离，光电子动能 {p + E[0]:.3g} eV" if p >= -E[0] else "不能吸收（光子能量须等于能级差）"))
        if "electron" in opt: p = float(opt["electron"]); L = [k for k in range(2, 60) if -13.6 * z * z / k ** 2 - E[0] <= p]; print(f"基态受 {p} eV 电子碰撞：" + (f"最高到 n = {max(L)}" + ("，且可电离" if p >= -E[0] else "") if L else "不能激发（电子能量须不小于能级差）"))
    elif cmd == "sim": sim(pos[0])
    elif cmd == "const":
        for k, (v, u, t) in CONST.items():
            if not pos or pos[0] in (k, t): print(f"{k:<5}{v:<18}{u:<14}{t}")
    else: raise ValueError(f"没有“{cmd}”这个命令，运行 -h 看用法")
    return 0


if __name__ == "__main__":
    try: sys.exit(main())
    except (ValueError, KeyError, StopIteration) as e: sys.exit(f"没有算成：{e}")
