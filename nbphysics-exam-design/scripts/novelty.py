#!/usr/bin/env python3
"""撞题检查：新题与自带样例、案例库、用户旧卷比对，防止照着样例改写。
  python novelty.py 新题.md|.docx|.pdf                 # 与本 Skill 的样例卷、样例专题、案例库比对
  python novelty.py 新题.docx --with 历届试卷/ 去年期末.docx   # 再加用户的旧卷（文件或文件夹）
  python novelty.py 新题.md --only --with 历届试卷/        # 只与用户给的旧卷比对
逐题给出最像的几处：文字重合率、最长相同片段、共有的装置与模型。
脚本只看文字和装置名称。换了素材、推理照旧的题查不出来，要自己把两题各写成“给什么→建立什么关系→得到什么”再比。"""
import argparse, glob, os, re, sys
from collections import Counter
from difflib import SequenceMatcher
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
from readdoc import read

OWN = ["assets/sample-set/paper.md", "assets/zj-case/paper.md", "references/exam-analysis.md", "references/item-writing.md", "references/innovation.md"]
BOILER = re.compile(r"下列(?:有关)?说法(?:不)?(?:正确|错误)的(?:是|有)|如图(?:甲|乙|丙|\d)?所示|不计空气阻力|重力加速度(?:大小)?|最大静摩擦力等于滑动摩擦力|不计重力|保留[一二三两]位(?:有效数字|小数)|已知|不选、?多选、?错选均不得分|每小题列出的四个备选项中(?:只有|至少有)一个是符合题目要求的|(?:选择性)?必修\s*第?[一二三123]?册?\s*第.章(?:第.节)?|人教版|命题意图|教材(?:来源|依据|出处)|预估难度(?:系数)?|素养与水平|质量为|速度大小|水平地面|匀强磁场|磁感应强度|导体棒|的大小|忽略|电阻不计")

def flat(s):
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)(?:\{[^}]*\})?|\[图[^\]]*\]|</?\w+>|\*\*|`[^`]*`", "", s)
    return re.sub(r"\\(?:mathrm|text|frac|u)|[_^{}$]", "", s)


def norm(s): return re.sub(r"[^\w\u4e00-\u9fff]|_", "", BOILER.sub("", flat(s)))


DEVICE = ("传送带 圆弧轨道 半圆轨道 螺旋轨道 斜面 板块 滑块 木板 弹簧 单摆 圆锥摆 滑轮 汽缸 活塞 毛细管 液柱 U形管 瓶塞 导轨 导体棒 线框 线圈 圆环 圆盘 电磁弹射 电磁阻尼 磁悬浮 回旋加速器 质谱仪 速度选择器 霍尔 磁流体 示波管 极板 电容器 电感 二极管 三极管 变压器 发电机 电动机 充电 光电管 光电效应 能级 衰变 半衰期 裂变 聚变 "
          "双缝 薄膜 劈尖 光纤 棱镜 玻璃砖 全反射 双折射 偏振 干涉 衍射 驻波 多普勒 共振 热敏电阻 光敏电阻 应变片 传感器 电桥 欧姆表 多用电表 游标卡尺 螺旋测微器 打点计时器 光电门 油膜 平抛 斜抛 卫星 彗星 双星 变轨 月球 火星 机器人 无人机 雪车 打桩 火箭 高铁 地铁 蹦极 滑雪 台秤 太阳帆 激光 探测器 中子 正电子 俄歇 等离子体 感生电场").split()


def species(s):
    """题里出现的器材、装置和模型，作为“题材”比对。"""
    t = flat(s); return {w for w in DEVICE if w in t}


def terms(x, keep):
    """把连续出现的少见 5 字片段接成词句，作为“共有说法”。"""
    out, i = [], 0
    while i < len(x) - 4:
        if x[i:i + 5] in keep:
            j = i
            while x[j:j + 5] in keep and j < len(x) - 4: j += 1
            w = x[i:j + 4]
            if len(re.findall(r"[\u4e00-\u9fff]", w)) >= 4 and w not in out: out.append(w)
            i = j + 4
        else: i += 1
    return out


def blocks(path, text):
    """按题号或案例编号切块；切不出来就按约 400 字切。"""
    if str(path).lower().endswith(".md") and "references" not in str(path) and ("%t{" in text or "[[" in text or "%t " in text):
        from build_paper import edition
        text=edition(text, False)
    L, out, name, buf = text.split("\n"), [], "", []
    if "references" not in path: L = L[next((i + 1 for i, l in enumerate(L) if re.match(r"\s*(?:#+\s*)?(?:选择题部分|一\s*、)", l)), 0):]      # 考生注意不参与比对
    def push():
        if len(norm("\n".join(buf))) >= 40 and not re.match(r"\s*(?:%|#+ .*(?:部分|选择题（))", buf[0]): out.append((name or (buf[0].strip()[:18] if buf else ""), "\n".join(buf)))
    for l in L:
        m = re.match(r"^\s*(?:\*\*|###?\s*案例\s*)?(\d{1,2})\s*[．.、：:](?!\d)\s*(.*)", l)
        if m or re.match(r"^#{2,3} ", l):
            push(); buf = [l]; name = (f"第{m.group(1)}题 " if m and "references" not in path else "") + flat(re.sub(r"^[#\s*\d．.、]+", "", l)).strip("* ")[:20]
        else: buf.append(l)
    push()
    if not out or (len(out)==1 and not out[0][0].startswith("第")): t = text; out = [(f"第{i // 400 + 1}段", t[i:i + 400]) for i in range(0, len(t), 400) if len(norm(t[i:i + 400])) >= 30]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("draft"); ap.add_argument("--with", dest="extra", nargs="+", default=[], metavar="旧卷"); ap.add_argument("--only", action="store_true", help="不与自带材料比对"); ap.add_argument("--top", type=int, default=3); o = ap.parse_args()
    files = [] if o.only else [os.path.join(ROOT, f) for f in OWN]
    for p in o.extra:
        files += sorted(f for e in ("docx", "pdf", "md", "txt") for f in glob.glob(os.path.join(p, "**", "*." + e), recursive=True) if not os.path.basename(f).startswith("~$")) if os.path.isdir(p) else [p]
    own = [os.path.realpath(os.path.join(ROOT, f)) for f in OWN]; named = {os.path.realpath(p) for p in o.extra}      # 扫文件夹时跳过 Skill 自身的说明文件
    files = [f for f in dict.fromkeys(files) if os.path.realpath(f) != os.path.realpath(o.draft) and (os.path.realpath(f) in own or os.path.realpath(f) in named or not os.path.realpath(f).startswith(os.path.realpath(ROOT) + os.sep))]
    C, bad = [], []
    for f in files:
        try: t = read(f)
        except Exception as e: bad.append(f"{os.path.basename(f)}（{e.__class__.__name__}）"); continue
        if len(norm(t)) < 60:
            if f.lower().endswith((".docx", ".pdf")): bad.append(f"{os.path.basename(f)}（几乎没有文字，可能是图片或扫描件，要人工看）")
            continue
        for n, b in blocks(f, t):
            x = norm(b); C.append((os.path.basename(os.path.dirname(f)) + "/" + os.path.basename(f), n, x, {x[i:i + 5] for i in range(len(x) - 4)}, species(b)))
    D = blocks(o.draft, read(o.draft)); DF = Counter(g for c in C for g in c[3])
    print(f"新题 {len(D)} 块，比对材料 {len(files) - len(bad)} 份、{len(C)} 块"); [print("  未能比对：" + b) for b in bad[:12]]; len(bad) > 12 and print(f"  另有 {len(bad) - 12} 份未能比对"); worst = 0
    for n, b in D:
        x = norm(b); g = {x[i:i + 5] for i in range(len(x) - 4)}; sp = species(b); R = []
        for f, cn, cx, cg, cs in C:
            both = g & cg; r = len(both) / max(60, min(len(g), len(cg))); com = sp & cs; rare = terms(x, {q for q in both if DF[q] <= 3})
            if r < .04 and len(com) < 3 and not rare: continue
            m = SequenceMatcher(None, x, cx, autojunk=False).find_longest_match(0, len(x), 0, len(cx)); lv = 2 if r >= .30 or m.size >= 28 else 1 if r >= .12 or m.size >= 16 or len(com) >= 4 or com and (len(rare) >= 2 or any(len(w) >= 6 for w in rare)) or len(rare) >= 4 else 0
            R.append((lv, r + .05 * len(com) + .03 * len(rare), r, m.size, x[m.a:m.a + min(m.size, 30)], com, f, cn, rare))
        R.sort(key=lambda t: (-t[0], -t[1])); top = [t for t in R if t[0]][:o.top]; worst = max([worst] + [t[0] for t in top])
        print(f"\n■ {n}")
        if not top: print("  文字和题材都没有明显重合")
        for lv, _, r, k, seg, com, f, cn, rare in top: print(f"  {'⚠ 疑似照搬' if lv == 2 else '· 题材相近'}｜{f}｜{cn}｜文字重合 {r:.0%}，最长相同 {k} 字“{seg}”" + (f"｜共有题材 {'、'.join(sorted(com))}" if com else "") + (f"｜共有说法 {'、'.join(rare[:5])}" if rare and lv < 2 else ""))
    print("\n结论：" + ("有疑似照搬之处。回到“列三案”，换一条推理重做，不要只改措辞。" if worst == 2 else "有题材相近之处。对照原题，确认推理不同；相同就另选一案。" if worst else "在本次可读的比对材料中未见明显重合。") + "\n还要人工比一次推理：两题各写成“给什么→建立什么关系→得到什么”，句式能对上就算撞题。")
    if worst == 2: sys.exit(1)


if __name__ == "__main__": main()
