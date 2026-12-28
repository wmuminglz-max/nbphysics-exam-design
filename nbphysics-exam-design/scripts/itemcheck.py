#!/usr/bin/env python3
"""单题机检：把一道题里容易出错的“账”先算清楚。
  python itemcheck.py 题.md [--key 答案.md] [--type 15|16|17|18|实验|选Ⅰ|选Ⅱ]
  python itemcheck.py 试卷.md --no 16 --type 16      # 从整卷源文件里取一道题
检查：各问分值与总分、采分点之和；答案里每一个能算的算式；题给条件有没有用上、答案里有没有冒出题面没给的量；
  g 的取值有没有交代；设问动词有没有答案形状；图有没有用上；核反应方程守恒；首问是否只是代公式；选项个数与长度。
支持 .md / .docx / .pdf。结果分“应改 / 请核”两级。物理对错仍要人工判断。"""
import argparse, ast, math, operator, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from readdoc import read

SPEC = {"15": ("热学综合", (8, 8), (4, 6)), "16": ("第16题综合", (11, 11), (3, 5)), "17": ("第17题综合", (12, 12), (3, 5)), "18": ("第18题综合", (13, 13), (3, 5)), "实验": ("实验题", (14, 14), (6, 10))}
VAGUE = {"谈谈": "无法统一给分", "你的看法": "无法统一给分", "有什么启示": "无法统一给分", "简要论述": "改成“说明理由”，并限定角度", "分析一下": "改成“说明……的原因”", "并说明判断依据": "与“说明理由”重复，只留一个", "校验": "没有答案形状，改成判断或计算"}
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow, ast.USub: operator.neg, ast.UAdd: operator.pos}


def plain(t):
    t = re.sub(r"<sup>(.*?)</sup>", r"^{\1}", t); t = re.sub(r"<sub>(.*?)</sub>", r"_{\1}", t); return re.sub(r"</?(?:b|i|em|u|k|strong)>|\*\*", "", t).replace("&nbsp;", " ")


# ---------- 算式 ----------
def _brace(s, i):
    """s[i] 为 { 时返回配对的 } 之后的位置"""
    d = 0
    for j in range(i, len(s)):
        d += (s[j] == "{") - (s[j] == "}")
        if d == 0: return j + 1
    return len(s)


def clean(s):
    """$…$ 写法 → 可计算的算式；去掉单位。"""
    s = re.sub(r"\\u\{[^{}]*\}|\\(?:mathrm|text|unit)\{(?!sin|cos|tan|ln)[^{}]*\}(?:\s*\^\{?-?\d\}?)?", " ", s); s = s.replace(r"\dfrac", r"\frac").replace(r"\left", "").replace(r"\right", "")
    for _ in range(12):
        m = re.search(r"\\frac", s)
        if not m: break
        i = m.end()
        def arg(i):
            while i < len(s) and s[i] == " ": i += 1
            if i < len(s) and s[i] == "{": j = _brace(s, i); return s[i + 1:j - 1], j
            return s[i:i + 1], i + 1
        a, i = arg(i); b, i = arg(i); s = s[:m.start()] + f"(({a})/({b}))" + s[i:]
    for _ in range(6):
        m = re.search(r"\\sqrt\s*\{", s)
        if not m: break
        j = _brace(s, m.end() - 1); s = s[:m.start()] + f"(({s[m.end():j - 1]})**0.5)" + s[j:]
    s = s.replace("−", "-").replace("×", "*").replace(r"\times", "*").replace(r"\cdot", "*").replace("·", "*").replace("÷", "/").replace(r"\div", "/").replace("（", "(").replace("）", ")").replace("＋", "+").replace(r"\pi", "PI").replace("π", "PI")
    s = re.sub(r"\\?(sin|cos|tan)\s*(\d+(?:\.\d+)?)\s*(?:\^?\\circ|°|\^\{\\circ\})", lambda m: f"({getattr(math, m[1])(math.radians(float(m[2]))):.10f})", s); s = re.sub(r"\^\{([^{}]*)\}", r"**(\1)", s).replace("^", "**"); s = re.sub(r"(\d(?:\.\d+)?)\s*\*\s*10\s*\*\*\(?(-?\d+)\)?", r"\1e\2", s); s = re.sub(r"(?<![\d.e])10\s*\*\*\(?(-?\d+)\)?", r"1e\1", s)
    s = re.sub(r"\\%|%", "*0.01", s); s = re.sub(r"(?<=[\d)])\s*(?:m|s|kg|N|J|W|V|A|C|T|K|Pa|Hz|eV|cm|mm|nm|MeV|Ω|rad)(?:\s*[/*]\s*(?:m|s|kg|K|C))*(?:\*\*\(?-?\d\)?)?(?![A-Za-z(])", "", s); return re.sub(r"\)\s*\(|(?<=\d)\s*\((?=\d)", lambda m: ")*(" if m[0][0] == ")" else "*(", s).replace("PI", "(3.14159265358979)")


def value(e):
    def go(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)): return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in OPS:
            a, b = go(n.left), go(n.right)
            if type(n.op) is ast.Pow and abs(b) > 30: raise ValueError
            return OPS[type(n.op)](a, b)
        if isinstance(n, ast.UnaryOp) and type(n.op) in OPS: return OPS[type(n.op)](go(n.operand))
        raise ValueError
    return go(ast.parse(e.strip(), mode="eval").body)


def sums(text):
    """→ [(原文, 算得, 写的, 相差几个末位)]：等号一侧是纯数字算式、另一侧是数字时核算。"""
    out = []
    for line in plain(text).split("\n"):
        if line.lstrip().startswith("|"): continue
        for seg in re.findall(r"\$([^$]+)\$", line) + re.split(r"[，,；;。：:、\u4e00-\u9fff]|\$[^$]*\$", line):
            P = [p.strip() for p in re.split(r"≈|\\approx|(?<![<>])=|＝", clean(seg))]
            for a, b in zip(P, P[1:]):
                m = re.match(r"\(*(-?\d+(?:\.\d+)?(?:e-?\d+)?)\)*(\*0\.01)?\s*(?:$|\(|[\u4e00-\u9fff])", b)
                if not m or not re.fullmatch(r"[\d.e+\-*/() ]+", a) or not re.search(r"\d\s*\)*\s*(?:[-+*/]|\*\*)\s*\(*\d", re.sub(r"e-?\d+", "", a)): continue
                try: v = value(a)
                except Exception: continue
                if isinstance(v, complex) or not v: continue
                w = float(m.group(1)); q = re.match(r"-?(\d+)(?:\.(\d+))?(?:e(-?\d+))?", m.group(1)); h = .5 * 10 ** (-len(q.group(2) or "") + int(q.group(3) or 0)); k = .01 if m.group(2) else 1
                if any(w and abs(v / (w * k) / 10 ** e - 1) < .006 for e in (-9, -6, -3, -2, 2, 3, 6, 9)): continue          # 单位换算
                d = abs(v - w * k) / (2 * h * k)
                if d > .52 and abs(v / (w * k or 1) - 1) > .003: out.append((re.sub(r"\s+", " ", seg.strip()), v / k, m.group(1), d))
    return out


# ---------- 分值 ----------
def split(text):
    """→ (题面, 答案与细则, 其余解析)。题面与答案写在同一份源文件时，%t{ … %t} 里的就是答案。"""
    if "%t" in text:
        T = re.findall(r"(?ms)^%t\{(.*?)^%t\}", text) + re.findall(r"(?m)^%t (.*)$", text); q = re.sub(r"(?ms)^%t\{.*?^%t\}|^%[ts] .*?$|^%s\{.*?^%s\}", "", text); k = "\n".join(T)
        c = re.search(r"(?m)^【(?:另解|不给分|连带|检验|命题)", k); a, b = (k[:c.start()], k[c.start():]) if c else (k, "")
        return q, re.sub(r"(?m)^【[^】]*】[ 　]*", "", a) + "\n" + "\n".join(re.findall(r"\[\[(.+?)(?:\|\|\d+)?\]\]", q)), b
    m = re.search(r"(?m)^#*\s*(?:[一二三四五六]、)?\s*(?:【?参考答案|答案与|答案及|标准答案|【答案】)[^\n]*$", text)
    if not m: return text, "", ""
    k = re.sub(r"^#*\s*【[^】]*】", "", m.group()) * m.group().lstrip("# ").startswith("【") + text[m.end():]; n = re.search(r"(?m)^#{0,3}\s*(?:[一二三四五六]、)?\s*(?:解析|命题档案|命题意图)[^\n]*$", k); return text[:m.start()], k[:n.start()] if n else k, k[n.start():] if n else ""


SUB = re.compile(r"(?m)^\s*#*\s*[（(]\s*(\d{1,2})\s*[）)]")
def parts(t):
    M = list(SUB.finditer(t)); out = {}
    for i, m in enumerate(M):
        n = int(m.group(1))
        if n in out or n != len(out) + 1: continue
        out[n] = t[m.start():next((x.start() for x in M[i + 1:] if int(x.group(1)) == n + 1), len(t))]
    return out


def scores(t): return [float(x) for x in re.findall(r"[（(]\s*(\d+(?:\.\d)?)\s*分\s*[）)]", t)]
SYM = re.compile(r"(?<![\\A-Za-z])((?:\\Delta\s*)?(?:\\[a-z]+|[A-Za-z])(?:_(?:\{[^{}]*\}|\w))?'*)")
SKIP = {"\\times", "\\cdot", "\\frac", "\\sqrt", "\\approx", "\\le", "\\ge", "\\u", "\\mathrm", "\\text", "\\sin", "\\cos", "\\tan", "\\pi", "\\circ", "\\left", "\\right", "\\vec", "\\bar", "\\to", "\\pm", "\\nuc", "\\ln", "\\degree", "\\begin", "\\end", "\\ne", "\\ll", "\\gg", "\\infty", "\\propto", "\\quad"}
def canon(s): return re.sub(r"[\s{}']|\\mathrm|\\text", "", s)
def symbols(t):
    out = set()
    for f in re.findall(r"\$([^$]+)\$", t):
        f = re.sub(r"\\u\{[^{}]*\}|\\nuc(?:\{[^{}]*\}){3}|\\(?:begin|end)\{\w+\}", " ", f); f = re.sub(r"_\{?\\(?:mathrm|text)\{([^{}]*)\}\}?", r"_{\1}", f)
        out |= {canon(x) for x in SYM.findall(f) if x not in SKIP}
    return out - {"", "e"}


def givens(q):
    """题面给出数值的量：$m=1\\u{kg}$ → {m}"""
    out = {}
    for f in re.findall(r"\$([^$]+)\$", q):
        for m in re.finditer(r"((?:\\Delta\s*)?(?:\\[a-z]+|[A-Za-z])(?:_(?:\{(?:[^{}]|\{[^{}]*\})*\}|\\(?:mathrm|text)\{[^{}]*\}|\w))?'*(?:\s*=\s*(?:\\[a-z]+|[A-Za-z])(?:_(?:\{(?:[^{}]|\{[^{}]*\})*\}|\\(?:mathrm|text)\{[^{}]*\}|\w))?)*)\s*=\s*(-?[\d.]+[^=,，$]*)", f):
            for s in m.group(1).split("="): out[canon(re.sub(r"_\{?\\(?:mathrm|text)\{([^{}]*)\}\}?", r"_{\1}", s))] = m.group(2).strip()
    for s, v in re.findall(r"\$([^$=]{1,24})\$\s*[=＝取为]\s*(-?\d[\d.]*(?:×10\^-?\d+)?\s*[A-Za-zΩμ℃°%][\w/·^\-]*)", q): out.setdefault(canon(s), v.strip())
    return out


def pick(text, no):
    """整卷源文件 → 一道题。题号写在 ::: 图文块里的，连同块首一起取。"""
    L = text.split("\n"); M, inside = [], False
    for i, l in enumerate(L):
        if l.strip() == "%t{": inside = True
        if l.strip() == "%t}": inside = False
        m = re.match(r"(\d{1,2})\s*[．.、]\s*(?!\d)\S", l)
        if m and not inside and (not M or int(m[1]) > M[-1][0]): M.append((int(m[1]), i - 1 if i and L[i - 1].startswith(":::") and "![" in L[i - 1] else i))
    if len(M) < 2 and no is None: return text
    if no is None: sys.exit(f"文件里有 {len(M)} 道题（{'、'.join(str(q) for q, _ in M)}），请用 --no 题号 逐题检查；整卷用 lint_paper.py")
    if no not in dict(M): sys.exit(f"没有找到第 {no} 题，已有：{'、'.join(str(q) for q, _ in M)}")
    k = [q for q, _ in M].index(no); return re.split(r"(?m)^## ", "\n".join(L[M[k][1]:M[k + 1][1] if k + 1 < len(M) else len(L)]))[0]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("item"); ap.add_argument("--key"); ap.add_argument("--type"); ap.add_argument("--no", type=int, help="整卷源文件里的题号"); o = ap.parse_args()
    raw = read(o.item); raw = pick(raw, o.no) if o.item.lower().endswith((".md", ".txt")) else raw; q, k, rest = split(raw)
    if o.key: k = split(read(o.key))[1] or read(o.key)
    q, k, rest = plain(q), plain(k), plain(rest); must, ask = [], []; Q, K = parts(q), parts(k); full = k + "\n" + rest
    head = q[:next(iter(SUB.finditer(q)), re.search(r"\Z", q)).start()]; m = re.search(r"[（(](?:本题)?\s*(\d{1,2})\s*分\s*[）)]", head); total = int(m.group(1)) if m else None; opts = re.findall(r"(?m)(?:^|[\s　])([A-D])\s*[．.、]", q); choice = {"A", "B", "C", "D"} <= set(opts)
    S = {n: sum(scores(t)) for n, t in Q.items() if scores(t)}
    if S and total and len(S) == len(Q) and sum(S.values()) != total: must.append(f"各问分值之和 {sum(S.values()):g} 分，题目标的是 {total} 分")
    allp = 0
    for n, t in K.items():
        t1 = re.sub(r"^\s*#*\s*[（(]\d+[）)]\s*[（(]\s*(?:共|本问)?\s*\d+\s*分\s*[）)]", "", t); L = scores("\n".join(l for l in re.split(r"[\n。；]", t1) if not re.search(r"不给分|不得分|最多得|扣\s*\d|另解|其他解法|也给", l))); allp += sum(L); h = re.match(r"\s*#*\s*[（(]\d+[）)]\s*[（(]\s*(?:共|本问)?\s*(\d+)\s*分", t); want = S.get(n) or (float(h.group(1)) if h else None)
        if want and L and abs(sum(L) - want) > .01: must.append(f"第（{n}）问采分点加起来 {sum(L):g} 分（{'+'.join(f'{x:g}' for x in L)}），这一问是 {want:g} 分")
        if any(x % 1 for x in L): must.append(f"第（{n}）问有非整数采分点，选考按整分给")
    if K and total and allp and not S and allp != total: must.append(f"采分点合计 {allp:g} 分，题目标的是 {total} 分")
    for s, v, w, d in sums(full)[:12]: (must if d > 1.5 else ask).append(f"算式与结果对不上：“{s[:80]}”，按所写数字算得 {v:.4g}，写的是 {w}")
    # 条件是否用上
    G = givens(q)
    if full.strip() and G:
        A = symbols(full); nums = clean(full)
        for s, v in G.items():
            if s in A or s == "g": continue
            n = re.match(r"-?[\d.]+", v); body = q.replace(v, "", 1)
            if not (n and len(n.group()) > 1 and n.group() in nums): ask.append(f"题面给了 {s} = {v}，答案和解析里没有用到：删去，或确认是有意设置的多余条件")
    if re.search(r"(?<![A-Za-z\\])g(?![A-Za-z])", " ".join(re.findall(r"\$([^$]+)\$", full))) and not re.search(r"重力加速度|\bg\s*=|g\$?取", q): ask.append("解析用到 g，题面没有交代取值。整卷“考生注意”已写明 g 取 10 m/s² 时可以不写")
    if re.search(r"\\(?:sin|cos)\s*(?:37|53)", full) and not re.search(r"37|53", q): ask.append("解析用了 37° 或 53°，题面没有给出")
    if re.search(r"等于\s*最大静摩擦|滑动摩擦|\\mu", q) and re.search(r"最大静摩擦", full) and "最大静摩擦" not in q: must.append("解析用到最大静摩擦力，题面没有说明它与滑动摩擦力的关系")
    # 图
    imgs = len(re.findall(r"!\[|\[图", q)); body = "\n".join(Q.values()) if Q else q
    if imgs and not re.search(r"图", re.sub(r"!\[[^\]]*\]\([^)]*\)|\[图[^\]]*\]", "", q)): must.append("有图，题面却没有一处提到图")
    elif imgs and Q and not re.search(r"图|装置|曲线|刻度|示数|读数", re.sub(r"!\[[^\]]*\]\([^)]*\)|\[图[^\]]*\]", "", body)): ask.append("分问里没有出现“图”字，确认至少一问离不开图（图的三道检验见 references/figure-design.md）")
    if not imgs and (Q or not choice): ask.append("没有图：真卷每道大题至少一图")
    # 设问
    for w, why in VAGUE.items():
        if w in q: must.append(f"设问用了“{w}”：{why}")
    for n, t in Q.items():
        c = re.sub(r"!\[[^\]]*\]\([^)]*\)(?:\{[^}]*\})?", "", t)
        if len(re.findall(r"求(?!解)", c)) >= 2 and len(scores(c)) < 2: ask.append(f"第（{n}）问连着求几个量，确认是否需要拆开或写明先后")
    last = max(Q) if Q else None; f1 = K.get(1, "")
    if total and total >= 11 and f1:
        eq = len(re.findall(r"=", re.sub(r"\\u\{[^}]*\}", "", f1)))
        if eq <= 2 and not re.search(r"判断|方向|说明|理由|为什么", Q.get(1, "")): ask.append("综合题第（1）问像是代一个公式就能答。可改成先判断、先读图或先选对象，让第一步就有思考")
    if re.search(r"压轴|难题", head): ask.append("题面标题写了“压轴”或“难题”，学生卷上去掉")
    if last and full.strip() and total and total >= 11 and not re.search(r"讨论|若|范围|条件|可能|不同|比较|评价|设计|方案|是否", "\n".join(Q.values())): ask.append("全题都是顺着算。真卷大题常有一问讨论条件、多解或比较方案")
    # 选择题
    if choice:
        P = re.split(r"(?m)(?:^|[\s　])([A-D])\s*[．.、]\s*", q); L = {}
        for a, c in zip(P[1::2], P[2::2]): L.setdefault(a, len(re.sub(r"\\[a-z]+|[{}$\s_^\\]", "", c.split("\n")[0])))
        if max(L.values()) > 24 and max(L.values()) > 2.2 * sorted(L.values())[-2]: ask.append(f"选项 {max(L, key=L.get)} 明显长于其他（{max(L.values())} 字）")
        a = re.search(r"[A-D]{1,4}(?![A-Za-z])", re.sub(r"\$[^$]*\$", "", k))
        if a and o.type == "选Ⅱ" and len(a.group()) != 2: ask.append(f"多选题答案是 {a.group()}：近四套浙江卷的多选题全是两个正确选项")
        if a and o.type == "选Ⅰ" and len(a.group()) != 1: must.append(f"单选题答案写成了 {a.group()}")
        if full.strip():
            miss = [x for x in "ABCD" if not re.search(rf"(?<![A-Za-z]){x}(?![A-Za-z])", re.sub(r"\$[^$]*\$", "", full.replace(a.group() if a else "\0", "", 1)))]
            if len(miss) >= 1 and rest: ask.append(f"解析里没有逐项说明 {'、'.join(miss)} 项")
    if re.search(r"测得|实验数据", q) and re.search(r"命题设定|设定的|虚拟|模拟数据", rest) and "模拟" not in q: ask.append("题面写“测得”，档案里说明数据是命题设定：数据须由公式加合理误差生成，并在档案里写明生成办法")
    if o.type in SPEC and total:
        nm, (a, b), _ = SPEC[o.type]
        if not a <= total <= b: ask.append(f"{nm}按 2026 年 6 月卷题位参考为 {a if a == b else f'{a}～{b}'} 分，本题 {total} 分")
    # 核反应
    from physcheck import reactions
    n_eq, bad = reactions(raw); must += bad
    blank = len(re.findall(r"▲|\[\[|_{4,}|＿{2,}", q)); print(f"分问 {len(Q)} 个，▲空 {blank} 个，总分 {total or sum(S.values()) or '未标'}；图 {imgs} 幅；题给数据 {len(G)} 个；核反应方程可核 {n_eq} 个")
    if not k.strip(): print("没有识别到答案部分（标题写“参考答案”），算式与条件核对从略")
    for t, X in (("应改", must), ("请核", ask)):
        X = list(dict.fromkeys(X)); print(f"\n【{t}】{len(X)} 条"); [print(" -", x) for x in X]
    print("\n机检之外还要做：按“最省事的路”和“唱反调的路”各重做一遍；关键数值用 physcheck.py 换一种方法再算一次。"); sys.exit(1 if must else 0)


if __name__ == "__main__": main()
