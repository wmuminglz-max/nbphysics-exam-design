#!/usr/bin/env python3
"""浙江卷体检：把一份卷的“尺度”同 2025.1、2025.6、2026.1、2026.6 四套浙江选考真卷对照。
  python zjcheck.py 试卷.md|.docx|.pdf          # 整卷体检
  python zjcheck.py 单题.md --slot 16           # 单题：指定它放在第几题的位置（1–18）
  python zjcheck.py 新真卷.docx --stat           # 只输出各题字数，供更新 references/zhejiang.md
只给提示，不判对错。偏离范围时说得出理由就可以保留。依据与解释见 references/zhejiang.md。"""
import argparse, json, os, re, sys
from statistics import median
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from readdoc import read
from lint_paper import QN, OPT
from build_paper import edition
from search import search, INDEXES

# 四套真卷：选择题 1–13 题干字数；大题（实验、热学、力学、电磁、压轴）字数
STEM = [[59, 49, 74, 42, 98, 103, 19, 140, 117, 253, 83, 119, 231], [34, 58, 111, 39, 30, 151, 115, 106, 118, 227, 13, 37, 125], [63, 21, 31, 67, 51, 97, 12, 82, 197, 159, 13, 120, 269], [15, 69, 64, 53, 103, 90, 72, 174, 131, 197, 20, 298, 244]]
BIG = {14: ("实验题", 597, 1017), 15: ("热学大题", 241, 402), 16: ("综合题，参考力学样本", 360, 439), 17: ("综合题，参考电磁样本", 302, 665), 18: ("末题样本", 442, 673)}
CAP = {**{q: 111 for q in range(1, 6)}, **{q: 200 for q in range(6, 10)}, **{q: 300 for q in range(10, 14)}}
PLACE = r"浙江|杭州|宁波|温州|绍兴|嘉兴|湖州|金华|衢州|舟山|台州|丽水|西湖|钱塘江?|之江|千岛湖|义乌|乌镇|秦山"
MENU = [("单位或标量矢量", r"单位|标量|矢量", (1, 1)), ("运动描述、质点", r"质点|参考系|平均速度|位移", (1, 3)), ("万有引力", r"引力常量|卫星|行星|宇宙速度|彗星|月球|开普勒", (1, 13)), ("机械波", r"简谐波|横波|波源|波长|波速|波形", (1, 13)), ("光学", r"折射|干涉|衍射|全反射|偏振", (1, 13)), ("原子与原子核", r"能级|光电|核反应|衰变|粒子轰击|氢原子|德布罗意|α\s*粒子|截止", (1, 13))]


def plain(t):
    """去掉图、标记、公式命令后计字数：汉字、字母、数字、标点逐个计，下划线与空白不计。"""
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)(?:\{[^}]*\})?|\[图[^\]]*\]|</?\w+[^>]*>|^:::.*$|^%.*$|\*\*", "", t, flags=re.M); t = re.sub(r"\\u\{([^}]*)\}", r"\1", t); t = re.sub(r"\[\[.*?\]\]", "", t)
    t = re.sub(r"\\[A-Za-z]+", "α", re.sub(r"\\(?:frac|sqrt|mathrm|text|left|right|dfrac|overline|vec|nuc)", "", t)); return re.sub(r"[\s{}_^$\\#▲>]|（\s*）|\(\s*\)", "", t)


def items(path):
    T = read(path)
    if path.lower().endswith((".md", ".txt")): T = edition(T, False)
    c = re.search(r"(?m)^\s*#*\s*(?:[一二三四五六七]\s*、)?[^\n]{0,40}(?:参考答案|标准答案|答案与解析)[^\n]*$", T); T = T[:c.start()] if c else T
    L = T.split("\n"); head = next((i for i, l in enumerate(L, 1) if re.match(r"\s*(?:#+\s*)?(?:选择题部分|一\s*、)", l)), 0); Q, cur, off, held = {}, 0, False, ""
    for i, l in enumerate(L, 1):
        m = QN.match(l) if i > head else None
        if re.match(r"\s*【(?:答案|解析|详解|分析|小问)", l): off = True
        if m and int(m[1]) == cur + 1 or m and not Q and int(m[1]) <= 20: cur = int(m[1]); off = False; Q[cur] = held + l + "\n"; held = ""
        elif l.startswith(":::") and "![" in l: held = l + "\n"; Q[cur] = Q.get(cur, "") if cur else ""
        elif re.match(r"\s*(?:#+\s*)?(?:[一二三四五六]\s*、|选择题部分|非选择题部分)", l): off = False
        elif cur and not off: Q[cur] += (held if held and l.strip() == ":::" else "") + l + "\n"; held = "" if l.strip() == ":::" else held
    return {k: v for k, v in Q.items() if v}


def stem(t): return re.split(r"(?:^|[\s　\]])A\s*[．.、]\s*", re.sub(r"^\s*(?:\[图[^\]]*\]\s*)*\d{1,2}\s*[．.、]", "", t), maxsplit=1)[0]
def ending(s): s = re.sub(r"[\s　]|（\s*）|!\[.*?\]\(.*?\)(?:\{.*?\})?|\[图[^\]]*\]|:::", "", s); return "则" if re.search(r"则[^，。；]{0,16}$", s) else "正确的是" if re.search(r"正确的(?:是|有)[：:]?$", s[-16:]) or "说法正确" in s[-14:] else "其他"
def asks(t): return len(re.findall(r"(?m)^\s*(?:\[图[^\]]*\]\s*)*[（(]\s*\d\s*[）)]", t))
def given(t): return re.findall(r"[^，。；\n]{0,24}(?:成正比|比例系数|关系为|关系式为|满足\$|为常量|为常数|可作近似|近似处理|近似相等|，有\$)[^，。；\n]{0,24}", t)
def words(t): return re.findall(r"[^，。；\n]{0,24}(?:理由|原因是|原因为|原因：|简要说明|说明理由|设计[^，。]{0,8}方案|另一种[^，。]{0,12}方案|简要方案|证明)[^，。；\n]{0,18}", t)
def decide(t): return re.findall(r"[^，。；\n]{0,24}(?:讨论|范围|通过计算判断|判断[^，。]{0,14}(?:是否|能否)|哪种|哪一条|应满足|条件|为使[^，。]{2,24}，|要使[^，。]{2,24}，[^。]{0,10}(?:求|应))[^，。；\n]{0,16}", t)
def pics(t): return re.findall(r"!\[[^\]]*\]\(([^)]*)\)", t)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("paper"); ap.add_argument("--slot", type=int, choices=range(1,19)); ap.add_argument("--profile",choices=["力学","电磁","末题"],help="综合题按实际任务选择篇幅参照，可与题号分开"); ap.add_argument("--stat", action="store_true"); o = ap.parse_args(); Q = items(o.paper)
    if o.profile and o.slot not in (16,17,18):
        ap.error("--profile 配合 --slot 16、17 或 18 使用")
    if not Q: sys.exit("没有识别到“1. ”形式的题号。扫描件没有文字层，请改用 Word 或标记文本")
    if o.stat:
        for q, t in Q.items(): print(f"{q}\t题干 {len(plain(stem(t)))}\t全题 {len(plain(t))}\t小问 {asks(t)}\t收尾 {ending(stem(t))}")
        return
    ok, tip = [], []; base = os.path.dirname(os.path.abspath(o.paper))
    def say(c, a, b): (ok if c else tip).append(a if c else b)
    def kind(f):
        try: return json.load(open(os.path.join(base, os.path.splitext(f)[0] + ".json"), encoding="utf-8")).get("type")
        except Exception: return None
    def one(q, t, s):
        if s <= 13:
            n = len(plain(stem(t))); r = [p[s - 1] for p in STEM]; say(n <= CAP[s], f"第{q}题题干 {n} 字（真卷同题位 {min(r)}～{max(r)}）", f"第{q}题题干 {n} 字，真卷这一段题位不超过 {CAP[s]} 字。删情境修饰，把数据移进图里")
        else:
            nm, a, b = BIG[{"力学":16,"电磁":17,"末题":18}.get(o.profile,s)]; n, k = len(plain(t)), asks(t); say(a * .85 <= n <= b * 1.1, f"第{q}题（{nm}）{n} 字（真卷 {a}～{b}）", f"第{q}题（{nm}）{n} 字，真卷 {a}～{b}。{'偏长，删掉不参与推理的描述' if n > b else '偏短，看条件是否写全、问题链是否完整'}")
            if s > 14: say(2 <= k <= 4, f"第{q}题 {k} 问", f"第{q}题识别到 {k} 问，真卷为 2～4 问")
    def last_step(q,t):
        groups=re.split(r"(?m)^\s*[（(]\s*\d+\s*[）)]",t)
        if len(groups)<2: return
        last=groups[-1]
        cue=decide(last)+words(last)+re.findall("估算|设计|判断|选择|评价|最小|最大|能否|区间|比较",last)
        say(bool(cue),f"第{q}题末问有判断、论证或方案线索，仍需核查能否绕过",
            f"第{q}题末问未识别出判断动作。检查是否只剩代数运算，若有隐含判断可保留")
    if o.slot:
        print("同题位对照（浙江选考近四套，标签只供定位）")
        for _, row in search(INDEXES["真题"], [], None, None):
            if row[0].startswith(("2025年","2026年")) and row[0].endswith("·"+str(o.slot)):
                print(" ",row[0], row[2])
        if o.slot >= 16:
            print("综合题按难度与思维跨度排。篇幅按样本估计，模块可换位，换位请用 --profile。")
        if len(Q)>1: sys.exit("--slot 用于单题，请传单题文件。整卷去掉 --slot")
        for q, t in Q.items():
            one(q, t, o.slot)
            if o.slot > 14:
                g, w, d, p = given(t), words(t), decide(t), pics(t); f = re.split(r"(?m)^\s*[（(]\s*1\s*[）)]", t); f = f[1].split("\n")[0] if len(f) > 1 else ""
                say(bool(re.search(r"判断|方向|写出|画出|选填|增大|指出|读出|由图|比较", f)), "首问是判断、读图或写方程", f"首问“{f.strip()[:28]}”像是直接计算。真卷近两套电磁大题的首问多为判断方向、画图、写方程；确为单一规律一步求出也可保留")
                say(bool(d or w), "有分情况、说理或定方案的一问：" + (d + w)[0].strip() if d or w else "", "没有看到分情况、比较或说理的一问。力学末问宜讨论，电磁与压轴末问宜比较、估算或定方案")
                if o.paper.lower().endswith(".pdf"):
                    from pdfpy import fitz
                    with fitz().open(o.paper) as pdf:
                        count=sum(len(page.get_image_info()) for page in pdf)
                    say(count>0, f"PDF 有 {count} 个图像对象，逐页复查图题与用途","PDF 未读到位图，矢量题图请看实页")
                else:
                    say(bool(p) or "[图" in t, f"配图 {len(p) or t.count('[图')} 幅", "大题没有配图")
                if o.slot >= 16: last_step(q,t)
                if g: ok.append("题面给出的新关系或近似：" + "；".join(x.strip() for x in g[:3]) + "。核对是否都用到了")
        return out(ok, tip, o.paper)
    if len(Q)>18 and all(len(set(OPT.findall(Q.get(q,""))))>=3 for q in (14,15)):
        print("识别到第14或15题仍有完整选项，可能为旧卷型。请按对应场次核对，不自动折算成18题。可用 --stat 读取原题号统计。")
        return
    n = len(Q); C = [q for q in range(1, 14) if q in Q and len(set(OPT.findall(Q[q]))) >= 3]; split = 14 if n <= 18 else 14 + (n - 18); slot = lambda q: q if q < 14 else 14 if q <= split and n > 18 else q - (n - 18 if n > 18 else 0)      # 实验题分开编号时折算回 18 题
    say(len(C) == 13 and 18 <= n <= 20, "13 道选择题加 5 道大题，结构与真卷一致", f"识别到选择题 {len(C)} 道、全卷 {n} 道，真卷为 13＋5")
    for q, t in Q.items():
        if q <= 13: one(q, t, q)
    if n >= 18:
        exp = "\n".join(Q[q] for q in Q if slot(q) == 14); one("14", exp, 14)
        for q in Q:
            if slot(q) in (15,16,17,18):
                one(q,Q[q],slot(q))
                if slot(q)>=16: last_step(q,Q[q])
        action=bool(re.search("误差|偏大|偏小|换接|互换|调节|调整|操作|合理|改进|理由|原因|方案|能否|何种|舍去|如何",exp))
        say(action,"实验题含操作或方案判断线索，核对能否仅靠背步骤作答","第14题请核对是否有实际操作、误差辨析或方案选择")
        if n==18:
            for q,ref in zip(range(14,19),(14,8,11,12,13)):
                m=re.search(r"[（(](?:[^）)\n]{0,14}共)?\s*(\d+)\s*分[）)]",Q[q].splitlines()[0])
                if m and int(m[1])!=ref:
                    tip.append(f"第{q}题标为{m[1]}分，2026年6月题位参照为{ref}分。核对目标场次和本卷总分")
    S = [len(plain(stem(Q[q]))) for q in C]
    if len(C) >= 10:
        say(60 <= median(S) <= 115, f"选择题题干中位数 {median(S):g} 字（真卷 67～106）", f"选择题题干中位数 {median(S):g} 字，真卷 67～106"); e = [ending(stem(Q[q])) for q in C]; a, b = e.count("则"), e.count("正确的是")
        say(b <= 7, f"收尾句式：“则”{a} 道，“正确的是”{b} 道（真卷 4～7、3～6）", f"收尾写“正确的是”的有 {b} 道，真卷 3～6 道；能指向一个结论的改成“则”")
        for nm, rx, (x, y) in MENU: hit = [q for q in C if x <= q <= y and re.search(rx, Q[q])]; say(bool(hit), f"{nm}：第 {'、'.join(map(str, hit))} 题", f"选择题里没有看到“{nm}”，四套真卷次次都有")
        four = [q for q in C if len(set(re.findall(r"图([甲乙丙丁1234])", Q[q]))) >= 4]; say(bool(four), f"四图各判断一句：第 {'、'.join(map(str, four))} 题", "没有看到“四幅图各判断一句”的题，真卷每套一道"); one_g = [q for q in C if re.search(r"第一宇宙速度|引力常量|卫星|行星", Q[q])]
        if len(one_g) > 1: tip.append(f"万有引力占了 {len(one_g)} 道选择题（{'、'.join(map(str, one_g))}），真卷只有一道")
    A = "\n".join(Q.values()); w, g = words(A), given(A); est = re.findall(r"估算|数量级|最接近|约为|保留一位有效数字", A); pl = re.findall(PLACE, A); fig = {slot(q) for q in Q if pics(Q[q]) or "[图" in Q[q]}
    say(bool(w), "要用文字作答的一处：" + (w[0].strip() if w else ""), "没有看到要写理由、原因或方案的一空，对照四卷样本检查表达与论证机会"); say(bool(g), f"题面给出的新关系 {len(g)} 处，如“{g[0].strip()}”" if g else "", "没有看到题面给出的新关系（“满足……”“与……成正比”）；真卷四套样本均有"); say(bool(est), "有估算或数量级判断", "没有估算、数量级判断，真卷四套样本均有")
    if n >= 18:
        heat = "\n".join(Q[q] for q in Q if slot(q) == 15); say(bool(re.search(r"热量|内能|做功|做的功", heat)), "热学大题用到热力学第一定律", "第 15 题没有涉及热量、内能或做功，四套真卷的热学大题都要用热力学第一定律"); o.paper.lower().endswith(".pdf") or say(len(fig) >= 12, f"配图 {len(fig)} 题（真卷 14～16）", f"只有 {len(fig)} 道题配图，真卷 14～16 道"); big = "\n".join(Q[q] for q in Q if slot(q) in (16, 17, 18)); say(bool(decide(big)), "大题有分情况、求范围或作判断的一问", "三道综合大题没有看到讨论、范围或判断；四套真卷里有三套的力学末问在分情况")
    if len(set(pl)) > 1 or len(pl) > 2: tip.append(f"本地地名出现 {len(pl)} 次（{'、'.join(sorted(set(pl)))}）。真卷里几乎不写地名，去掉后题目不变的就删掉")
    F = [f for q in Q for f in pics(Q[q])]; K = [kind(f) for f in F]
    if F and any(K): say("solid" in K, f"立体装置图 {K.count('solid')} 幅（近两套真卷 5～6 题）", "没有立体装置图（solid），近两套真卷有五六题；空间关系进入推理的题可以考虑")
    out(ok, tip, o.paper)


def out(ok, tip, name):
    print(f"浙江卷体检：{os.path.basename(name)}\n")
    for t in tip: print("△", t)
    if tip: print()
    for t in ok: print("✓", t)
    print(f"\n△ {len(tip)} 处可以再看，✓ {len(ok)} 处与真卷相符。△ 只是提示，有理由就保留，并把理由写进命题档案。")


if __name__ == "__main__": main()
