#!/usr/bin/env python3
"""在人教版物理教材 PDF 里定位内容，输出“册｜章｜节｜栏目｜印刷页码”。页码会随印次变，写出处以章节、栏目、图号为主，页码现查。
  textbook.py where                               看能找到哪些教材
  textbook.py find "向心力 演示器"                  空格分隔的词需同页出现，加 --any 为任一出现；--book 必修第二册 只查一册
  textbook.py page 必修第二册 28 [--to 30]          看某一印刷页的文字
  textbook.py page 必修第二册 28 --png 图.png       存成图片。公式、图、表、扫描件都要看图，文字层里分式会散开
  textbook.py index [-o 索引.md] [--book 必修第一册] 列出所有图、栏目、实验的页码
  textbook.py ocr 必修第二册                        识别扫描件（macOS，约一两分钟），结果存在 ~/.cache/nbphysics/，不写进教材文件夹
教材的查找顺序：环境变量 NBPHYSICS_TEXTBOOKS → 当前目录及上几级的“教材”“物理教材”“物理” → Skill 所在目录上几级 → ~/Downloads、~/Documents 下的“物理”“教材”。
只认文件名含“教材”“必修”“课本”的 PDF。章节表按人教版 2019 年版写在脚本里，其他版本只报页码。"""
import argparse, glob, hashlib, json, os, re, subprocess, sys
from pdfpy import fitz, CACHE

HERE = os.path.dirname(os.path.abspath(__file__))
COL = ["课题研究", "科学漫步", "科学方法", "拓展学习", "思考与讨论", "复习与提高", "练习与应用", "做一做", "STSE", "参考案例", "实验器材", "进行实验", "数据分析", "数据记录", "实验思路", "问题"]
TOC = {"必修第一册": "0序言6;1运动的描述14:质点 参考系15,时间 位移18,位置变化快慢的描述——速度23,速度变化快慢的描述——加速度29;2匀变速直线运动的研究37:实验：探究小车速度随时间变化的规律38,匀变速直线运动的速度与时间的关系41,匀变速直线运动的位移与时间的关系44,自由落体运动49;3相互作用——力58:重力与弹力59,摩擦力64,牛顿第三定律68,力的合成和分解72,共点力的平衡76;4运动和力的关系82:牛顿第一定律83,实验：探究加速度与力、质量的关系87,牛顿第二定律92,力学单位制97,牛顿运动定律的应用101,超重和失重105;0课题研究112;0学生实验116;0索引120",
       "必修第二册": "5抛体运动1:曲线运动2,运动的合成与分解6,实验：探究平抛运动的特点10,抛体运动的规律14;6圆周运动22:圆周运动23,向心力27,向心加速度31,生活中的圆周运动35;7万有引力与宇宙航行43:行星的运动44,万有引力定律49,万有引力理论的成就55,宇宙航行59,相对论时空观与牛顿力学的局限性65;8机械能守恒定律73:功与功率74,重力势能79,动能和动能定理84,机械能守恒定律89,实验：验证机械能守恒定律95;0课题研究102;0索引106",
       "必修第三册": "9静电场及其应用1:电荷2,库仑定律6,电场 电场强度11,静电的防止与利用18;10静电场中的能量25:电势能和电势26,电势差31,电势差与电场强度的关系35,电容器的电容38,带电粒子在电场中的运动44;11电路及其应用52:电源和电流53,导体的电阻57,实验：导体电阻率的测量62,串联电路和并联电路68,实验：练习使用多用电表72;12电能 能量守恒定律78:电路中的能量转化79,闭合电路的欧姆定律83,实验：电池电动势和内阻的测量89,能源与可持续发展93;13电磁感应与电磁波初步103:磁场 磁感线104,磁感应强度 磁通量109,电磁感应现象及应用114,电磁波的发现及应用119,能量量子化124;0课题研究130;0索引135",
       "选择性必修第一册": "1动量守恒定律1:动量2,动量定理6,动量守恒定律11,实验：验证动量守恒定律16,弹性碰撞和非弹性碰撞20,反冲现象 火箭24;2机械振动30:简谐运动31,简谐运动的描述35,简谐运动的回复力和能量41,单摆44,实验：用单摆测量重力加速度48,受迫振动 共振50;3机械波57:波的形成58,波的描述62,波的反射、折射和衍射66,波的干涉69,多普勒效应74;4光79:光的折射80,全反射85,光的干涉90,实验：用双缝干涉测量光的波长95,光的衍射98,光的偏振 激光102;0课题研究110",
       "选择性必修第二册": "1安培力与洛伦兹力1:磁场对通电导线的作用力2,磁场对运动电荷的作用力7,带电粒子在匀强磁场中的运动12,质谱仪与回旋加速器16;2电磁感应22:楞次定律23,法拉第电磁感应定律29,涡流、电磁阻尼和电磁驱动33,互感和自感38;3交变电流46:交变电流47,交变电流的描述52,变压器56,电能的输送61;4电磁振荡与电磁波68:电磁振荡69,电磁场与电磁波74,无线电波的发射和接收78,电磁波谱81;5传感器88:认识传感器89,常见传感器的工作原理及应用95,利用传感器制作简单的自动控制装置101;0课题研究109",
       "选择性必修第三册": "1分子动理论1:分子动理论的基本内容2,实验：用油膜法估测油酸分子的大小7,分子运动速率分布规律10,分子动能和分子势能14;2气体、固体和液体18:温度和温标19,气体的等温变化23,气体的等压变化和等容变化26,固体31,液体36;3热力学定律45:功、热和内能的改变46,热力学第一定律50,能量守恒定律54,热力学第二定律59;4原子结构和波粒二象性66:普朗克黑体辐射理论67,光电效应71,原子的核式结构模型78,氢原子光谱和玻尔的原子模型84,粒子的波动性和量子力学的建立92;5原子核100:原子核的组成101,放射性元素的衰变108,核力与结合能115,核裂变与核聚变119,“基本”粒子126;0课题研究132;0索引136"}
SHIFT = {"必修第一册": 3}            # PDF 页 = 印刷页 + 3，其余各册 + 4；以页眉页脚实测为准，测不出时用它
CN = "零一二三四五六七八九十"


def volume(path):
    n = re.sub(r"\s", "", os.path.basename(path)); m = re.search(r"(选择性必修|选必|选修|必修)第?([一二三123])", n)
    return None if not m else ("必修" if m.group(1) == "必修" else "选择性必修") + "第" + {"1": "一", "2": "二", "3": "三"}.get(m.group(2), m.group(2)) + "册"


def sections(v):
    out = []
    for part in TOC.get(v, "").split(";"):
        h, _, rest = part.partition(":"); m = re.match(r"(\d+)(.*?)(\d+)$", h)
        if not m: continue
        k = int(m.group(1)); num = ("十" if k == 10 else "十" + CN[k - 10] if k > 10 else CN[k]); c = f"第{num}章 {m.group(2)}" if k else m.group(2); out.append((int(m.group(3)), c, ""))
        for i, s in enumerate(x for x in rest.split(",") if x): q = re.match(r"(.*?)(\d+)$", s); out.append((int(q.group(2)), c, f"{i + 1}. {q.group(1)}"))
    return out


def pdfs(d): return sorted(f for f in glob.glob(os.path.join(glob.escape(d), "**", "*.pdf"), recursive=True) if re.search("教材|必修|课本", os.path.basename(f)))


def physics(f):
    """是不是物理教材。路径写明学科的按路径，没写的数正文里的字，免得把别科的“必修一.pdf”当成物理书。"""
    if re.search("物理", f): return True
    if re.search("化学|生物|数学|地理|历史|语文|英语|政治", f): return False
    t = "".join(load(f)[0]); return t.count("物理") > 20 and t.count("物理") > t.count("化学")


def library():
    e = [x for x in os.environ.get("NBPHYSICS_TEXTBOOKS", "").split(os.pathsep) if x]
    if e: return [f for x in e for f in ([x] if x.lower().endswith(".pdf") else pdfs(x))]
    up = []
    for s in (os.getcwd(), HERE):
        for _ in range(6): up += [os.path.join(s, n) for n in ("物理教材", "物理", "教材")]; s = os.path.dirname(s)
    h = os.path.expanduser("~"); up += [os.path.join(h, a, b) for b in ("物理教材", "物理", "教材") for a in ("Downloads", "Documents", "Desktop")]
    for d in dict.fromkeys(up):
        if os.path.isdir(d):
            fs = [f for f in pdfs(d) if volume(f) and physics(f)]
            if fs: return fs
    return []


def key(path, tag): return os.path.join(CACHE, hashlib.md5(f"{tag}{os.path.basename(path)}{os.path.getsize(path)}".encode()).hexdigest() + f".{tag}.json")


def load(path):
    """→ (各页文字, 是否为识别文字)"""
    o = key(path, "ocr")
    if os.path.exists(o): return json.load(open(o, encoding="utf-8")), True
    c = key(path, "text")
    if os.path.exists(c): return json.load(open(c, encoding="utf-8")), False
    P = [p.get_text() for p in fitz().open(path)]; os.makedirs(CACHE, exist_ok=True); json.dump(P, open(c, "w", encoding="utf-8"), ensure_ascii=False); return P, False


def book(path):
    P, side = load(path); v = volume(path); nm = v or os.path.splitext(os.path.basename(path))[0]
    if not side and sum(len(re.sub(r"\s", "", t)) for t in P) < 40 * max(1, len(P)): return nm, None, 0, [], False
    off = {}
    for i, t in enumerate(P):
        L = [x.strip() for x in t.strip().split("\n") if x.strip()]
        for x in L[:3] + L[-3:]:
            for m in re.findall(r"^\d{1,3}(?=\s|$)|(?<=\s)\d{1,3}$", x): off[i - int(m)] = off.get(i - int(m), 0) + 1
    o = max(off, key=off.get) if off and max(off.values()) >= 12 else SHIFT.get(v, 4) - 1; return nm, P, o, sections(v), side


def where(S, n):
    c = s = ""
    for p, a, b in S:
        if p <= n: c, s = a, b
    return c, s


def files(pat=None):
    if pat and os.path.exists(pat): return [pat] if pat.lower().endswith(".pdf") else pdfs(pat)
    fs = library()
    if not fs: sys.exit("没有找到本地教材。可以：①请用户提供教材文件夹；②设置 NBPHYSICS_TEXTBOOKS；③改用 references/textbook/ 里的要点，并注明“未核对原书页面”。")
    if pat:
        w = volume(pat + "册") or volume(pat) or pat; r = [f for f in fs if volume(f) == w or pat in os.path.basename(f)]
        if not r: sys.exit(f"没有找到“{pat}”，现有：{'、'.join(volume(f) for f in fs)}")
        return r
    return fs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("find"); a.add_argument("words", nargs="+"); a.add_argument("--any", action="store_true"); a.add_argument("-n", type=int, default=8); a.add_argument("--book")
    a = sp.add_parser("index"); a.add_argument("-o", "--out"); a.add_argument("--book")
    sp.add_parser("where"); a = sp.add_parser("page"); a.add_argument("book"); a.add_argument("n", type=int); a.add_argument("--to", type=int); a.add_argument("--png", metavar="图.png")
    a = sp.add_parser("ocr"); a.add_argument("book"); o = ap.parse_args()
    if o.cmd == "ocr":
        if sys.platform != "darwin": sys.exit("本机不是 macOS。可用 ocrmypdf -l chi_sim+eng 生成带文字层的 PDF，再检索。")
        for f in files(o.book):
            os.makedirs(CACHE, exist_ok=True); out = key(f, "ocr")
            if subprocess.call(["swift", os.path.join(HERE, "ocr_mac.swift"), f, out]): sys.exit("识别失败：需要 Xcode 命令行工具（xcode-select --install）")
            print(f"{volume(f) or f}：识别文字已缓存。只供检索，公式和数据以原页图像为准。")
        return
    if o.cmd == "where":
        for f in files():
            nm, P, off, S, side = book(f); print(f"{nm}｜" + ("扫描件，尚未识别：textbook.py ocr " + nm if P is None else f"{len(P)} 页，PDF 页 = 印刷页 + {off + 1}" + ("，识别文字，仅供检索" if side else "")) + f"\n    {f}")
        return
    if o.cmd == "page":
        f = files(o.book)[0]; nm, P, off, S, side = book(f); L = range(o.n, (o.to or o.n) + 1)
        if P is None and not o.png: sys.exit(f"{nm} 是扫描件：先运行 textbook.py ocr {nm}，或加 --png 直接看图")
        d = fitz().open(f) if o.png else None; r, x = os.path.splitext(o.png or "")
        off = off if P is not None else SHIFT.get(volume(f), 4) - 1
        for n in L:
            c = "｜".join(x for x in where(S or sections(volume(f)), n) if x); print(f"—— {nm}｜{c}｜印刷页 {n}（PDF 第 {n + off + 1} 页）" + ("（识别文字）" if side and not o.png else ""))
            if o.png:
                out = o.png if not o.to else f"{r}-{n}{x or '.png'}"; g = d[n + off]; m = fitz(); g.get_pixmap(matrix=m.Matrix(1100 / g.rect.width, 1100 / g.rect.width)).save(out); print("已保存", out)
            elif 0 <= n + off < len(P): print(P[n + off])
        return
    hits, out, skip = [], [], []; w = " ".join(getattr(o, "words", [])).split()
    for f in files(o.book):
        nm, P, off, S, side = book(f)
        if P is None: skip.append(nm); continue
        out.append(f"\n## {nm}\n")
        for i, t in enumerate(P):
            n = i - off; c, s = where(S, n); flat = re.sub(r"\s+", "", t); low = flat.lower()
            if n < 1: continue
            if o.cmd == "find":
                k = [x for x in w if x.lower() in low]
                if not k or len(k) < len(w) and not o.any: continue
                j = low.find(k[0].lower()); near = [x for x in COL if x in flat]
                hits.append((-sum(min(low.count(x.lower()), 5) for x in k) - 5 * len(k) + 8 * (c == "索引"), f"{nm}｜{c}｜{s or '章首、章末'}｜印刷页 {n}（PDF 第 {i + 1} 页）｜本页栏目：{'、'.join(near[:5]) or '正文'}{'｜识别文字' if side else ''}\n    …{flat[max(0, j - 36):j + 64]}…"))
            else:
                A = [x for x in COL if re.search(rf"(?m)^\s*{x}\s*$", t)] + [re.sub(r"\s+", " ", m).strip() for m in re.findall(r"(?m)^\s*(图\s*\d+\.\d+-\d+\s+\S.{0,24})$", t)]
                if A: out.append(f"- {c}｜{s}｜p{n}：" + "；".join(dict.fromkeys(A)))
    if skip: print("未检索（扫描件，先运行 textbook.py ocr）：" + "、".join(skip), file=sys.stderr)
    if o.cmd == "find":
        print(f"共 {len(hits)} 页" + (f"，列前 {o.n} 条" if len(hits) > o.n else "")); [print(h) for _, h in sorted(hits)[:o.n]]
        if not hits: print("没有命中：换近义词，或加 --any")
        else: print("引用前打开原页看图：textbook.py page 册名 页码 --png 图.png")
    else: t = "\n".join(out); open(o.out, "w", encoding="utf-8").write(t) if o.out else print(t)


if __name__ == "__main__": main()
