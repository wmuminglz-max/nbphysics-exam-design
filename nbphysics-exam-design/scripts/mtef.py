"""MathType(OLE) 公式 → LaTeX 子集。纯标准库：先拆 OLE 复合文档取 “Equation Native” 流，再按 MTEF v5 逐条解析。"""
import struct


def ole_stream(b, want="Equation Native"):
    if b[:8] != b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1": return None
    ss = 1 << struct.unpack_from("<H", b, 30)[0]; ms = 1 << struct.unpack_from("<H", b, 32)[0]
    dirs, = struct.unpack_from("<I", b, 48); cut, mfat = struct.unpack_from("<II", b, 56); difat = struct.unpack_from("<109I", b, 76)
    sec = lambda n: b[512 + n * ss:512 + (n + 1) * ss] if ss == 512 else b[(n + 1) * ss:(n + 2) * ss]
    fat = []
    for n in difat:
        if n < 0xFFFFFFFA: fat += struct.unpack(f"<{ss // 4}I", sec(n))
    def chain(n):
        out, seen = b"", set()
        while n < 0xFFFFFFFA and n not in seen and n < len(fat): seen.add(n); out += sec(n); n = fat[n]
        return out
    d = chain(dirs); ents = []
    for i in range(0, len(d) - 127, 128):
        L = struct.unpack_from("<H", d, i + 64)[0]
        if L: ents.append((d[i:i + max(L - 2, 0)].decode("utf-16le", "ignore"), d[i + 66], *struct.unpack_from("<II", d, i + 116)))
    root = next(e for e in ents if e[1] == 5); hit = next((e for e in ents if e[0] == want), None)
    if not hit: return None
    if hit[3] >= cut: return chain(hit[2])[:hit[3]]
    mini = chain(root[2]); mf = chain(mfat); mf = struct.unpack(f"<{len(mf) // 4}I", mf); out, n, seen = b"", hit[2], set()
    while n < 0xFFFFFFFA and n not in seen and n < len(mf): seen.add(n); out += mini[n * ms:(n + 1) * ms]; n = mf[n]
    return out[:hit[3]]


CH = {0x2212: "-", 0xD7: r"\times ", 0x22C5: r"\cdot ", 0xB7: r"\cdot ", 0xF7: r"\div ", 0x2264: r"\le ", 0x2265: r"\ge ", 0x2A7D: r"\le ", 0x2A7E: r"\ge ", 0x2260: r"\ne ", 0x2248: r"\approx ", 0x221E: r"\infty ",
      0x3B1: r"\alpha ", 0x3B2: r"\beta ", 0x3B3: r"\gamma ", 0x3B4: r"\delta ", 0x3B5: r"\varepsilon ", 0x3B6: r"\zeta ", 0x3B7: r"\eta ", 0x3B8: r"\theta ", 0x3BB: r"\lambda ", 0x3BC: r"\mu ", 0xB5: r"\mu ",
      0x3BD: r"\nu ", 0x3C0: r"\pi ", 0x3C1: r"\rho ", 0x3C3: r"\sigma ", 0x3C4: r"\tau ", 0x3C6: r"\varphi ", 0x3D5: r"\varphi ", 0x3C8: r"\psi ", 0x3C9: r"\omega ", 0x3A6: r"\Phi ", 0x3A9: r"\Omega ", 0x2126: r"\Omega ",
      0x394: r"\Delta ", 0x2206: r"\Delta ", 0x3A3: r"\Sigma ", 0x2192: r"\to ", 0xB0: r"^\circ ", 0x2032: "'", 0x2220: r"\angle ", 0x25B3: r"\triangle ", 0x221D: r"\propto ", 0xB1: r"\pm ", 0x2026: r"\cdots ", 0x22EF: r"\cdots ",
      0x2208: r"\in ", 0x22A5: r"\perp ", 0x2234: r"\therefore ", 0x2235: r"\because ", 0x2103: "℃", 0x2009: " ", 0x200A: "", 0x2002: " ", 0x2003: "  ", 0xA0: " ", 0xEF08: "", 0xEB05: " ", 0xEF02: " ", 0xEF05: "  ", 0xEF04: " "}
EMB = {2: r"\dot", 3: r"\ddot", 8: r"\tilde", 9: r"\hat", 11: r"\vec", 17: r"\bar"}


class P:
    def __init__(s, b): s.b, s.i = b, 0
    def u8(s): v = s.b[s.i]; s.i += 1; return v
    def u16(s): v = struct.unpack_from("<H", s.b, s.i)[0]; s.i += 2; return v
    def uint(s): v = s.u8(); return s.u16() if v == 255 else v
    def z(s): j = s.b.index(0, s.i); s.i = j + 1
    def nudge(s, o):
        if o & 8:
            if (s.u8(), s.u8()) == (128, 128): s.i += 4
    def dims(s):
        n, hi = s.u8(), True
        while n:
            v = s.b[s.i]; k = v >> 4 if hi else v & 15
            if not hi: s.i += 1
            hi = not hi
            if k == 15: n -= 1
        if not hi: s.i += 1
    def objs(s):
        """读到 END 为止，返回 [(类别, 内容)]"""
        out = []
        while s.i < len(s.b):
            t = s.u8()
            if t == 0: break
            if t == 1:
                o = s.u8(); s.nudge(o)
                if o & 4: s.i += 2
                if o & 2: s.ruler()
                out.append(("line", "" if o & 1 else join(s.objs())))
            elif t == 2: out.append(s.char())
            elif t == 3: out.append(s.tmpl())
            elif t == 4:
                o = s.u8(); s.nudge(o); s.i += 2
                if o & 2: s.ruler()
                L = [x[1] for x in s.objs() if x[0] == "line"]; out.append(("t", L[0] if len(L) == 1 else r"\begin{cases}" + r" \\ ".join(L) + r"\end{cases}"))
            elif t == 5:
                o = s.u8(); s.nudge(o); s.i += 3; r, c = s.u8(), s.u8(); s.i += (r + 1 + 3) // 4 + (c + 1 + 3) // 4
                L = [x[1] for x in s.objs() if x[0] == "line"]; out.append(("t", r"\begin{matrix}" + r" \\ ".join(" & ".join(L[k * c:(k + 1) * c]) for k in range(r)) + r"\end{matrix}"))
            elif t == 6: o = s.u8(); s.nudge(o); out.append(("emb", s.u8()))
            elif t == 7: s.ruler()
            elif t == 8: s.uint(); s.u8()
            elif t == 9:
                v = s.u8()
                if v == 101: s.i += 2
                elif v == 100: s.i += 3
                else: s.i += 1
            elif 10 <= t <= 14: pass
            elif t == 15: s.uint()
            elif t == 16:
                o = s.u8(); s.i += 8 if o & 1 else 6
                if o & 4: s.z()
            elif t == 17: s.uint(); s.z()
            elif t == 18:
                s.u8(); s.dims(); s.dims()
                for _ in range(s.u8()):
                    if s.u8(): s.u8()
            elif t == 19: s.z()
            elif t >= 100: n = s.uint(); s.i += n
            else: raise ValueError(f"未知记录 {t} @ {s.i}")
        return out
    def ruler(s):                                    # 制表位：个数，其后每个 3 字节
        for _ in range(s.u8()): s.i += 3
    def char(s):
        o = s.u8(); s.nudge(o); face = s.u8() - 128; code = None if o & 0x20 else s.u16()
        if o & 4: v = s.u8(); code = v if code is None else code
        if o & 16: v = s.u16(); code = v if code is None else code
        c = CH.get(code, chr(code) if code else "")
        k = "cjk" if len(c) == 1 and "\u2e80" <= c <= "\uffff" else "var" if face in (3, 4, 5) and c.strip().isalpha() else "rm" if c.isalpha() and len(c) == 1 else "t"
        if o & 1:
            for e, v in s.objs():
                if e != "emb": continue
                if v in (5, 6, 18): c += "'" * {5: 1, 6: 2, 18: 3}[v]
                elif v in EMB: c = f"{EMB[v]}{{{c.strip()}}}"
                k = "t" if k == "cjk" else k
        return (k, c)
    def tmpl(s):
        o = s.u8(); s.nudge(o); sel = s.u8(); var = s.u8()
        if var & 128: var = (var & 127) | (s.u8() << 7)
        s.u8(); sub = s.objs(); L = [x[1] for x in sub if x[0] == "line"]; cs = [x[1] for x in sub if x[0] != "line"]; g = lambda k: L[k].strip() if k < len(L) else ""
        if sel <= 9:
            d = {0: ("⟨", "⟩"), 1: ("(", ")"), 2: ("{", "}"), 3: ("[", "]"), 4: ("|", "|"), 5: ("‖", "‖"), 8: ("[", "]"), 9: ("[", "]")}.get(sel, ("(", ")"))
            if sel == 2 and not var & 2: return ("t", g(0) if "cases" in g(0) else r"\begin{cases}" + g(0) + r"\end{cases}")
            esc = lambda c: "\\" + c if c in "{}" else c; tall = "\\frac" in g(0) or "\\sqrt" in g(0)
            return ("t", (r"\left" if tall else "") + (esc(d[0]) if var & 1 else ".") + g(0) + (r"\right" if tall else "") + (esc(d[1]) if var & 2 else "."))
        if sel == 10: return ("t", rf"\sqrt[{g(1)}]{{{g(0)}}}" if g(1) else rf"\sqrt{{{g(0)}}}")
        if sel == 11: return ("t", rf"\frac{{{g(0)}}}{{{g(1)}}}")
        if sel in (12, 13): return ("t", (r"\underline" if sel == 12 else r"\overline") + f"{{{g(0)}}}")
        if sel == 14: return ("t", rf"\xrightarrow[{g(1)}]{{{g(0)}}}")
        if sel in (15, 16, 17, 21, 22, 23): return ("t", {15: r"\int", 16: r"\sum", 17: r"\prod"}.get(sel, r"\sum") + (f"_{{{g(1)}}}" if g(1) else "") + (f"^{{{g(2)}}}" if g(2) else "") + " " + g(0))
        if sel in (27, 28, 29):
            lo, hi = (g(0), g(1)) if len(L) > 1 else (g(0), "") if sel == 27 else ("", g(0))
            return ("pre" if var & 1 else "scr", (f"_{{{lo}}}" if lo else "") + (f"^{{{hi}}}" if hi else ""))
        if sel == 31: return ("t", rf"\vec{{{g(0)}}}")
        if sel in (32, 33): return ("t", (r"\tilde" if sel == 32 else r"\hat") + f"{{{g(0)}}}")
        return ("t", " ".join(L))


def join(xs):
    """正体字母串归并为 \\mathrm{…}，汉字归并为 \\text{…}"""
    out, buf, kind = "", "", None
    def flush():
        nonlocal out, buf, kind
        if buf: out += {"rm": r"\mathrm{%s}", "cjk": r"\text{%s}"}[kind] % buf
        buf, kind = "", None
    for k, c in xs:
        if k == "emb": continue
        if k == "line": k = "t"
        if k in ("rm", "cjk"):
            if kind != k: flush()
            kind, buf = k, buf + c
        elif k == "pre": flush(); out += "{}" + c
        else: flush(); out += c
    flush(); return out


def to_latex(ole_bytes):
    s = ole_stream(ole_bytes)
    if not s: return None
    h = struct.unpack_from("<H", s, 0)[0]; p = P(s[h:])
    if p.u8() != 5: return None
    p.i += 4; p.z(); p.u8()
    return join(p.objs()).strip()


if __name__ == "__main__":
    import sys
    for f in [x for x in sys.argv[1:] if not x.startswith("-")] or [print(__doc__ or "用法：python mtef.py 公式对象.bin …")] * 0: print(f, to_latex(open(f, "rb").read()))
