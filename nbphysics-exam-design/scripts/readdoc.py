#!/usr/bin/env python3
"""读取试卷、文献：docx / pdf / md / txt → 纯文本，公式写成 $…$（与本 Skill 的公式写法相同，可直接再用）。
  python readdoc.py 文件 [-o 输出.txt] [--img 文件夹]      --img 把 docx 里的图片导出，文件名与文中 [图image3.png] 对应
docx 里的 MathType 公式、Word 公式都能读；pdf 标出 _{下标}、^{上标}，分式会散成几行，要看原页图像。
.doc 先转换：textutil -convert docx 文件.doc（macOS）。"""
import os, re, sys, zipfile
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"; M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"; R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
V = "{urn:schemas-microsoft-com:vml}"; A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"; O = "{urn:schemas-microsoft-com:office:office}"


def _math(e):
    """Word 公式 → $…$ 写法"""
    t = e.tag
    if t == M + "r":
        s = "".join(x.text or "" for x in e.findall(M + "t")); p = e.find(M + "rPr"); y = p.find(M + "sty") if p is not None else None
        return rf"\mathrm{{{s}}}" if y is not None and y.get(M + "val") == "p" and re.fullmatch(r"[A-Za-z]{2,}", s) else s
    def g(n): x = e.find(M + n); return _math(x) if x is not None else ""
    if t == M + "f": return rf"\frac{{{g('num')}}}{{{g('den')}}}"
    if t == M + "sSub": return f"{g('e')}_{{{g('sub')}}}"
    if t == M + "sSup": return f"{g('e')}^{{{g('sup')}}}"
    if t == M + "sSubSup": return f"{g('e')}_{{{g('sub')}}}^{{{g('sup')}}}"
    if t == M + "sPre": return f"{{}}_{{{g('sub')}}}^{{{g('sup')}}}{g('e')}"
    if t == M + "rad": d = g("deg"); return rf"\sqrt[{d}]{{{g('e')}}}" if d else rf"\sqrt{{{g('e')}}}"
    if t == M + "d":
        pr = e.find(M + "dPr"); b = pr.find(M + "begChr") if pr is not None else None; c = pr.find(M + "endChr") if pr is not None else None
        return ("(" if b is None else b.get(M + "val") or "") + ",".join(_math(x) for x in e.findall(M + "e")) + (")" if c is None else c.get(M + "val") or "")
    if t == M + "acc": c = e.find(f"{M}accPr/{M}chr"); return {"\u20d7": r"\vec", "\u0305": r"\bar", "\u0304": r"\bar", "\u0307": r"\dot"}.get(c.get(M + "val") if c is not None else "", r"\hat") + f"{{{g('e')}}}"
    if t == M + "bar": return rf"\bar{{{g('e')}}}"
    if t == M + "eqArr": return r"\begin{cases}" + r" \\ ".join(_math(x) for x in e.findall(M + "e")) + r"\end{cases}"
    return "".join(_math(c) for c in e if not c.tag.endswith("Pr"))


class Docx:
    def __init__(s, path):
        s.z = zipfile.ZipFile(path); n = "word/_rels/document.xml.rels"; s.rel = {r.get("Id"): r.get("Target") for r in ET.fromstring(s.z.read(n))} if n in s.z.namelist() else {}; s.bad = 0
    def obj(s, e):
        o, im = e.find(".//" + O + "OLEObject"), e.find(".//" + V + "imagedata")
        if o is not None:
            import mtef
            try:
                t = mtef.to_latex(s.z.read("word/" + s.rel[o.get(R + "id")]))
                if t is not None: return f"${t}$"
            except Exception: s.bad += 1
        return f"[图{os.path.basename(s.rel.get(im.get(R + 'id'), '?'))}]" if im is not None else ""
    def run(s, r):
        pr = r.find(W + "rPr"); va = pr.find(W + "vertAlign") if pr is not None else None; mode = va.get(W + "val") if va is not None else ""; out = ""
        if not mode and pr is not None and pr.find(W + "position") is not None: v = int(pr.find(W + "position").get(W + "val") or 0); mode = "superscript" if v >= 4 else "subscript" if v <= -4 else ""
        for c in r:
            if c.tag == W + "t": out += c.text or ""
            elif c.tag == W + "tab": out += "\t"
            elif c.tag in (W + "br", W + "cr"): out += "\n"
            elif c.tag == W + "sym": out += "▲" if (c.get(W + "char") or "").upper().endswith("70") else "□"
            elif c.tag in (W + "object", W + "pict"): out += s.obj(c)
            elif c.tag == W + "drawing" or c.tag.endswith("AlternateContent"): out += "".join(dict.fromkeys(f"[图{os.path.basename(s.rel.get(b.get(R + 'embed'), '?'))}]" for b in c.iter(A + "blip"))) or "[图]"
        if out.strip() and not out.startswith(("$", "[图")): out = "_{" + out + "}" if mode.startswith("sub") else "^{" + out + "}" if mode.startswith("super") else out
        return out
    def para(s, p):
        out = ""
        for c in p:
            if c.tag == W + "r": out += s.run(c)
            elif c.tag.startswith(M): out += f"${_math(c)}$"
            elif c.tag in (W + "hyperlink", W + "ins", W + "smartTag", W + "sdt", W + "sdtContent"): out += s.para(c)
        return out.replace("}_{", "").replace("}^{", "") if "$" not in out else out
    def body(s, b):
        L = []
        for c in b:
            if c.tag == W + "p": L.append(s.para(c))
            elif c.tag == W + "tbl":
                for tr in c.iter(W + "tr"): L.append(" | ".join(" ".join(s.para(p) for p in tc.iter(W + "p")).strip() for tc in tr.findall(W + "tc")))
            elif c.tag in (W + "sdt", W + "sdtContent"): L += s.body(c)
        return L
    def text(s):
        t = "\n".join(s.body(ET.fromstring(s.z.read("word/document.xml")).find(W + "body"))); t = re.sub(r"\$\\mathrm\{([^{}$]*)\}\$", r"\1", t)
        if s.bad: print(f"【提示】有 {s.bad} 个公式没能解码，已用图片名代替，请看图核对。", file=sys.stderr)
        return re.sub(r"\n{3,}", "\n\n", t)


def _page(p):
    """PDF 一页的文字；字号明显偏小且基线偏移的，标为上标或下标。"""
    out = []
    for b in p.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            sp = [x for x in l["spans"] if x["text"]]; body = [x for x in sp if x["text"].strip()]
            if not body: continue
            big = max(x["size"] for x in body); y = max((x for x in body if x["size"] > .9 * big), key=lambda x: len(x["text"]))["origin"][1]; t = ""
            for x in sp:
                d = x["origin"][1] - y; w = x["text"]; t += ("_{" if d > 0 else "^{") + w.strip() + "}" if x["size"] < .82 * big and abs(d) > .08 * big and w.strip() and not re.search(r"[\u4e00-\u9fff]", w) else w
            out.append(t)
    return "\n".join(out) + "\n"


def read(path):
    low = path.lower()
    if low.endswith(".docx"): return Docx(path).text()
    if low.endswith(".pdf"):
        from pdfpy import fitz
        d = fitz().open(path); t = [f"\n=== 第{i + 1}页 ===\n" + _page(p) for i, p in enumerate(d)]
        if sum(len(x) for x in t) < 60 * len(t): print("【提示】这份 PDF 几乎没有文字层，可能是扫描件，请改为看图。", file=sys.stderr)
        return "".join(t)
    if low.endswith(".doc"): sys.exit("旧版 .doc 请先另存为 .docx（macOS：textutil -convert docx 文件.doc）")
    return open(path, encoding="utf-8", errors="replace").read()


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"): print(__doc__); sys.exit()
    t = read(sys.argv[1]); a = sys.argv
    if "--img" in a and a[1].lower().endswith(".docx"):
        d = a[a.index("--img") + 1]; os.makedirs(d, exist_ok=True)
        with zipfile.ZipFile(a[1]) as z:
            L = [n for n in z.namelist() if n.startswith("word/media/")]
            for n in L: open(os.path.join(d, os.path.basename(n)), "wb").write(z.read(n))
        print(f"已导出图片 {len(L)} 个到 {d}", file=sys.stderr)
    if "-o" in a: open(a[a.index("-o") + 1], "w", encoding="utf-8").write(t)
    else: print(t)
