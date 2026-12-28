#!/usr/bin/env python3
"""把标记文本排成物理试卷，同一份源文件同时输出 Word 和 PDF。版式按浙江选考物理真卷（A4、小四、行距 18.2 磅）实测制作。
  python build_paper.py 试卷.md -o 试卷.docx 试卷.pdf [--footer "物理（选考）试题"] [--style zhejiang|compact]
  PDF 由本机 Chrome/Edge 无界面打印；Word 中的公式为可编辑公式。
公式：   放在 $ … $ 里，写法见 python phmath.py。$v_0$ $\\frac{1}{2}mv^2$ $\\nuc{4}{2}{He}$ $10\\u{m/s^2}$
        $ 外的 10^-5、m/s^2 自动上标；物理量字母一律写进 $，否则不会变斜体（lint_paper.py 会查）
卷头：  %secret 绝密★启用前    %title 考试名称    %subject 物理    %id    %intro 本试题卷分……
        %note 1. 答题前……（可多行）    %note 4. 可能用到的相关参数：重力加速度$g$取10 m/s^2。
正文：  # 练习标题    ## 选择题部分（居中）    ## 一、选择题Ⅰ（说明……）    1. 题干    A. 选项（连续写）
        14. 实验题（Ⅰ、Ⅱ两题共14分）    Ⅰ.（6分）……    （1）小问    ① 小小问    > 楷体段    --- 分页
        @ 算式 ｜（2分）      解析里的算式行，“｜”后的内容靠右对齐；普通文字行末尾写 ｜（1分），同样靠右
行内：  <i>斜体</i> <b>粗体</b> <k>楷体</k> <em>着重号</em>；▲ 自动成带线的空
图：    ![第16题图](a.png){cm=9}，一行可放多张；选项是图时写 “A. ![](a.png){cm=3}”，字母自动居中放在图下
        图在右侧：“::: ![第13题图](a.png){cm=4}”起、“:::”止；起行可放两张图，上下排列
表：    Markdown 管道表格，单元格可放公式和图片；表头行全空则省略表头
学生版与教师版写在同一份源文件里：  -o 卷_学生版.pdf 卷_教师版.pdf
        [[答案]] 学生版变成 ▲ 空，教师版显示答案；[[答案||20]] 学生版留 20 字宽的横线
        %t 内容（一行）或 %t{ 到 %t}（多行）只进教师版；%s 内容 或 %s{ 到 %s} 只进学生版；%space 5 学生版留 5 行空白
        文件名含“教师”“答案”“teacher”的输出教师版，其余为学生版；也可用 --edition student|teacher 指定
初稿看版面：加 --draft，缺图处先用空框占位"""
import argparse, base64, html, os, re, shutil, struct, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import phmath as pm

# 左 43.5 磅、右 552 磅、行距 18.2 磅、页脚底 811 磅，取自真卷；compact 用于练习和讲义
STYLES = {"zhejiang": dict(size=12, pitch=18.2, l=43.5, r=43.3, top=47, bottom=56), "compact": dict(size=10.5, pitch=17, l=56, r=56, top=54, bottom=56)}
IMG = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)(?:\{cm=([\d.]+)\})?")
TOK = re.compile(r"(!\[[^\]]*\]\([^)]+\)(?:\{cm=[\d.]+\})?|(?<!\\)\$(?:\\.|[^$\\])+\$|_\{[^}]*\}|\^\{[^}]*\}|\^[-−+]?\d+|</?(?:i|b|k|em|u|h)>|▲|⟦\d+⟧)")
NOTE = re.compile(r"[（(](?:填|写|选填|保留|结果保留|计算结果|不计|不考虑|忽略|单选|多选|均|用题中|用.{1,20}表示|可能用到|已知|取)[^（）()]*(?:[（(][^（）()]*[）)][^（）()]*)*[）)]")
CJKSYM = "“”‘’…—℃①②③④⑤⑥⑦⑧⑨⑩ⅠⅡⅢⅣⅤⅥⅦⅧ★▲△"
OPT = re.compile(r"^\s*([A-H])\s*[．.、]\s*(.*)$")


# ---------------------------------------------------------------- 行内标记
def longcols(R): return {j for r in R[1:] for j, c in enumerate(r) if width(c) > 16 and "![" not in c}


def tokens(s, st0=None):
    """→ [(类型, 内容, 状态)]，两种输出格式共用。"""
    st, out, held = dict(st0 or {}), [], []
    s = pm.DOLLAR.sub(lambda m: held.append(m[0]) or f"\ue000{len(held) - 1}\ue001", s)       # 公式先收起，作答说明的识别不受公式里的括号影响
    s = re.sub("(?<=\ue001) = (?=[\\d\ue000−-])", "\u00a0=\u00a0", s); s = re.sub(r"(?<=\d) (?=[A-Za-zΩμ℃°])", "\u00a0", s)      # “m = 2 kg”不在中间换行
    if "<k>" not in s and not st.get("k"): s = NOTE.sub(lambda m: "<k>" + m.group() + "</k>", s)
    s = re.sub("\ue000(\\d+)\ue001", lambda m: held[int(m[1])], s)
    for t in TOK.split(s):
        if not t: continue
        m = re.fullmatch(r"<(/?)(i|b|k|em|u|h)>", t)
        if m: st = {**st, m.group(2): not m.group(1)}
        elif t[0] == "$" and len(t) > 2 and t[-1] == "$":
            R = pm.parse(t[1:-1]); out.append(("math", R, st))
        elif t[:2] in ("_{", "^{"): out.append(("sub" if t[0] == "_" else "sup", t[2:-1].replace("-", "−"), st))
        elif re.fullmatch(r"\^[-−+]?\d+", t): out.append(("sup", t[1:].replace("-", "−"), st))
        elif t == "▲": out.append(("blank", "", st))
        elif t[0] == "⟦": out.append(("blank", int(t[1:-1]), st))
        elif t[:2] == "![": out.append(("img", IMG.fullmatch(t).groups(), st))
        else: out.append(("text", t.replace("\\$", "$"), st))
    return out


def width(s, z=12):
    """以“字”为单位估算宽度。"""
    w = 0
    for k, v, _ in tokens(s):
        if k == "img": w += float(v[2] or 3) * 28.35 / z
        elif k == "blank": w += v or 3.4
        elif k == "math": w += pm.width(v)
        else: w += sum(1 if ord(c) > 0x2E00 or c in CJKSYM else .5 for c in v) * (.65 if k in ("sub", "sup") else 1)
    return w


def edition(src, teacher):
    """从同一份源文件取出学生版或教师版。"""
    out, only = [], None
    for l in src.split("\n"):
        s = l.strip()
        if s in ("%t{", "%s{"): only = s[1]; continue
        if s in ("%t}", "%s}"): only = None; continue
        m = re.match(r"%([ts])\s+(.*)$", s); who = only or (m and m.group(1))
        if who and (who == "t") != teacher: continue
        if m: l = m.group(2)
        if teacher and re.match(r"%space\s", s): continue
        def f(m):
            a, n = m.group(1), m.group(2)
            if teacher: return f"<b>{a}</b>" if width(a) > 14 else f"<u>\u2002<b>{a}</b>\u2002</u>"
            return f"⟦{n}⟧" if n else "▲"
        out.append(re.sub(r"\[\[(.+?)(?:\|\|(\d+))?\]\](?!\])", f, l))
    if only: sys.exit(f"%{only}{{ 没有对应的 %{only}}}")
    return "\n".join(out)


# ---------------------------------------------------------------- 版面解析：源文本 → 块列表
def parse(L, W, z=12, hang=1.5):
    """W：可用宽度（字）。"""
    B, i = [], 0
    while i < len(L):
        s = L[i].strip()
        if not s: i += 1; continue
        if (m := re.fullmatch(r"%space\s+(\d+)", s)): B.append(dict(t="space", n=int(m.group(1)))); i += 1; continue
        if s[0] == "%" and re.match(r"%[a-z]+", s):
            k, _, v = s[1:].partition(" ")
            if k not in ("secret", "title", "subject", "id", "intro", "note"): sys.exit(f"不认识的卷头标记：{s[:20]}")
            if k == "note" and not any(x.get("k") == "notice" for x in B): B.append(dict(t="head", k="notice", s="考生注意："))
            B.append(dict(t="head", k=k, s=v.strip())); i += 1; continue
        if s == "---": B.append(dict(t="page")); i += 1; continue
        if s.startswith(":::"):
            G = [m.groups() for m in IMG.finditer(s)]; j = i + 1
            while j < len(L) and L[j].strip() != ":::": j += 1
            if not G or j >= len(L): sys.exit(f"图文并排块写法有误（要有图，且以单独一行 ::: 结束）：{s}")
            w = max(float(g[2] or 4.5) for g in G); sub, hang = parse(L[i + 1:j], W - w * 28.35 / z - 1, z, hang); B.append(dict(t="side", imgs=G, w=w, body=sub)); i = j + 1; continue
        if s[0] == "|" and i + 1 < len(L) and re.match(r"^\s*\|[\s:|-]+\|\s*$", L[i + 1]):
            R = []
            while i < len(L) and L[i].lstrip().startswith("|"): R.append([c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|(?![^$|]*\$(?:[^$]*\$[^$]*\$)*[^$]*$)" if L[i].count("$") % 2 else r"(?<!\\)\|", re.sub(r"^\||\|$", "", L[i].strip()))]); i += 1
            R.pop(1); B.append(dict(t="table", rows=R[1:] if not any(R[0]) else R)); continue
        O = []
        while i + len(O) < len(L) and (m := OPT.match(L[i + len(O)])) and m[1] == "ABCDEFGH"[len(O)]: O.append(m)
        if len(O) > 1:
            it = [m.group(2) for m in O]; n = len(O); A = W - hang; pics = [bool(re.fullmatch(r"\s*" + IMG.pattern + r"\s*", x)) for x in it]
            if all(pics): B.append(dict(t="figs", imgs=[(f"\ue002{m[1]}",) + IMG.search(m[2]).groups()[1:] for m in O], opt=True, ind=hang)); i += n; continue
            ws = [width(x, z) + 1.4 for x in it]; c = 1 if any(pics) else n if n <= 5 and max(ws) <= A / n - .3 else 2 if n in (4, 6) and max(ws) <= A / 2 - .3 else 1
            B.append(dict(t="opts", items=[f"{m.group(1)}. {m.group(2)}" for m in O], cols=c, ind=hang)); i += n; continue
        i += 1
        if s.startswith("## "):
            m = re.match(r"^(.*?)([（(].*)?$", s[3:]); B.append(dict(t="part", s=s[3:]) if s.endswith("部分") else dict(t="big", a=m.group(1), b=m.group(2) or "")); hang = 1.5
        elif s.startswith("# "): B.append(dict(t="title", s=s[2:]))
        elif s.startswith("> "): B.append(dict(t="p", s=f"<k>{s[2:]}</k>", ind=hang, first=0))
        elif s.startswith("@ "): a, _, b = s[2:].partition("｜"); B.append(dict(t="eqn", a=a.strip(), b=b.strip(), ind=hang))
        elif IMG.search(s) and not IMG.sub("", s).strip(): B.append(dict(t="figs", imgs=[m.groups() for m in IMG.finditer(s)]))
        else:
            m = re.match(r"^(\d{1,2})\s*[．.、]\s*(?!\d)(.*)$", s); r = re.match(r"^([ⅠⅡⅢⅣ])\s*[．.、]?\s*(.*)$", s); h = re.match(r"^[（(](\d+)[）)]\s*(.*)$", s); c = re.match(r"^([①②③④⑤⑥⑦⑧])\s*(.*)$", s)
            if m: hang = 1.5; B.append(dict(t="p", s=f"{m.group(1)}. {m.group(2)}", ind=1.5, first=-(1.05 if len(m.group(1)) == 1 else 1.5), q=True))
            elif r: hang = 1.5; B.append(dict(t="p", s=f"{r.group(1)}. {r.group(2)}", ind=1.5, first=0))
            elif h: hang = 3.5; B.append(dict(t="p", s=f"（{h.group(1)}）{h.group(2)}", ind=3.5, first=-2.0, h=True))
            elif c: hang = 4.6; B.append(dict(t="p", s=f"{c.group(1)}{c.group(2)}", ind=4.6, first=-1.1))
            else: B.append(dict(t="p", s=s, ind=hang, first=0))
            if (q := re.search(r"\s*｜\s*([（(][^（）()]*分[）)])\s*$", B[-1]["s"])): B[-1].update(s=B[-1]["s"][:q.start()], score=q[1])
    return B, hang


DRAFT = []      # --draft 时收集缺图，用空框占位


def blank(f):
    from PIL import Image, ImageDraw
    n = os.path.join(tempfile.gettempdir(), "nbphysics-缺图.png"); im = Image.new("L", (600, 400), 255); ImageDraw.Draw(im).rectangle((3, 3, 596, 396), outline=120, width=3); im.save(n, dpi=(300, 300)); DRAFT.append(os.path.basename(f)); return n


def find(f, base):
    f = f if os.path.isabs(f) else os.path.join(base, f)
    if not os.path.exists(f) and DRAFT: return blank(f)
    if not os.path.exists(f): sys.exit(f"找不到图片：{f}（文件名带“待改”的是未通过检查的草图，不能入卷）" if not os.path.exists(f.replace(".png", ".待改.png")) else f"图片 {f} 还只有“待改”草图，先按 draw.py 的提示改好")
    return f


def png_cm(f):
    """图片自身的物理宽度(cm)；读不到 dpi 时返回 None。"""
    b = open(f, "rb").read(4096)
    if b[:8] != b"\x89PNG\r\n\x1a\n": return None
    w = struct.unpack(">I", b[16:20])[0]; k = b.find(b"pHYs"); return w / struct.unpack(">I", b[k + 4:k + 8])[0] * 100 if k > 0 else None


# ---------------------------------------------------------------- PDF（HTML → 无界面浏览器打印）
class Html:
    def __init__(s, st, base, footer): s.st, s.base, s.footer = st, base, footer; s.W = 595.3 - st["l"] - st["r"]; s.z = st["size"]

    def img(s, g, maxcm=None, cls=""):
        f = find(g[1], s.base); cm = float(g[2]) if g[2] else png_cm(f) or 7; cm = min(cm, maxcm or s.W / 28.35); e = f.rsplit(".", 1)[-1].lower()
        return f'<img class="{cls}" style="width:{cm:.2f}cm" src="data:image/{dict(svg="svg+xml", jpg="jpeg").get(e, e)};base64,{base64.b64encode(open(f, "rb").read()).decode()}">'

    def rich(s, t, st0=None):
        o = ""
        for k, v, st in tokens(t, st0):
            if k == "text": x = re.sub("[ⅠⅡⅢⅣ]", lambda m: {"Ⅰ": "I", "Ⅱ": "II", "Ⅲ": "III", "Ⅳ": "IV"}[m[0]], html.escape(v))
            elif k in ("sub", "sup"): x = f"<{k}>{html.escape(v)}</{k}>"
            elif k == "math": x = f'<span class="m">{pm.to_html(v)}</span>' if pm.width(v) < 6 else pm.to_html(v)
            elif k == "blank": x = '<span class="u1"></span>' * v if v else '<span class="bk">▲</span>'
            elif k == "img": x = s.img(v, cls="in")
            for f, tag in (("em", "em"), ("k", 'span class="k"'), ("h", 'span class="h"'), ("i", "i"), ("b", "b"), ("u", "u")):
                if st.get(f): x = f"<{tag}>{x}</{tag.split()[0]}>"
            o += x
        # 空格线、短公式与紧跟的标点不拆开
        return re.sub(r'(<span class="(?:bk">▲|u1">)</span>)((?:</u>)?)([，。；：、,;.）])', r'<span class="nw">\1\3</span>\2', o)

    def cap(s, t):
        if not t: return ""
        return f'<figcaption class="{"ol" if t[0] == chr(0xE002) else ""}">{s.rich(t.lstrip(chr(0xE002)))}</figcaption>'

    def blocks(s, B, W):
        o = []
        for b in B:
            t = b["t"]
            if t == "p": o.append(f'<p style="margin-left:{b["ind"]}em;text-indent:{b["first"]}em"{" class=fr" if b.get("score") else ""}>{s.rich(b["s"])}{"<span class=sc>" + b["score"] + "</span>" if b.get("score") else ""}</p>')
            elif t == "opts": c = b["cols"]; o.append(f'<div class="op" style="margin-left:{b["ind"]}em;grid-template-columns:repeat({c},1fr)">' + "".join(f'<div>{s.rich(x)}</div>' for x in b["items"]) + "</div>")
            elif t == "eqn": o.append(f'<p class="eqn" style="margin-left:{b["ind"]}em"><span>{s.rich(b["a"])}</span><span>{s.rich(b["b"])}</span></p>')
            elif t == "figs": o.append(f'<div class="figs" style="margin-left:{b.get("ind", 0)}em">' + "".join(f'<figure>{s.img(g, W / 28.35 / len(b["imgs"]) - .2)}{s.cap(g[0])}</figure>' for g in b["imgs"]) + "</div>")
            elif t == "side": o.append(f'<div class="side"><div class="sb">{s.blocks(b["body"], W - b["w"] * 28.35)}</div><div class="sf">' + "".join(f'<figure>{s.img(g if g[2] else (g[0], g[1], str(b["w"])))}{s.cap(g[0])}</figure>' for g in b["imgs"]) + "</div></div>")
            elif t == "table": o.append("<table>" + "".join("<tr>" + "".join(f'<td class="{"l" if a and j in longcols(b["rows"]) else ""}{" nw" if width(c) <= 6 else ""}">{s.rich(c)}</td>' for j, c in enumerate(r)) + "</tr>" for a, r in enumerate(b["rows"])) + "</table>")
            elif t == "title": o.append(f'<h1 class="t">{s.rich(b["s"])}</h1>')
            elif t == "part": o.append(f'<h2 class="part">{s.rich(b["s"])}</h2>')
            elif t == "big": o.append(f'<p class="big"><span class="h">{s.rich(b["a"])}</span><span class="k">{s.rich(b["b"], {"k": True})}</span></p>')
            elif t == "space": o.append(f'<div style="height:{b["n"] * s.st["pitch"]}pt;break-before:avoid;break-inside:avoid"></div>')
            elif t == "page": o.append('<div style="break-after:page"></div>')
            elif t == "head":
                k, x = b["k"], b["s"]
                o.append({"secret": lambda: f'<p class="h" style="font-size:12.5pt;line-height:19pt">{x}</p>', "title": lambda: f'<h1 class="tt">{re.sub("选考|学考", lambda m: f"<span class=h>{m[0]}</span>", s.rich(x))}</h1>', "subject": lambda: f'<h1 class="sj">{("　　" if len(x) < 4 else "").join(x)}</h1>',
                          "id": lambda: '<p style="margin-left:2em;line-height:17pt">姓名<u class="ln" style="width:11.8em"></u><span style="display:inline-block;width:7.4em"></span>准考证号<u class="ln" style="width:11.8em"></u></p>', "intro": lambda: f'<p style="text-indent:2em;margin-bottom:14pt;line-height:16.5pt">{s.rich(x)}</p>',
                          "notice": lambda: f'<p class="h" style="line-height:16.5pt">{x}</p>', "note": lambda: f'<p class="k" style="text-indent:2em;line-height:16.5pt">{s.rich(x, {"k": True})}</p>'}[k]())
        return "\n".join(o)

    def page(s, B):
        st = s.st; z, p = s.z, st["pitch"]
        name = next((b["s"] for b in B if b["t"] == "title" or b["t"] == "head" and b["k"] == "title"), "物理试题"); name = html.escape(re.sub(r"<[^>]+>|[{}^_$]", "", name))
        return f'''<!DOCTYPE html><html lang="zh-CN"><meta charset="utf-8"><title>{name}</title><style>
@font-face{{font-family:Sym;src:local("Songti SC"),local("STSong"),local("SimSun"),local("Noto Serif CJK SC");unicode-range:U+2014,U+2018-201D,U+2026,U+2103,U+2160-217F,U+2460-24FF,U+25A0-25FF,U+2605}}
@font-face{{font-family:SymK;src:local("Kaiti SC"),local("STKaiti"),local("KaiTi");unicode-range:U+2014,U+2018-201D,U+2026}}
@page{{size:A4;margin:{st["top"]}pt {st["r"]}pt {st["bottom"]}pt {st["l"]}pt;@bottom-center{{content:"{s.footer}　　第" counter(page) "页（共" counter(pages) "页）";font:{z * .96}pt "Times New Roman","Songti SC",SimSun;vertical-align:top;padding-top:9pt}}}}
*{{box-sizing:border-box}}body{{margin:0;font:{z}pt/{p}pt Sym,"Times New Roman","Songti SC","STSong",SimSun,"Noto Serif CJK SC";text-align:justify;text-autospace:normal;font-variant-ligatures:none;line-break:strict}}
p{{margin:0;orphans:2;widows:2}}sub,sup{{font-size:.66em;line-height:0;font-style:normal}}sub{{vertical-align:-.24em}}sup{{vertical-align:.42em}}.m{{white-space:nowrap}}
.k{{font-family:SymK,"Times New Roman","Kaiti SC","STKaiti",KaiTi}}.h{{font-family:"Times New Roman","Heiti SC","STHeiti",SimHei,"Noto Sans CJK SC";font-weight:normal}}p.h,h1.sj,h2,h1.t{{font-family:"Times New Roman","Heiti SC","STHeiti",SimHei,"Noto Sans CJK SC"}}
em{{font-style:normal;text-emphasis:filled dot;text-emphasis-position:under right;-webkit-text-emphasis:filled dot;-webkit-text-emphasis-position:under right}}
.bk{{display:inline-block;width:3.2em;text-align:center;border-bottom:.6pt solid #000;line-height:1.05;text-indent:0;margin:0 .1em}}.u1{{display:inline-block;width:1em;height:1.02em;border-bottom:.6pt solid #000;vertical-align:-.22em}}
h1.tt{{font-size:20pt;font-weight:normal;line-height:28pt;text-align:center;margin:0}}h1.sj{{font-size:22pt;font-weight:normal;line-height:34pt;text-align:center;margin:0}}h1.t{{font-size:15pt;font-weight:normal;text-align:center;margin:4pt 0 8pt;line-height:22pt}}h2.part{{font-size:14.5pt;font-weight:normal;text-align:center;margin:14pt 0 3pt;break-after:avoid}}.big{{break-after:avoid}}
.nw{{white-space:nowrap}}.ln{{display:inline-block;border-bottom:.6pt solid #000;text-decoration:none;height:.95em}}.op{{display:grid;text-align:left;break-inside:avoid}}.op>div{{padding-left:1.35em;text-indent:-1.35em}}.op>div *{{text-indent:0}}
.eqn{{display:flex;justify-content:space-between;text-align:left;break-inside:avoid}}.eqn>span:last-child{{white-space:nowrap;padding-left:1em}}
p.fr{{display:flow-root}}.sc{{float:right;text-indent:0;white-space:nowrap;padding-left:1em}}
.figs{{display:flex;justify-content:space-evenly;align-items:flex-end;margin:4pt 0;break-inside:avoid}}figure{{margin:0;text-align:center;line-height:1;text-indent:0}}figure img{{display:block;margin:0 auto}}figcaption{{font-size:.96em;line-height:16pt;padding-top:1pt}}figcaption.ol{{font-size:1em}}img.in{{vertical-align:middle}}
.side{{display:flex;align-items:center;break-inside:avoid}}.sb{{flex:1;padding-right:1em}}.sf figure+figure{{margin-top:6pt}}
table{{border-collapse:collapse;margin:4pt auto;line-height:16pt;break-inside:avoid}}td{{border:.6pt solid #000;padding:1.5pt 7pt;text-align:center;text-indent:0}}td.l{{text-align:left}}
{pm.CSS}
</style><body>{s.blocks(B, s.W)}</body></html>'''


def browser():
    C = [os.environ.get("NB_BROWSER", "")] + ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge", "/Applications/Chromium.app/Contents/MacOS/Chromium"] + [os.path.join(os.environ.get(v, ""), p) for v in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA") for p in (r"Google\Chrome\Application\chrome.exe", r"Microsoft\Edge\Application\msedge.exe")] + [shutil.which(x) or "" for x in ("google-chrome", "chromium", "chromium-browser", "chrome", "microsoft-edge")]
    return next((c for c in C if c and os.path.exists(c)), None)


def to_pdf(doc, out):
    b = browser()
    if not b: h = os.path.splitext(out)[0] + ".html"; open(h, "w", encoding="utf-8").write(doc); print(f"未找到 Chrome/Edge，已改为生成 {h}，请用浏览器打开后打印为 PDF（边距选“默认”，关闭页眉页脚）"); return
    if os.path.exists(out): os.remove(out)
    with tempfile.TemporaryDirectory() as d:
        h = os.path.join(d, "p.html"); open(h, "w", encoding="utf-8").write(doc)
        r = subprocess.run([b, "--headless=new", "--disable-gpu", "--no-first-run", "--no-pdf-header-footer", f"--user-data-dir={d}/u", f"--print-to-pdf={os.path.abspath(out)}", "file://" + h], capture_output=True, text=True, timeout=120)
    print(f"已生成 {out}") if os.path.exists(out) else sys.exit("PDF 生成失败：" + r.stderr[-400:])


# ---------------------------------------------------------------- Word
def to_docx(B, out, st, base, footer):
    try:
        from docx import Document
        from docx.enum.table import WD_TABLE_ALIGNMENT as TA, WD_CELL_VERTICAL_ALIGNMENT as VA
        from docx.enum.text import WD_ALIGN_PARAGRAPH as AL, WD_BREAK, WD_LINE_SPACING as LS, WD_TAB_ALIGNMENT as TB
        from docx.oxml import OxmlElement as OE
        from docx.oxml.ns import qn
        from docx.shared import Cm, Pt
    except ImportError: sys.exit("需要 python-docx：pip install python-docx")
    from lxml import etree
    from docx.oxml import parse_xml
    z, pitch = st["size"], st["pitch"]; FW = 595.3 - st["l"] - st["r"]

    def el(tag, **k):
        e = OE("w:" + tag); [e.set(qn("w:" + a), str(v)) for a, v in k.items()]; return e

    def run(p, t, s=None, size=None):
        s = s or {}; r = None
        for x in re.split(f"([{CJKSYM}]+)", t):
            if not x: continue
            r = p.add_run(x); r.font.size = Pt(size or z); r.font.name = "Times New Roman"; f = r._r.get_or_add_rPr().get_or_add_rFonts(); f.set(qn("w:hAnsi"), "Times New Roman"); f.set(qn("w:cs"), "Times New Roman"); f.set(qn("w:eastAsia"), "黑体" if s.get("h") else "楷体" if s.get("k") else "宋体")
            if x[0] in CJKSYM: f.set(qn("w:hint"), "eastAsia")
            r.italic = s.get("i") or None; r.bold = s.get("b") or None; r.underline = s.get("u") or None
            if s.get("em"): r._r.get_or_add_rPr().append(el("em", val="dot"))
        return r

    def math(p, R, s, size):
        """简单公式排成普通文字（斜体加上下标），其余写成 Word 可编辑公式。"""
        if not pm.simple(R): p._p.append(parse_xml(etree.tostring(pm.to_omml(R, int((size or z) * 2))))); return pm.tall(R)
        def go(R, lv=0, top=True):
            for j, n in enumerate(R):
                k = n[0]; un = j == 0 or R[j - 1][0] == "op" or lv
                def w(t, it=False, l=lv):
                    r = run(p, t, {**s, "i": it}, size)
                    if r is not None and l: setattr(r.font, "subscript" if l < 0 else "superscript", True)
                if k == "i": w(n[1], True)
                elif k == "b": w(n[1], True)
                elif k in ("n", "num", "sp"): w(n[1])
                elif k == "fn": w(n[1] + "\u2009")
                elif k == "op": w(n[1] if un or not pm._spaced(n) else f"\u2009{n[1]}\u2009")
                elif k == "unit": w("\u2009"); [w(t, False, 1 if u else 0) for t, u in n[1]]
                elif k == "grp": go(n[1], lv)
                elif k == "scr":
                    go([n[1]], lv); pr = n[3] and all(x[1].strip("′") == "" for x in n[3])
                    if n[2]: go(n[2], -1)
                    if pr: w("".join(x[1] for x in n[3]))
                    if n[3] and not pr: go(n[3], 1)
        go(R); return False

    def pic(p, g, maxcm):
        f = find(g[1], base); r = p.add_run(); pc = r.add_picture(f, width=Cm(float(g[2]))) if g[2] else r.add_picture(f)
        if pc.width > Cm(maxcm): k = Cm(maxcm) / pc.width; pc.width = int(pc.width * k); pc.height = int(pc.height * k)

    def rich(p, t, s0=None, size=None, maxcm=17.):
        tall = False
        for k, v, s in tokens(t, s0):
            if k == "text": run(p, v, s, size)
            elif k == "sub": run(p, v, s, size).font.subscript = True
            elif k == "sup": run(p, v, s, size).font.superscript = True
            elif k == "math": tall = math(p, v, s, size) or tall
            elif k == "blank": [run(p, x, {**s, "u": True}, size) for x in (("\u3000" * v,) if v else ("\u00a0" * 5, "▲", "\u00a0" * 5))]; p.alignment = AL.LEFT if v else p.alignment
            elif k == "img": pic(p, v, maxcm); tall = True
        if tall: p.paragraph_format.line_spacing_rule = LS.AT_LEAST; p.paragraph_format.line_spacing = Pt(pitch)
        return p

    d = Document(); sec = d.sections[0]; sec.page_width, sec.page_height = Pt(595.3), Pt(841.9); sec.left_margin, sec.right_margin = Pt(st["l"]), Pt(st["r"]); sec.top_margin, sec.bottom_margin = Pt(st["top"]), Pt(st["bottom"]); sec.footer_distance = Pt(30)
    N = d.styles["Normal"]; N.font.name = "Times New Roman"; N.font.size = Pt(z); N.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体"); N.paragraph_format.space_after = Pt(0); N.paragraph_format.line_spacing_rule = LS.AT_LEAST; N.paragraph_format.line_spacing = Pt(pitch)
    fp = sec.footer.paragraphs[0]; fp.alignment = AL.CENTER; run(fp, (footer + "　　" if footer else "") + "第")
    for code, tail in (("PAGE", "页（共"), ("NUMPAGES", "页）")):
        for typ in ("begin", None, "end"):
            r = fp.add_run(); r.font.size = Pt(z); r.font.name = "Times New Roman"
            if typ: r._r.append(el("fldChar", fldCharType=typ))
            else: e = OE("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = f" {code} "; r._r.append(e)
        run(fp, tail)

    def table(box, r, c): t = box.add_table(rows=r, cols=c) if not hasattr(box, "_tc") else box.add_table(r, c); t.alignment = TA.CENTER; return t

    def border(t):
        pr = t._tbl.tblPr; e = OE("w:tblBorders"); [e.append(el(k, val="single", sz=5, space=0, color="000000")) for k in ("top", "left", "bottom", "right", "insideH", "insideV")]
        nx = next((x for x in pr if x.tag in {qn("w:" + k) for k in ("shd", "tblLayout", "tblCellMar", "tblLook")}), None); pr.append(e) if nx is None else nx.addprevious(e)

    def cap(p, t): p.alignment = AL.CENTER; rich(p, t.lstrip("\ue002"), None, z if t[:1] == "\ue002" else z - .5)
    def loose(p): p.paragraph_format.line_spacing_rule = LS.SINGLE; return p

    def render(B, box, W):
        first = [box.paragraphs[0]] if hasattr(box, "_tc") else []
        def para(al=AL.JUSTIFY): p = first.pop() if first else box.add_paragraph(); p.alignment = al; return p
        for b in B:
            t = b["t"]
            if t == "p": p = para(); p.paragraph_format.left_indent = Pt(b["ind"] * z); p.paragraph_format.first_line_indent = Pt(b["first"] * z); rich(p, b["s"]); b.get("score") and (p.paragraph_format.tab_stops.add_tab_stop(Pt(W), TB.RIGHT), p.add_run("\t"), run(p, b["score"]))
            elif t == "opts":
                c = b["cols"]; A = W - b["ind"] * z
                for k in range(0, len(b["items"]), c):
                    p = para(AL.LEFT); pf = p.paragraph_format; pf.left_indent = Pt((b["ind"] + (0 if c > 1 else 1.35)) * z); pf.first_line_indent = Pt(0 if c > 1 else -1.35 * z); [pf.tab_stops.add_tab_stop(Pt(b["ind"] * z + A / c * (j + 1))) for j in range(c - 1)]
                    for j, x in enumerate(b["items"][k:k + c]): j and p.add_run("\t"); rich(p, x)
            elif t == "eqn":
                p = para(AL.LEFT); p.paragraph_format.left_indent = Pt(b["ind"] * z); p.paragraph_format.tab_stops.add_tab_stop(Pt(W), TB.RIGHT); rich(p, b["a"])
                if b["b"]: p.add_run("\t"); rich(p, b["b"])
            elif t == "figs":
                g = b["imgs"]; mx = W / 28.35 / len(g) - .3
                if len(g) == 1:
                    p = loose(para(AL.CENTER)); pic(p, g[0], mx)
                    if g[0][0]: p.paragraph_format.keep_with_next = True; cap(para(), g[0][0])
                else:
                    T = table(box, 2, len(g))
                    for k, x in enumerate(g): p = loose(T.cell(0, k).paragraphs[0]); p.alignment = AL.CENTER; p.paragraph_format.keep_with_next = True; T.cell(0, k).vertical_alignment = VA.BOTTOM; pic(p, x, mx); cap(T.cell(1, k).paragraphs[0], x[0])
            elif t == "side":
                w = b["w"] * 28.35; T = table(box, 1, 2); T.autofit = False; l, r = T.rows[0].cells; l.width, r.width = Pt(W - w - 8), Pt(w + 8); T.columns[0].width, T.columns[1].width = l.width, r.width; l.vertical_alignment = r.vertical_alignment = VA.CENTER; pr = T._tbl.tblPr; m = OE("w:tblCellMar"); [m.append(el(k, w=0, type="dxa")) for k in ("left", "right")]
                nx = pr.find(qn("w:tblLook")); pr.append(m) if nx is None else nx.addprevious(m); render(b["body"], l, W - w - 14)
                for j, g in enumerate(b["imgs"]): p = loose(r.paragraphs[0] if j == 0 else r.add_paragraph()); p.alignment = AL.CENTER; pic(p, g if g[2] else (g[0], g[1], str(b["w"])), b["w"]); g[0] and cap(r.add_paragraph(), g[0])
            elif t == "table":
                R = b["rows"]; n = max(map(len, R)); T = table(box, len(R), n); border(T); T.autofit = False
                w = [max([(width(r[c]) if "![" not in r[c] else 14) for r in R if c < len(r)] + [2]) * z * 1.04 + 14 for c in range(n)]      # 按内容算列宽，写死，避免各软件自动调整不一致
                if sum(w) > W:
                    keep = [x if x <= W / n * .8 else 0 for x in w]; rest = sum(x for x, k in zip(w, keep) if not k); w = [k or x * (W - sum(keep)) / rest for x, k in zip(w, keep)]
                for c in range(n):
                    T.columns[c].width = Pt(w[c])
                    for q in T.columns[c].cells: q.width = Pt(w[c])
                for a, r in enumerate(R):
                    for c in range(n): x = r[c] if c < len(r) else ""; q = T.cell(a, c); q.vertical_alignment = VA.CENTER; p = q.paragraphs[0]; p.paragraph_format.line_spacing_rule = LS.AT_LEAST; p.paragraph_format.line_spacing = Pt(16); p.alignment = AL.LEFT if a and c in longcols(R) else AL.CENTER; rich(p, x, None, None, W / 28.35 / n - .4)
            elif t in ("title", "part"): p = para(AL.CENTER); p.paragraph_format.space_before = Pt(12 if t == "part" else 4); p.paragraph_format.space_after = Pt(4); p.paragraph_format.keep_with_next = True; rich(p, b["s"], {"h": True}, 14.5)
            elif t == "big": p = para(); p.paragraph_format.keep_with_next = True; rich(p, b["a"], {"h": True}); rich(p, b["b"], {"k": True})
            elif t == "space":
                if getattr(box, "paragraphs", None): box.paragraphs[-1].paragraph_format.keep_with_next = True      # 设问与作答空白不分页
                for q in [para() for _ in range(b["n"])][:-1]: q.paragraph_format.keep_with_next = True
            elif t == "page": para().add_run().add_break(WD_BREAK.PAGE)
            elif t == "head":
                k, x = b["k"], b["s"]; p = para(); pf = p.paragraph_format
                if k in ("intro", "notice", "note", "id"): pf.line_spacing = Pt(16.5)
                if k == "secret": rich(p, x, {"h": True}, 12.5)
                elif k == "title": p.alignment = AL.CENTER; pf.line_spacing = Pt(28); rich(p, re.sub("(选考|学考)", r"<h>\1</h>", x), None, 20)
                elif k == "subject": p.alignment = AL.CENTER; pf.line_spacing = Pt(34); run(p, ("　　" if len(x) < 4 else "").join(x), {"h": True}, 22)
                elif k == "id": pf.left_indent = Pt(2 * z); run(p, "姓名"); run(p, "\u3000" * 11, {"u": True}); run(p, "\u3000" * 7); run(p, "准考证号"); run(p, "\u3000" * 11, {"u": True})
                elif k == "intro": pf.first_line_indent = Pt(2 * z); pf.space_after = Pt(14); rich(p, x)
                elif k == "notice": rich(p, x, {"h": True})
                elif k == "note": pf.first_line_indent = Pt(2 * z); rich(p, x, {"k": True})
    render(B, d, FW); d.save(out); print(f"已生成 {out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("src"); ap.add_argument("-o", "--out", nargs="+", required=True); ap.add_argument("--style", choices=list(STYLES), default="zhejiang"); ap.add_argument("--footer", default="物理（选考）试题"); ap.add_argument("--edition", choices=["student", "teacher"]); ap.add_argument("--draft", action="store_true", help="缺图时先用空框占位，便于看版面"); a = ap.parse_args()
    if a.draft: DRAFT.append("")
    st = STYLES[a.style]; base = os.path.dirname(os.path.abspath(a.src)); src = open(a.src, encoding="utf-8").read()
    two = bool(re.search(r"(?m)^\s*%[ts](?:\{|\s)|\[\[.+?\]\]", src))
    for o in a.out:
        t = a.edition == "teacher" if a.edition else bool(re.search(r"教师|答案|teacher", os.path.basename(o), re.I)); foot = a.footer + ("　教师版" if t and two else "")
        try: B, _ = parse((edition(src, t) if two else src).split("\n"), (595.3 - st["l"] - st["r"]) / st["size"], st["size"]); doc = Html(st, base, foot).page(B) if not o.lower().endswith(".docx") else None
        except pm.Bad as e: sys.exit(f"公式写法有误：{e}")
        if two: print("教师版（含答案）：" if t else "学生版（不含答案）：", end="")
        if o.lower().endswith(".pdf"): to_pdf(doc, o)
        elif o.lower().endswith(".docx"): to_docx(B, o, st, base, foot)
        elif o.lower().endswith(".html"): open(o, "w", encoding="utf-8").write(doc); print(f"已生成 {o}")
        else: sys.exit(f"不支持的输出格式：{o}")
    if any(DRAFT): print("缺图，暂用空框占位，不能交付：" + "、".join(sorted(set(DRAFT) - {""})))


if __name__ == "__main__": main()
