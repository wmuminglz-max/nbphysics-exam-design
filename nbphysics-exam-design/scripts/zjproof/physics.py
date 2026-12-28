"""核验模型所交的条件、边界与公式证据。不执行外部表达式。"""
import ast
from collections import Counter
import math
import re
import unicodedata


def need(ok, message):
    if not ok:
        raise ValueError(message)


def compact(text):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", text))


def topics(text):
    s = compact(text)
    def has(p):
        return re.search(p, s)
    out = {}
    if has("磁场|磁偏转") and has("粒子|离子|电子|比荷|质子") and has("荧光屏|挡板|偏转后|[Nn]次|多次|往返"):
        out["首次命中"] = "从入射点分别求各边界最早接触时刻，排除截弧，检查末段方向"
    if has("磁场|磁感应强度") and has("棒|导轨|线圈|线框") and has("电流|电动势|传感器") and has("判断|推断|求|测|未知|确定"):
        out["可辨分量"] = "指出观测量约束的分量，叠加不可见分量后重判唯一性"
    if has("电磁制动|导轨|磁场|阻力.{0,12}速度成正比") and has("停在|停止|停下|静止位置|停靠|趋近|停稳|静止点|停位|有限时间.{0,12}(触发|达到|到达|降至|减至)"):
        out["停止判据"] = "由末段受力说明有限时到达或渐近，给出可实际测量的判据"
    if has("挡板|碰壁|触壁|相切|恰不|不碰|临界|刚好脱离|恰好脱离"):
        out["临界接触"] = "试临界值两侧和等号处，核对接触、吸收、反弹或约束解除"
    if has("正整数|[Nn]次|周期数|整周期|循环次数|第几次") and has("范围|条件|至少|至多|取值|无关|最小|最大"):
        out["参数范围"] = "给出量词和首个合法整数，核对零次往返及端点是否可取"
    if has("恒速|匀速|恒定速率|标定") and has("撤去|自由进入|自由滑|取消牵引|改为自由|不再牵引"):
        out["变速复判"] = "重新确定哪些量依赖速度，逐段验能否到达，禁止套用恒速读数"
    return out


def gaps(text):
    s = compact(text)
    checks = topics(s)
    out = {}
    if "首次命中" in checks and "屏" in s and re.search("偏转|半圆|半周|往返", s) and re.search("总时间|[Nn]次|若干次|多次", s):
        if not re.search(r"完整.{0,7}(半周|半圆)|回到.{0,10}轴.{0,12}(到达|击中|打在|屏)|屏上.{0,10}(点|\(.+?,0\))|偏转.{0,8}180°|是否.{0,10}(完整|唯一|确定)", s):
            out["末段终点"] = "整块屏可提前截断末段，固定命中点或完整半周，或明确要求分析不同轨迹"
    if "可辨分量" in checks and re.search("磁感应强度.{0,15}(大小|方向)|大小与方向均未知|磁场.{0,10}方向未知", s):
        # 区Ⅰ的方向不能约束区Ⅱ。仅查未知区域与两区共用条件。
        clauses = re.split(r"[。;！？\n]", s)
        scoped = [a for a in clauses if not re.search(r"区(?:域)?(?:I(?!I)|1|一|甲)|[B磁]_?\{?1", a)]
        normal = r"垂直(?:于)?(?:纸面|图面|导轨所在平面|导轨平面|线圈平面|平面)|沿.{0,8}法线|法向分量|垂直分量|能否.{0,10}(唯一|确定)"
        if not any(re.search(normal, a) for a in scoped) and not re.search(r"(?:两区|各区|两处|磁场方向均|磁场均|区域?II|区域?2|区域?乙)[^。;]{0,18}垂直|法向分量|能否.{0,10}(唯一|确定)", s):
            out["磁场定向"] = "仅有动生电动势通常只能确定法向分量，须限定未知场的方向范围或改问可辨分量"
    if "停止判据" in checks and re.search("导体棒|金属棒|导轨|电磁制动", s) and not re.search(
            "渐近|趋近|极限|允许偏差|阈值|读数小于|动摩擦因数|制动器|锁止|能否.{0,8}(停|静止|有限时间)|是否.{0,8}有限时间", s):
        out["停止时刻"] = "检查纯磁阻尼能否有限时停下，区分极限位置和传感器阈值"
    if re.search("只有.{1,36}才.{0,10}(?:触发|报警|闭合|断开)",s) and not re.search("当且仅当|立即|一定|充分条件|能否据此",s):
        out["触发条件"]="只有…才…只给出必要条件，请核对达到时是否必然触发"
    return out


# 物理关系由命题者独立给出。自动比对教师稿中的不等号与边界三种情形。
SIGN = re.compile(r"\\(?:geq?|leq?|gt|lt)(?![a-zA-Z])|>=|<=|[<>≤≥＞＜⩽⩾]")
MASK = {"<":"100", "<=":"110", ">":"001", ">=":"011"}
SPECIAL = {"≤":"<=", "≥":">=", "＜":"<", "＞":">", "⩽":"<=", "⩾":">=",
           r"\le":"<=", r"\leq":"<=", r"\ge":">=", r"\geq":">=", r"\lt":"<", r"\gt":">"}


def edges(text, rows, fact):
    need(isinstance(rows, list), "edges 须用数组")
    marked = set()
    for row in rows:
        need(isinstance(row, list) and len(row)==3, "edges 用 [含不等号的原文,三位判定,临界理由]")
        quote, bits, reason = row
        found = list(SIGN.finditer(quote))
        need(len(found)==1 and quote in text and quote[:found[0].start()].strip()
             and quote[found[0].end():].strip(), "边界引文应含左右量和一个关系符，链式范围分开引用")
        sign = found[0].group()
        need(MASK[SPECIAL.get(sign,sign)]==bits, "临界判据冲突 "+quote+"，核对等号、方向和可达性")
        marked.update(m.start()+found[0].start() for m in re.finditer(re.escape(quote), text))
        fact(reason, "等号处的物理事实")
    need(all(m.start() in marked for m in SIGN.finditer(text)), "结论中的不等号缺少 edges 三点检验")


# 质量、长度、时间、电流、温度。仅解释无副作用的乘除、加减及整数幂。
SI = {"one":(0,0,0,0,0),"kg":(1,0,0,0,0),"m":(0,1,0,0,0),"s":(0,0,1,0,0),
      "A":(0,0,0,1,0),"K":(0,0,0,0,1),"C":(0,0,1,1,0),"N":(1,1,-2,0,0),
      "J":(1,2,-2,0,0),"W":(1,2,-3,0,0),"T":(1,0,-2,-1,0),"V":(1,2,-3,-1,0),
      "Ohm":(1,2,-3,-2,0),"Pa":(1,-1,-2,0,0),"Hz":(0,0,-1,0,0),"Wb":(1,2,-2,-1,0)}


def dimension(expr, env):
    need(isinstance(expr,str) and 0<len(expr)<=240, "量纲式过长或缺失")
    def walk(n):
        if isinstance(n,ast.Name) and n.id in env:
            return env[n.id]
        if isinstance(n,ast.Constant) and type(n.value) in (int,float) and math.isfinite(n.value):
            return SI["one"]
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.UAdd,ast.USub)):
            return walk(n.operand)
        if isinstance(n,ast.BinOp):
            a = walk(n.left)
            if isinstance(n.op,ast.Pow):
                exponent = ast.literal_eval(n.right)
                need(type(exponent)==int and abs(exponent)<=12, "量纲指数应为小整数")
                return tuple(i*exponent for i in a)
            b = walk(n.right)
            if isinstance(n.op,(ast.Mult,ast.Div)):
                return tuple(i+j if isinstance(n.op,ast.Mult) else i-j for i,j in zip(a,b))
            if isinstance(n.op,(ast.Add,ast.Sub)):
                need(a==b, "相加减的物理量量纲不同 "+expr)
                return a
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=="sqrt" and len(n.args)==1 and not n.keywords:
            return tuple(i/2 for i in walk(n.args[0]))
        raise ValueError("量纲式存在未定义变量或不支持的运算 "+expr)
    try:
        return walk(ast.parse(expr.strip(),mode="eval").body)
    except (SyntaxError,RecursionError,TypeError) as exc:
        raise ValueError("请用乘除、加减、整数幂或 sqrt 表示量纲式") from exc


def units(rows, teacher):
    need(isinstance(rows,list), "units 须用数组")
    for row in rows:
        need(isinstance(row,list) and len(row)==4, "units 用 [解析原文,符号式,变量单位表,目标单位]")
        quote,expr,variables,target = row
        need(len(quote.strip())>=3 and quote in teacher and isinstance(variables,dict) and variables,
             "量纲检验需定位教师稿原式并定义变量")
        env = {k:dimension(v,SI) for k,v in variables.items()}
        env["pi"]=SI["one"]
        need(dimension(expr,env)==dimension(target,SI), "量纲不符 "+quote+"，目标 "+target)


# 最终答句中独立给出的十进制带单位结果，不能只验首个。避开分数、下标和科学记数法的指数。
MEASURE = re.compile(r"(?<![\w./^×])([+−-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?\s*"
                     r"(?:m/s²|m/s|km/h|N[·⋅]s|kg|cm|mm|nm|ms|Hz|Pa|Wb|[μmknM]?[NJVΩWA℃CTsFm])"
                     r")(?![a-zA-Z/·⋅^])",re.ASCII)


def coverage(answer, tests):
    needed = Counter(x.group(1) for x in MEASURE.finditer(answer))
    actual = Counter(t[0] for t in tests)
    missing = needed-actual
    need(not missing, "同一问还有未逐项复算的结果 "+str(list(missing.elements()))+"，calc 须保留单位和符号")


def validate(p, student, teacher, cite, fact):
    expected = topics(student)
    records = p.get("cases",{})
    need(isinstance(records,dict) and set(records)==set(expected), "物理情形变化，重新运行 blind 并核实各项")
    results = []
    for k,tip in expected.items():
        row = records[k]
        need(isinstance(row,list) and len(row)==3, k+" 用 [题面条件,解析结论,竞争情形与判据]")
        q,a,r = row
        cite(q,student,k)
        cite(a,teacher,k)
        fact(r,k)
        need(len(r)>=12 and r not in (q,a),k+" 需要具体证据。"+tip)
        results.append(k+"｜"+q+" → "+a+"。"+r)
    if "首次命中" in expected and "参数范围" in expected and "时间" in student and "parts" in p:
        need(p.get("units"),"多段偏转求时间，须用 units 核对含参数的最终时间式或边界")
    units(p.get("units",[]),teacher)
    for quote,expr,_,target in p.get("units",[]):
        results.append("量纲｜"+quote+" 按 "+expr+" 核至 "+target)
    return results
