#!/usr/bin/env python3
"""物理公式：一套写法，四种输出（PDF 用的 HTML、Word 可编辑公式、图中矢量文字、纯文本）。
写法是 LaTeX 的常用子集，放在一对 $ 之间：
  $v_0$  $x_1$  $E_k$  $v^2$  $v_0^2$  $\\frac{1}{2}mv^2$  $\\sqrt{2gh}$  $\\sin\\theta$  $\\Delta x$  $\\vec{F}$  $\\bar{v}$  $T'$
  $\\begin{cases} a \\\\ b \\end{cases}$   $\\left(\\frac{a}{b}\\right)^2$   $\\nuc{235}{92}{U}$（质量数、电荷数、符号）
  单位：$g=10\\u{m/s^2}$ 或直接写在 $ 外：10 m/s^2、6.63×10^-34 J·s（^ 后的数字自动上标，连字符自动变负号）
正斜体按真卷执行：物理量斜体；下标默认正体，x y z n i j t 与希腊字母除外；要改用 \\mathrm{} 或 \\mathit{}；
  π、函数名、单位、Δ 为正体。
  python phmath.py '$E=\\frac{Q}{4\\pi\\varepsilon_0 r^2}$'      # 查看解析结果"""
import html, re, sys

GREEK = dict(alpha="α", beta="β", gamma="γ", delta="δ", epsilon="ε", varepsilon="ε", zeta="ζ", eta="η", theta="θ", vartheta="θ", iota="ι", kappa="κ",
             mu="μ", nu="ν", xi="ξ", rho="ρ", sigma="σ", tau="τ", phi="φ", varphi="φ", chi="χ", psi="ψ", omega="ω", lamda="λ")
GREEK["lambda"] = "λ"
UPRIGHT = dict(pi="π", Delta="Δ", Omega="Ω", Phi="Φ", Sigma="Σ", Psi="Ψ", Gamma="Γ", Lambda="Λ", Theta="Θ", hbar="ħ", infty="∞", circ="°", degree="°", angle="∠", triangle="△", ohm="Ω",
               ldots="…", cdots="⋯", dots="…", therefore="∴", because="∵", prime="′", odot="⊙", otimes="⊗", star="★", backslash="\\", ell="l")
OPS = {"times": "×", "cdot": "·", "div": "÷", "pm": "±", "mp": "∓", "le": "≤", "leq": "≤", "leqslant": "≤", "ge": "≥", "geq": "≥", "geqslant": "≥", "ne": "≠", "neq": "≠", "approx": "≈", "equiv": "≡", "sim": "∼",
       "propto": "∝", "to": "→", "rightarrow": "→", "longrightarrow": "⟶", "Rightarrow": "⇒", "ll": "≪", "gg": "≫", "perp": "⊥", "parallel": "∥", "in": "∈", "lt": "<", "gt": ">", "colon": "∶", "sum": "∑", "int": "∫", "partial": "∂"}
REL = set("=<>≤≥≠≈≡∼∝→⟶⇒≪≫⊥∥∈")
FUN = "sin cos tan cot arcsin arccos arctan ln lg log exp lim max min".split()
SPACE = {",": "\u2009", ":": "\u2005", ";": "\u2004", "quad": "\u2003", "qquad": "\u2003\u2003", " ": "\u2009", "!": ""}
ACC = {"vec": "→", "bar": "¯", "overline": "¯", "hat": "^", "tilde": "~", "dot": "˙", "ddot": "¨", "underline": "_"}
SUBIT = set("xyznijt")
UNITS = r"(?:kW·h|N·m|J·s|MeV|GeV|keV|eV|kHz|MHz|GHz|THz|Hz|rad|mol|kPa|MPa|Pa|kΩ|MΩ|mΩ|Ω|mm|cm|dm|km|nm|μm|pm|m|kg|mg|μg|g|ms|μs|ns|s|min|h|mA|μA|A|kV|mV|μV|V|kW|MW|GW|W|kJ|MJ|J|kN|N|mT|T|Wb|μF|pF|nF|F|mH|H|C|K|℃|L|mL|cd|dB|u)"


class Bad(ValueError): pass


# ------------------------------------------------------------------ 解析
def _tok(s):
    return re.findall(r"\\[A-Za-z]+|\\.|[0-9]+(?:\.[0-9]+)?|\s+|.", s, re.S)


class _P:
    def __init__(p, s): p.t, p.i, p.s = _tok(s), 0, s
    def peek(p): return p.t[p.i] if p.i < len(p.t) else None
    def next(p): v = p.peek(); p.i += 1; return v
    def ws(p):
        while p.peek() is not None and p.peek().isspace(): p.i += 1
    def raw(p):
        """取花括号内的原文。"""
        p.ws()
        if p.peek() != "{": return p.next() or ""
        p.next(); d, o = 1, ""
        while d:
            t = p.next()
            if t is None: raise Bad(f"公式缺少右花括号：${p.s}$")
            d += {"{": 1, "}": -1}.get(t, 0); o += t if d else ""
        return o
    def arg(p, digit=True):
        p.ws(); t = p.peek()
        if t is None: raise Bad(f"公式不完整：${p.s}$")
        if t == "{": p.next(); r = p.row({"}"}); p.next(); return r
        if len(t) > 1 and t.isdigit() and digit: p.t[p.i:p.i + 1] = [t[0], t[1:]]      # \\frac12 取一位数字
        if t in "-−+" and p.i + 1 < len(p.t) and p.t[p.i + 1][0].isdigit() and not digit: p.next(); return [("n", t.replace("-", "−")), ("num", p.next())]      # 10^-34
        n = p.atom(); return n if isinstance(n, list) else [n]
    def row(p, stop):
        out = []
        while True:
            t = p.peek()
            if t is None:
                if stop & {None}: return out
                raise Bad(f"公式括号不配对：${p.s}$")
            if t in stop: return out
            if t.isspace(): p.next(); continue
            if t in "^_" and t:
                sub, sup = None, None
                while (p.ws() or p.peek()) in ("^", "_"):
                    k = p.next(); a = p.arg(False)
                    if k == "_": sub = (sub or []) + a
                    else: sup = (sup or []) + a
                base = out.pop() if out else ("n", "")
                if base[0] == "scr": sub, sup, base = (base[2] or []) + (sub or []) or None, (base[3] or []) + (sup or []) or None, base[1]
                if sup and len(sup) == 1 and sup[0] == ("n", "°"): out += [base, ("n", "°")]; continue
                out.append(("scr", base, _subfix(sub) if sub else None, _upsup(sup) if sup else None)); continue
            if t == "'":
                p.next(); n = 1
                while p.peek() == "'": p.next(); n += 1
                b = out.pop() if out else ("n", "")
                if b[0] == "scr": out.append(("scr", b[1], b[2], (b[3] or []) + [("n", "′" * n)]))
                else: out.append(("scr", b, None, [("n", "′" * n)]))
                continue
            a = p.atom()
            if a is not None: out += a if isinstance(a, list) else [a]
    def atom(p):
        t = p.next()
        if t is None: raise Bad(f"公式不完整：${p.s}$")
        if t == "{": r = p.row({"}"}); p.next(); return ("grp", r)
        if t[0].isdigit(): return ("num", t)
        if t[0] == "\\":
            c = t[1:]
            if c in GREEK: return ("i", GREEK[c])
            if c in UPRIGHT: return ("n", UPRIGHT[c])
            if c in OPS: return ("op", OPS[c])
            if c in FUN: return ("fn", c)
            if c in SPACE: return ("sp", SPACE[c])
            if c in ("frac", "dfrac", "tfrac"): a = p.arg(); return ("frac", a, p.arg())
            if c == "sqrt":
                p.ws(); idx = None
                if p.peek() == "[": p.next(); idx = p.row({"]"}); p.next()
                return ("sqrt", p.arg(), idx)
            if c in ACC: return ("acc", ACC[c], p.arg())
            if c in ("mathrm", "text", "rm", "textrm", "operatorname"): return ("n", _plain(p.raw()))
            if c == "u": return ("unit", unit(p.raw()))
            if c in ("mathit", "it"): return ("i", _plain(p.raw()))
            if c in ("mathbf", "boldsymbol"): return ("b", _plain(p.raw()))
            if c == "nuc": a, z, x = p.raw(), p.raw(), p.raw(); return ("nuc", a.replace("-", "−"), z.replace("-", "−"), _plain(x))
            if c == "left":
                p.ws(); l = p.next(); r = p.row({"\\right"}); p.next(); p.ws(); e = p.next(); f = lambda x: {"\\{": "{", "\\}": "}", ".": "", "\\|": "‖", "\\langle": "⟨", "\\rangle": "⟩"}.get(x, x); return ("fence", f(l), r, f(e))
            if c == "begin":
                env = p.raw()
                if env not in ("cases", "matrix", "aligned", "array"): raise Bad(f"不支持的环境 {env}：${p.s}$")
                if env == "array": p.raw()
                rows, cur = [], []
                while True:
                    cur.append(p.row({"&", "\\\\", "\\end"})); e = p.next()
                    if e == "&": continue
                    rows.append(cur); cur = []
                    if e == "\\end": p.raw(); break
                return ("cases" if env == "cases" else "matrix", [r for r in rows if any(r)])
            if c in "{}%$#&_|": return ("op" if c == "|" else "n", "‖" if c == "|" else c)
            if c in ("displaystyle", "limits", "nolimits", "right"): return None
            raise Bad(f"公式里有不认识的命令 \\{c}：${p.s}$")
        if t == "~": return ("sp", "\u00a0")
        if t.isascii() and t.isalpha(): return ("i", t)
        if t in "αβγδεζηθικλμνξρστυφχψω": return ("i", t)
        if t == "-": return ("op", "−")
        if t in "+−×÷±=<>≤≥≠≈≡∼∝→⟶⇒≪≫·∶⊥∥∈*/:|": return ("op", {"*": "×"}.get(t, t))
        return ("n", t)


def _plain(s): return re.sub(r"\\([A-Za-z]+)", lambda m: GREEK.get(m[1]) or UPRIGHT.get(m[1]) or OPS.get(m[1]) or m[0], s.replace("~", "\u00a0")).replace("\\,", "\u2009").replace("{", "").replace("}", "")


def _subfix(a):
    """下标：拉丁字母默认正体，x y z n i j t 斜体；整串多字母一律正体（max、min、AB 除外由作者用 \\mathit 指定）。"""
    letters = [x for x in a if x[0] == "i" and x[1].isascii()]
    def f(x):
        if x[0] == "i" and x[1].isascii() and len(x[1]) == 1 and not (x[1] in SUBIT and len(letters) == 1): return ("n", x[1])
        return x
    return [f(x) for x in a]


def _upsup(a): return a


def parse(s):
    p = _P(s); return p.row({None}) if s.strip() else []


def unit(s):
    """单位串 → [(文本, 是否上标)]。m/s^2、kg·m^-1·s^-2、V·m^{-1}"""
    s = s.replace("*", "·").replace(".", "·") if not re.search(r"\d\.\d", s) else s; out = []
    s = _plain(re.sub(r"\^\{([^}]*)\}", r"^\1", s))
    for x in re.split(r"(\^[-−]?\d+)", s):
        if x: out.append((x[1:].replace("-", "−"), True) if x[0] == "^" else (x, False))
    return out


# ------------------------------------------------------------------ 复杂度与宽度
def simple(R):
    """只有字母、数字、运算符和单侧上下标的公式可直接排成普通文字。"""
    for n in R:
        k = n[0]
        if k in ("i", "n", "b", "num", "op", "fn", "sp", "unit"):
            if k == "op" and n[1] in "∑∫": return False
            continue
        if k == "grp":
            if not simple(n[1]): return False
        elif k == "scr":
            if n[1][0] not in ("i", "n", "b", "num", "fn", "op") or n[2] and n[3] and not all(x == ("n", "′") for x in n[3]): return False
            if not all(simple(x) and not any(y[0] == "scr" for y in x) for x in n[2:] if x): return False
        else: return False
    return True


def tall(R):
    """含分式等需要加高行距的结构。"""
    return any(n[0] in ("frac", "cases", "matrix") or n[0] == "sqrt" and tall(n[1]) or n[0] == "fence" and tall(n[2]) or n[0] in ("grp",) and tall(n[1]) or n[0] == "scr" and tall([n[1]]) or n[0] == "acc" and tall(n[2]) for n in R)


def text(R):
    """纯文本形式：供核查、测宽、目录使用。"""
    o = ""
    for n in R:
        k = n[0]
        if k in ("i", "n", "b", "num", "op", "fn", "sp"): o += n[1]
        elif k == "unit": o += "".join(("^" if u else "") + t for t, u in n[1])
        elif k == "grp": o += text(n[1])
        elif k == "scr": o += text([n[1]]) + (("_" + _br(text(n[2]))) if n[2] else "") + ((text(n[3]) if text(n[3]).strip("′") == "" else "^" + _br(text(n[3]))) if n[3] else "")
        elif k == "frac": o += "(" + text(n[1]) + ")/(" + text(n[2]) + ")"
        elif k == "sqrt": o += "√(" + text(n[1]) + ")"
        elif k == "acc": o += text(n[2])
        elif k == "fence": o += n[1] + text(n[2]) + n[3]
        elif k == "nuc": o += f"{n[1]}/{n[2]} {n[3]}"
        elif k in ("cases", "matrix"): o += "；".join(" ".join(text(c) for c in r) for r in n[1])
    return o


def _br(s): return s if len(s) == 1 else "{" + s + "}"


def width(R):
    """以“字”为单位的估宽。"""
    w = 0
    for n in R:
        k = n[0]
        if k in ("i", "n", "b", "num", "fn"): w += sum(1 if ord(c) >= 0x2E80 else .5 for c in n[1])
        elif k == "op": w += .56 + (.5 if n[1] in REL else .4 if n[1] in "+−±" else .1)
        elif k == "sp": w += .2 * len(n[1])
        elif k == "unit": w += .2 + sum((.33 if u else .55) * len(t) for t, u in n[1])
        elif k == "grp": w += width(n[1])
        elif k == "scr": w += width([n[1]]) + .68 * max(width(n[2] or []), width(n[3] or []))
        elif k == "frac": w += max(width(n[1]), width(n[2])) + .3
        elif k == "sqrt": w += width(n[1]) + .8
        elif k == "acc": w += width(n[2])
        elif k == "fence": w += width(n[2]) + .7
        elif k == "nuc": w += .68 * max(len(n[1]), len(n[2])) * .5 + .7 * len(n[3])
        elif k in ("cases", "matrix"): w += .6 + max(sum(width(c) + .5 for c in r) for r in n[1])
    return w


# ------------------------------------------------------------------ HTML
def _e(s): return html.escape(s)


def _spaced(n): return n[0] == "op" and (n[1] in REL or n[1] in "+−±∓×÷")


def to_html(R):
    return _spans(R) if simple(R) else _mathml(R)


def _spans(R, lvl=0):
    o = ""
    for j, n in enumerate(R):
        k = n[0]; un = j == 0 or R[j - 1][0] == "op" and R[j - 1][1] not in "|)" or lvl       # 一元正负号不留空
        if k == "i": o += f"<i>{_e(n[1])}</i>"
        elif k == "b": o += f"<b><i>{_e(n[1])}</i></b>"
        elif k in ("n", "num"): o += _e(n[1])
        elif k == "fn": o += ('<span class="ts"></span>' if j else "") + n[1] + '<span class="ts"></span>'
        elif k == "sp": o += n[1]
        elif k == "op": o += _e(n[1]) if un or not _spaced(n) else ("<wbr>" if n[1] in REL and width(R[:j]) > 3 else "") + f'<span class="op1">{_e(n[1])}</span>'
        elif k == "unit": o += ('<span class="ts"></span>' if j else "") + "".join(f"<sup>{_e(t)}</sup>" if u else _e(t) for t, u in n[1])
        elif k == "grp": o += _spans(n[1], lvl)
        elif k == "scr":
            pr = n[3] and all(x[1].strip("′") == "" for x in n[3]); b = _spans([n[1]], lvl)
            o += b + (f"<sub>{_spans(n[2], 1)}</sub>" if n[2] else "") + (_e("".join(x[1] for x in n[3])) if pr else "") + (f"<sup>{_spans(n[3], 1)}</sup>" if n[3] and not pr else "")
    return o


def split(R):
    """长公式在顶层等号、约等号前断开，便于换行。"""
    out, cur = [], []
    for n in R:
        if n[0] == "op" and n[1] in REL and cur and width(cur) > 5: out.append(cur); cur = []
        cur.append(n)
    return out + [cur] if cur else out


def _mathml(R):
    parts = split(R)
    return "<wbr>".join(f'<math>{_mr(p, j > 0)}</math>' for j, p in enumerate(parts))


def _mr(R, cont=False):
    x = "".join(_m(n, j == 0 and not cont or j > 0 and R[j - 1][0] == "op" and R[j - 1][1] not in "|") for j, n in enumerate(R)); return f"<mrow>{x}</mrow>"


def _m(n, un=False):
    k = n[0]
    if k == "i": return "".join(f'<mi class="v" mathvariant="normal">{_e(c)}</mi>' for c in n[1])
    if k == "b": return f'<mi class="v" mathvariant="normal" style="font-weight:bold">{_e(n[1])}</mi>'
    if k == "num": return f"<mn>{n[1]}</mn>"
    if k == "n":
        if n[1] in ("(", ")", "[", "]"): return f'<mo stretchy="false" lspace="0" rspace="0">{n[1]}</mo>'
        return f'<mtext>{_e(n[1])}</mtext>' if len(n[1]) > 1 or ord(n[1]) >= 0x2E80 else f'<mi mathvariant="normal">{_e(n[1])}</mi>'
    if k == "fn": return f'<mi mathvariant="normal">{n[1]}</mi><mspace width=".15em"/>'
    if k == "sp": return f'<mspace width="{max(.12, .17 * len(n[1])):.2f}em"/>'
    if k == "op":
        s = ".28em" if n[1] in REL else ".2em" if n[1] in "+−±∓" else ".1em" if n[1] in "×÷" else "0"
        if un: s = "0"
        return f'<mo stretchy="false" lspace="{s}" rspace="{s}">{_e(n[1])}</mo>'
    if k == "unit": return '<mspace width=".17em"/>' + _mu(n[1])
    if k == "grp": return _mr(n[1])
    if k == "scr":
        b = _m(n[1], True); sub, sup = (_mr(n[2]) if n[2] else None), (_mr(n[3]) if n[3] else None)
        return f"<msubsup>{b}{sub}{sup}</msubsup>" if sub and sup else f"<msub>{b}{sub}</msub>" if sub else f"<msup>{b}{sup}</msup>"
    if k == "frac": return f'<mfrac displaystyle="true"><mrow>{_mr(n[1])}</mrow><mrow>{_mr(n[2])}</mrow></mfrac>'
    if k == "sqrt": return f"<msqrt>{_mr(n[1])}</msqrt>" if not n[2] else f"<mroot>{_mr(n[1])}{_mr(n[2])}</mroot>"
    if k == "acc":
        if n[1] == "_": return f'<munder>{_mr(n[2])}<mo>_</mo></munder>'
        if n[1] == "¯": return f'<mover>{_mr(n[2])}<mo stretchy="true" class="ov">\u203e</mo></mover>'
        return f'<mover accent="true">{_mr(n[2])}<mo stretchy="{"true" if n[1] == "→" else "false"}" class="ac">{n[1]}</mo></mover>'
    if k == "fence": return "<mrow>" + (f'<mo stretchy="true" lspace="0" rspace="0">{_e(n[1])}</mo>' if n[1] else "") + _mr(n[2]) + (f'<mo stretchy="true" lspace="0" rspace="0">{_e(n[3])}</mo>' if n[3] else "") + "</mrow>"
    if k == "nuc": return f'<mmultiscripts><mi mathvariant="normal">{_e(n[3])}</mi><mprescripts/><mn>{n[2]}</mn><mn>{n[1]}</mn></mmultiscripts>'
    if k in ("cases", "matrix"):
        t = "".join("<mtr>" + "".join(f'<mtd style="text-align:left;padding:.12em .3em .12em 0">{_mr(c)}</mtd>' for c in r) + "</mtr>" for r in n[1])
        return ('<mrow><mo stretchy="true" lspace="0" rspace=".1em">{</mo>' if k == "cases" else "<mrow>") + f'<mtable displaystyle="true">{t}</mtable></mrow>'
    return ""


def _mu(U):
    o = ""; j = 0
    while j < len(U):
        if j + 1 < len(U) and U[j + 1][1]:
            h, l = U[j][0][:-1], U[j][0][-1:]; m = re.search(r"[A-Za-zΩμ℃]+$", U[j][0]); l = m[0] if m else l; h = U[j][0][:-len(l)]
            o += (f"<mtext>{_e(h)}</mtext>" if h else "") + f"<msup><mtext>{_e(l)}</mtext><mn>{U[j + 1][0]}</mn></msup>"; j += 2
        else: o += f"<mtext>{_e(U[j][0])}</mtext>"; j += 1
    return o


CSS = """math{font-family:"STIX Two Math","STIX Math","Cambria Math",math;font-size:1em}math *{math-style:normal}
math mi,math mn,math mtext{font-family:"Times New Roman","Songti SC",SimSun}math mi.v{font-style:italic}math mo.ac{font-size:.7em}math mo.ov{font-size:.9em}
.op1{margin:0 .22em}.ts{display:inline-block;width:.16em}"""


# ------------------------------------------------------------------ Word 公式（OMML）
MNS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
WNS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def to_omml(R, half=24):
    """返回 <m:oMath> 元素；half 为半磅字号。"""
    from lxml import etree
    M, W = "{%s}" % MNS, "{%s}" % WNS
    def E(tag, *kids, **at):
        e = etree.Element(M + tag, nsmap={"m": MNS, "w": WNS}); [e.set(M + k, str(v)) for k, v in at.items()]; [e.append(x) for x in kids if x is not None]; return e
    def r(t, it=False, bo=False, cn=False, math=False):
        e = E("r"); p = E("rPr")
        if not math: p.append(E("nor"))
        e.append(p); q = etree.SubElement(e, W + "rPr"); f = etree.SubElement(q, W + "rFonts"); fn = "Cambria Math" if math else "Times New Roman"
        [f.set(W + k, fn) for k in ("ascii", "hAnsi", "cs")]; f.set(W + "eastAsia", "宋体")
        if bo: etree.SubElement(q, W + "b")
        if it: etree.SubElement(q, W + "i")
        for k in ("sz", "szCs"): etree.SubElement(q, W + k).set(W + "val", str(half))
        x = etree.SubElement(e, M + "t"); x.text = t; x.set("{http://www.w3.org/XML/1998/namespace}space", "preserve"); return e
    def ctrl(): c = E("ctrlPr"); q = etree.SubElement(c, W + "rPr"); f = etree.SubElement(q, W + "rFonts"); [f.set(W + k, "Cambria Math") for k in ("ascii", "hAnsi")]; [etree.SubElement(q, W + k).set(W + "val", str(half)) for k in ("sz", "szCs")]; return c
    def box(tag, R, big=False):
        e = E(tag)
        if big: e.append(E("argPr", E("argSz", val=1)))
        [e.append(x) for x in seq(R)]; return e
    def seq(R):
        out = []
        for j, n in enumerate(R):
            k = n[0]; un = j == 0 or R[j - 1][0] == "op"
            if k == "i": out.append(r(n[1], it=True))
            elif k == "b": out.append(r(n[1], it=True, bo=True))
            elif k in ("n", "num", "sp"): out.append(r(n[1]))
            elif k == "fn": out.append(r(n[1] + "\u2009"))
            elif k == "op": out.append(r(n[1] if un or not _spaced(n) else f"\u2009{n[1]}\u2009"))
            elif k == "unit":
                out.append(r("\u2009"))
                U = n[1]; i = 0
                while i < len(U):
                    if i + 1 < len(U) and U[i + 1][1]: out.append(E("sSup", E("sSupPr", ctrl()), E("e", r(U[i][0])), E("sup", r(U[i + 1][0])))); i += 2
                    else: out.append(r(U[i][0])); i += 1
            elif k == "grp": out += seq(n[1])
            elif k == "scr":
                if n[2] and n[3]: out.append(E("sSubSup", E("sSubSupPr", ctrl()), box("e", [n[1]]), box("sub", n[2]), box("sup", n[3])))
                elif n[2]: out.append(E("sSub", E("sSubPr", ctrl()), box("e", [n[1]]), box("sub", n[2])))
                else: out.append(E("sSup", E("sSupPr", ctrl()), box("e", [n[1]]), box("sup", n[3])))
            elif k == "frac": out.append(E("f", E("fPr", E("type", val="bar"), ctrl()), box("num", n[1], True), box("den", n[2], True)))
            elif k == "sqrt": out.append(E("rad", E("radPr", *([E("degHide", val=1)] if not n[2] else []), ctrl()), box("deg", n[2] or []), box("e", n[1])))
            elif k == "acc":
                if n[1] == "¯": out.append(E("bar", E("barPr", E("pos", val="top"), ctrl()), box("e", n[2])))
                elif n[1] == "_": out.append(E("bar", E("barPr", E("pos", val="bot"), ctrl()), box("e", n[2])))
                else: out.append(E("acc", E("accPr", E("chr", val={"→": "\u20d7", "^": "\u0302", "~": "\u0303", "˙": "\u0307", "¨": "\u0308"}[n[1]]), ctrl()), box("e", n[2])))
            elif k == "fence": out.append(E("d", E("dPr", E("begChr", val=n[1]), E("endChr", val=n[3]), ctrl()), box("e", n[2])))
            elif k == "nuc": out.append(E("sPre", E("sPrePr", ctrl()), E("sub", r(n[2])), E("sup", r(n[1])), E("e", r(n[3]))))
            elif k in ("cases", "matrix"):
                rows = n[1]; c = max(map(len, rows))
                if c == 1: inner = E("eqArr", E("eqArrPr", ctrl()), *[box("e", x[0]) for x in rows])
                else: inner = E("m", E("mPr", E("mcs", E("mc", E("mcPr", E("count", val=c), E("mcJc", val="left")))), ctrl()), *[E("mr", *[box("e", x[i] if i < len(x) else []) for i in range(c)]) for x in rows])
                out.append(E("d", E("dPr", E("begChr", val="{"), E("endChr", val=""), ctrl()), E("e", inner)) if k == "cases" else inner)
        return out
    return E("oMath", *seq(R))


# ------------------------------------------------------------------ 普通文字里的上下标：10^-5、m/s^2、x_{甲}
UP = re.compile(r"\^\{([^}]*)\}|\^([-−+]?\d+)|_\{([^}]*)\}")


def marks(s):
    """$ 之外的文字 → [(文本, 级别)]，级别 0/1/-1。"""
    out, i = [], 0
    for m in UP.finditer(s):
        if m.start() > i: out.append((s[i:m.start()], 0))
        v = m[1] if m[1] is not None else m[2]
        out.append((v.replace("-", "−"), 1) if v is not None else (m[3], -1)); i = m.end()
    if i < len(s): out.append((s[i:], 0))
    return out


DOLLAR = re.compile(r"(?<!\\)\$((?:\\.|[^$\\])+)\$")


def cut(s):
    """把一行文字切成 [("t", 普通文字) 或 ("m", 公式)]。"""
    out, i = [], 0
    for m in DOLLAR.finditer(s):
        if m.start() > i: out.append(("t", s[i:m.start()].replace("\\$", "$")))
        out.append(("m", parse(m[1]))); i = m.end()
    if i < len(s): out.append(("t", s[i:].replace("\\$", "$")))
    return out


if __name__ == "__main__":
    for a in sys.argv[1:] or [__doc__]:
        if a is __doc__: print(a); break
        for k, v in cut(a if "$" in a else f"${a}$"): print(k, v, "\n  文本：", text(v) if k == "m" else v, "\n  简单式：", simple(v) if k == "m" else "—")
