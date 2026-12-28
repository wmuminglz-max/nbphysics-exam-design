#!/usr/bin/env python3
"""整卷机检：把规范性、一致性问题先交给脚本，人的精力留给科学性与思维价值。
  python lint_paper.py 试卷.md|.docx|.pdf [--key 答案.md] [--total 100]
最好对源文件 .md 查一次（公式写法、字体最准），再对生成的 PDF 查一次（图与设问是否同页）。
检查：题号连续、选项齐全与长度均衡、答案分布、多选题正确项个数、分值合计；物理量是否写进 $…$、单位写法；
  核素电荷数、教材用语、绝对化说法、g 的取值是否前后一致；图题与设问对应；卷面字数与题量对照真卷。
结果分“应改 / 请核”两级；脚本看不懂图，也判断不了物理过程是否成立。"""
import argparse, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from readdoc import read

OPT = re.compile(r"(?:^|[\s　\]])([A-D])\s*[．.、]\s*")
QN = re.compile(r"^\s*(?:\[图[^\]]*\]\s*)*(\d{1,2})\s*(?:[．、]|\.(?!\d))\s*(\S.*)")
UNITS = [(r"\d\s*(?:Km|KM)(?![A-Za-z])", "千米写 km"), (r"\d\s*(?:Kg|KG|㎏)(?![A-Za-z])", "千克写 kg"), (r"\d\s*(?:HZ|hz)(?![A-Za-z])", "赫兹写 Hz"), (r"\d\s*(?:KHz|KHZ)(?![A-Za-z])", "千赫写 kHz"), (r"\d\s*(?:KW|Kw|kw)(?![A-Za-z])", "千瓦写 kW"), (r"\d\s*(?:KV|Kv|kv)(?![A-Za-z])", "千伏写 kV"), (r"\d\s*(?:ev|EV|Ev)(?![A-Za-z])", "电子伏写 eV"), (r"\d\s*(?:Mev|MEV|mev)(?![A-Za-z])", "兆电子伏写 MeV"), (r"\d\s*(?:KJ|Kj|kj)(?![A-Za-z])", "千焦写 kJ"), (r"\d\s*(?:KPa|Kpa|kpa|pa)(?![A-Za-z])", "压强单位写 kPa、Pa"),
         (r"\d\s*(?:ma|MA(?!X))(?![A-Za-z])", "毫安写 mA（MA 是兆安）"), (r"(?:m/s|cm/s|km/s)2(?!\d)|m/s²", "加速度单位写 m/s^2（真正的上标），不用 Unicode 字符"), (r"\d\s*(?:米/秒|千克|牛顿|焦耳)(?![·a-z])", "数字后的单位用字母符号"), (r"\d\s*(?:Ω\s*•|N\s*•|kg\s*•)", "单位相乘用居中圆点“·”，不用项目符号“•”"), (r"\d\s*°\s*[cC](?![A-Za-z])", "摄氏度写 ℃"), (r"\d\s*[Uu]m(?![A-Za-z])", "微米写 μm"), (r"[₀-₉⁰¹²³⁴-⁹⁺⁻]", "不用 Unicode 上下标字符，改成 $…$ 或 ^ _ 写法")]
TERMS = [("平衡摩擦力", "教材写“补偿阻力”（必修一第四章第 2 节）"), ("砝码盘", "教材写“槽码”（必修一第四章第 2 节）"), ("滑动摩擦系数|滑动摩擦因数|摩擦系数", "教材写“动摩擦因数”"), ("遏止电压|遏止电势差", "教材写“截止电压”（选必三第四章第 2 节）"), ("极限频率|红限", "教材写“截止频率”，也称极限频率（选必三第四章第 2 节），全卷用一个名称"), ("万有引力恒量|万有引力常量|引力恒量", "教材写“引力常量”"), ("静电力恒量", "教材写“静电力常量”"), ("普朗克恒量", "教材写“普朗克常量”"), ("路端电压差", "写“路端电压”"), ("洛仑兹", "写“洛伦兹”"), ("气缸", "教材写“汽缸”")]


def math_of(l): return re.findall(r"\$([^$]+)\$", l)
def outside(l): return re.sub(r"\$[^$]*\$|!\[[^\]]*\]\([^)]*\)(?:\{[^}]*\})?|\[图[^\]]*\]|<[^>]+>", "　", l)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("paper"); ap.add_argument("--key"); ap.add_argument("--total", type=float); o = ap.parse_args()
    T = read(o.paper); md = o.paper.lower().endswith((".md", ".txt")); pdf = o.paper.lower().endswith(".pdf"); K0 = read(o.key) if o.key else ""
    if md: teach = "\n".join(re.findall(r"(?ms)^%t\{(.*?)^%t\}", T) + re.findall(r"(?m)^%t (.*)$", T)); body = re.sub(r"(?ms)^%t\{.*?^%t\}|^%t .*?$", "", T); body = re.sub(r"\[\[(.*?)(?:\|\|\d+)?\]\]", "▲", body); K = K0 + "\n" + teach
    else: body, K = T, K0
    c = re.search(r"(?m)^\s*#*\s*(?:[一二三四五六七]\s*、)?\s*(?:参考答案|标准答案|答案与解析|答案及)[^\n]*$", body)
    if c: K, body = K + "\n" + body[c.end():], body[:c.start()]      # 题面与答案在同一文件里
    L = body.split("\n"); must, ask = [], []
    Q, cur, exp, held = {}, None, 1, None
    head = next((i for i, l in enumerate(L, 1) if re.match(r"\s*(?:#+\s*)?(?:选择题部分|一\s*、)", l)), 0)      # 考生注意里的“1. 2. 3.”不是题号
    # 从整卷摘出的单题保留原题号，避免把第16题误报为缺前15题。
    ids=[int(m[1]) for l in L[head:] if (m:=QN.match(l)) and 1<=int(m[1])<=30]
    if len(ids)==1 and not re.search(r"共\s*\d+\s*小题",body): exp=ids[0]
    for i, l in enumerate(L, 1):
        m = QN.match(l) if i > head else None
        if m and exp <= int(m.group(1)) <= (30 if md else exp + 2) and not re.match(r"\s*%", l):
            if int(m.group(1)) != exp: ask.append(f"第{i}行：题号从 {exp - 1} 跳到 {m.group(1)}")
            cur = int(m.group(1)); exp = cur + 1; Q[cur] = [i, l]
        elif l.startswith(":::") and "![" in l and i < len(L) and QN.match(L[i]): held = l      # 图文并排块写在题号之前，图归下一题
        elif cur: Q[cur].append(l)
        if m and cur and held: Q[cur].append(held); held = None
    print(f"识别题目 {len(Q)} 道" + ((f"（第{min(Q)}题）" if len(Q)==1 else f"（{min(Q)}–{max(Q)}）") if Q else "")); must += [] if Q else ["没有识别到“1. ”形式的题号"]
    sec = {}; tag = ""
    for l in L:
        m = re.search(r"选择题\s*(Ⅰ|Ⅱ|II|I)(?![A-Za-z])[^\n]*?共\s*(\d+)\s*小?题[^\n]*?每小题\s*(\d+)\s*分", l)
        if m: sec["Ⅱ" if m.group(1) in ("Ⅱ", "II") else "Ⅰ"] = (int(m.group(2)), int(m.group(3)))
    n1, n2 = sec.get("Ⅰ", (0, 0))[0], sec.get("Ⅱ", (0, 0))[0]; choice = {}
    for q, (ln, *b) in Q.items():
        t = "\n".join(b); found = OPT.findall(t)
        if len(set(found)) < 3 or "▲" in t and not {"A", "B", "C", "D"} <= set(found): continue
        if n1 and q > n1 + n2: continue
        choice[q] = t; miss = [x for x in "ABCD" if x not in found]
        if miss: must.append(f"第{q}题缺少选项 {''.join(miss)}（或选项标号格式不统一）")
        P = OPT.split(t); D = {}
        for a, c in zip(P[1::2], P[2::2]): D.setdefault(a, c.strip().split("\n")[0])
        n = {k: len(re.sub(r"\\[a-z]+|[_^{}\s$\\]", "", v)) for k, v in D.items() if "![" not in v and "[图" not in v}
        if len(n) == 4 and max(n.values()) > 26 and max(n.values()) > 2.2 * sorted(n.values())[-2]: ask.append(f"第{q}题选项 {max(n, key=n.get)} 明显长于其他（{max(n.values())} 字），课标要求选项长度大体一致")
        stem = re.split(r"(?:^|\s)A\s*[．.、]", t)[0]
        if re.search(r"（\s*[　\s]*）\s*$", stem.strip()): ask.append(f"第{q}题题干末尾留了（　　）：浙江真卷不留，全卷统一即可")
        if re.search(r"(?:不正确|错误|不可能|不符合)的?(?:是|有)", stem) and not re.search(r"<em>", stem): ask.append(f"第{q}题为否定式设问，“不”“错误”要加着重号" + (" <em>" if md else "，请看版面确认"))
    if n1 and len(Q) >= n1 and any(q not in choice for q in range(1, n1 + n2 + 1)): must.append("以下选择题没有识别出四个选项：" + "、".join(str(q) for q in range(1, n1 + n2 + 1) if q not in choice))
    # 物理量、单位
    for i, l in enumerate(L, 1):
        x = outside(l)
        if re.match(r"\s*(%|#|\||---)", l) and not l.lstrip().startswith("|"): continue
        if md:
            for m in re.finditer(r"\\[A-Za-z]+\{[^}]*\}?|(?<![A-Za-z])\\(?:times|cdot|pi|Delta|theta|mu|Omega|circ)\b", x): must.append(f"第{i}行 “{m.group()}”写在 $…$ 外，会原样印出：两端加 $")
        for p, msg in UNITS:
            for m in re.finditer(p, l): must.append(f"第{i}行 “{l[max(0, m.start() - 8):m.end() + 6].strip()}”：{msg}")
        if md:
            for m in re.finditer(r"(?<![A-Za-z./\\_^{\d])([a-zA-Z])(?=\s*(?:=|＝|>|<|≥|≤))|(?<=[为以力度量点棒线端板块球将使当设到由过沿])\s?([a-zABCDEFGHLMNOPQRSUVWI])(?=[、，。的和与点处时端做从在到向以])", x):
                c = m.group(1) or m.group(2); ask.append(f"第{i}行 “{x[max(0, m.start() - 6):m.end() + 6].strip()}”：{c} 若是物理量或点的名称，写进 $…$ 才是斜体")
            for f in math_of(l):
                for m in re.finditer(r"(\d)\s*(m/s|kg|cm|mm|km|N|J|W|V|A|T|K|Pa|Hz|eV|s|m)(?![A-Za-z_{}^*'\\])", re.sub(r"\\u\{[^}]*\}|\\(?:mathrm|text)\{[^}]*\}|_\w", "", f)): ask.append(f"第{i}行 公式 “{f[:30]}”：数字后的 {m.group(2)} 若是单位，要写成 \\u{{{m.group(2)}}}，否则会排成斜体")
        for p, msg in TERMS:
            m = re.search(p, l)
            if m and msg: ask.append(f"第{i}行 “{m.group()}”：{msg}")
    absx = r"只有[^。；\n]{2,40}?才(?:能|会|可以)|必然|必定|绝对(?!温度|误差|值|零度|折射率|湿度)|永远|任何(?:情况|条件)下"
    stems = "\n".join(l for l in L if not re.match(r"\s*[A-D]\s*[．.、]", l))
    for w, t in (("题面", stems), ("答案与解析", K)):
        for m in list(re.finditer(absx, t))[:5]: ask.append(f"{w}有绝对化说法“{t[max(0, m.start() - 6):m.end() + 8].strip()}”：确认没有反例，或补上成立条件".replace("\n", " "))
    g = {x for x in re.findall(r"(?:g\$?\s*(?:取|=)\s*\$?|重力加速度[^，。\n]{0,10}?(?:取|=|为)\s*\$?)\s*(\d+(?:\.\d+)?)", body + K) if 9.5 <= float(x) <= 10.2}
    if len(g) > 1: ask.append(f"重力加速度出现 {'、'.join(sorted(g))} 几种取值：实验题测 g 除外，全卷应统一")
    if len(Q) >= 15 and not g: must.append("全卷没有交代重力加速度取值")
    if re.search(r"最大静摩擦", K) and "最大静摩擦" not in body: must.append("解析用到最大静摩擦力，题面没有说明")
    from physcheck import reactions
    must += reactions(T + "\n" + K0)[1]
    if "▲" in body and re.search(r"_{4,}", body): ask.append("填空处同时使用了 ▲ 与下划线长空，请统一")
    # 分值
    big = []
    for q, (ln, *b) in Q.items():
        if q in choice: continue
        m = re.search(r"[（(](?:本题)?\s*(?:[^（）()]{0,8}?共)?\s*(\d{1,2})\s*分\s*[）)]", b[0]); big.append((q, int(m.group(1)) if m else None))
        sub = [float(x) for x in re.findall(r"(?m)^\s*(?:Ⅰ|Ⅱ|Ⅲ|I{1,3})\s*[．.、]?\s*[（(]\s*(\d{1,2})\s*分", "\n".join(b))]
        each = [float(x) for x in re.findall(r"(?m)^\s*[（(]\d[）)](?:[^\n]*[^\n\d])?[（(]\s*(\d{1,2})\s*分\s*[）)]\s*$", re.split(r"【(?:答案|解析)", "\n".join(b))[0])]
        if m and not sub and len(each) > 1 and sum(each) != int(m.group(1)): must.append(f"第{q}题各问 {'+'.join(f'{x:g}' for x in each)} 之和是 {sum(each):g} 分，题目标的是 {m.group(1)} 分")
        if m and sub and sum(sub) != int(m.group(1)): must.append(f"第{q}题各部分 {'+'.join(f'{x:g}' for x in sub)} 与总分 {m.group(1)} 不符")
    if big and all(v for _, v in big) and sec:
        c = sum(a * b for a, b in sec.values()); s = c + sum(v for _, v in big); tot = o.total or (100 if len(Q) >= 15 else s); print(f"分值：选择题 {c} + 大题 {[v for _, v in big]} = {s}")
        if s != tot: must.append(f"分值合计 {s} ≠ {tot:g}")
    elif any(v is None for _, v in big): ask.append("没有写分值的大题：" + "、".join(f"第{q}题" for q, v in big if v is None))
    cnt = lambda x: len(re.sub(r"\\(?:frac|mathrm|text|u|sqrt|times|nuc|left|right)|[\s_^{}|$%#<>/\\]|!\[[^\]]*\]\([^)]*\)|\[图[^\]]*\]", "", x)); figs = len(re.findall(r"!\[|\[图", body))
    if len(Q) >= 15:
        print(f"卷面画像：约 {cnt(body)} 字，图 {figs} 幅（参照 2026 年 6 月浙江卷：18 题 8 页，约 5000 字，图 30 幅左右）")
        if cnt(body) > 6200: ask.append("全卷字数明显多于真卷：压缩题干，把信息移进图，删去不参与作答的背景")
    # 答案
    if K:
        r = re.findall(r"(?m)^\s*\|?\s*答案\s*[|｜](.*)$", K); ans = [x.strip() for y in r for x in re.split(r"[|｜]", y) if re.fullmatch(r"\s*[A-D]{1,4}\s*", x)]
        if not ans: ans = [m.group(2) for m in re.finditer(r"(?m)^\s*(\d{1,2})\s*[．.、]\s*(?:【?答案】?\s*[:：]?\s*)?([A-D]{1,4})(?![A-Za-z])", K)]
        if ans:
            one, multi = [a for a in ans if len(a) == 1], [a for a in ans if len(a) > 1]; c = {x: one.count(x) for x in "ABCD"}; print("答案：" + " ".join(ans) + "；单选分布 " + "，".join(f"{k}×{v}" for k, v in c.items()))
            if len(one) >= 8 and (min(c.values()) == 0 or max(c.values()) > 4): ask.append(f"单选答案分布偏斜：{c}（近四套真卷每个字母出现 1～4 次）")
            m3 = re.search(r"([A-D])\1{3,}", "".join(one)); m3 and ask.append(f"连续 {len(m3.group())} 题答案同为 {m3.group(1)}")
            if n2 and len(ans) == n1 + n2:
                for q, a in enumerate(ans, 1):
                    if q <= n1 and len(a) > 1: must.append(f"第{q}题是单选，答案写成 {a}")
                    if q > n1 and len(a) != 2: ask.append(f"第{q}题答案 {a}：近四套浙江卷多选题都是两个正确选项")
            if choice and len(ans) != len(choice): ask.append(f"答案 {len(ans)} 个，识别到选择题 {len(choice)} 道，请核对")
    # 图题与引用
    caps = set(re.sub(r"\s", "", c) for c in re.findall(r"!\[([^\]]+)\]", body)); txt = re.sub(r"\s", "", outside(body))
    for q, (ln, *b) in Q.items():
        t = "\n".join(b); has = re.search(r"!\[|\[图", t); say = re.search(r"如图|图[甲乙丙丁\d]|图中|图像|示意图|由图", outside(t))
        if md and has and not say: must.append(f"第{q}题有图，文字里没有一处提到图")
        if not pdf and say and not has and re.search(r"如图|图[甲乙丙\d]", outside(t)): must.append(f"第{q}题提到图，却没有插图")
        num = {int(x) for x in re.findall(r"第\s*(\d+)\s*题图", "".join(re.findall(r"!\[([^\]]*)\]", t)))}
        if num - {q}: must.append(f"第{q}题的图题写成了第 {'、'.join(map(str, num - {q}))} 题图")
    if pdf:
        pages = re.split(r"\n=== 第\d+页 ===\n", T)[1:]; cap, start = {}, {}
        for i, p in enumerate(pages, 1):
            for l in p.split("\n"):
                t = re.sub(r"\s", "", l); c = re.match(r"^第(\d+)(?:[—-][ⅠⅡI]+)?题图\w?$", t); q = re.match(r"^(\d{1,2})[．.](?!\d)", t)
                if c: cap.setdefault(int(c.group(1)), set()).add(i)
                if q: start.setdefault(int(q.group(1)), i)
        for q, s in cap.items():
            a, b = start.get(q), start.get(q + 1, len(pages))
            if a and not any(a <= i <= b for i in s) or a and min(s) > a and b == a: ask.append(f"第{q}题从第 {a} 页开始，图在第 {'、'.join(map(str, sorted(s)))} 页，请调整分页")
    if o.paper.lower().endswith(".docx"): ask += fonts(o.paper)
    for t, X in (("应改", must), ("请核", ask)):
        X = list(dict.fromkeys(X)); print(f"\n【{t}】{len(X)} 条"); [print(" -", x) for x in X[:60]]; len(X) > 60 and print(f"   另有 {len(X) - 60} 条")


def fonts(path):
    """逐段查西文字体。"""
    import zipfile, xml.etree.ElementTree as ET
    from collections import Counter
    W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"; bad, ex = Counter(), {}
    with zipfile.ZipFile(path) as z:
        st = ET.fromstring(z.read("word/styles.xml")); g = st.find(f"{W}docDefaults/{W}rPrDefault/{W}rPr/{W}rFonts"); base = g.get(W + "ascii") if g is not None else None
        for y in st.iter(W + "style"):
            if y.get(W + "default") == "1" and y.get(W + "type") == "paragraph": f = y.find(f"{W}rPr/{W}rFonts"); base = (f.get(W + "ascii") if f is not None else None) or base
        for r in ET.fromstring(z.read("word/document.xml")).iter(W + "r"):
            t = "".join(x.text or "" for x in r.iter(W + "t")); f = r.find(f"{W}rPr/{W}rFonts"); a = (f.get(W + "ascii") if f is not None else None) or base
            if re.search(r"[A-Za-z0-9]", t) and a and a not in ("Times New Roman", "Cambria Math"): bad[a] += len(t); ex.setdefault(a, t.strip()[:18])
    return [f"西文字体不是 Times New Roman：{a} 约 {n} 个字符，如 “{ex[a]}”" for a, n in bad.most_common(4)]


if __name__ == "__main__": main()
