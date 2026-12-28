"""常见参数设计的独立物理限制。仅对所列模型作数值核验，统一 SI 单位。"""
import math
import re

def need(ok,why):
    if not ok:
        raise ValueError(why)

def required(text):
    s=re.sub(r"\s+","",text)
    out={}
    if ("理想气体" in s and re.search("直线|线段|线性",s) and
        re.search("放热|吸热|热量|吸收|放出",s) and re.search("体积|p[-－–—]?[vV]",s)):
        out["gas"]={"data":[],"basis":"","printed":""}
    if ("离子" in s and re.search("半圆|半周|质谱",s) and "分辨" in s
        and re.search("量程|范围|记录|探测器",s)):
        out["spectrum"]={"data":[],"basis":"","printed":""}
    if (re.search("导体棒|金属棒",s) and "导轨" in s and "磁场" in s and
        re.search("撤去|自由|初速|初始速",s) and re.search("停在|停下|停位|极限位置|趋近|停靠|停稳|停止位置",s)):
        out["brake"]={"data":[],"basis":"","printed":""}
    return out

def brake(data,printed):
    """自由滑棒。每段由磁通变化算电量，再由冲量反推目标初速。"""
    need(isinstance(data,list) and len(data)==5, "brake 用 [质量,轨距,总电阻,初速,各段]")
    m,L,R,u,segments=data
    def pos(x):
        return type(x) in (int,float) and math.isfinite(x) and x>0
    need(all(map(pos,(m,L,R,u))) and isinstance(segments,list) and segments,"滑棒参数须为正，至少一段")
    loss=[]
    qsum=net=0.
    for pair in segments:
        need(isinstance(pair,list) and len(pair)==2,"每段用 [有符号法向场,到目标前本段路程]")
        b,d=pair
        need(type(b) in (float,int) and math.isfinite(b) and pos(d),"逐段输入法向磁场和正路程")
        charge=b*L*d/R
        net+=charge
        qsum+=abs(charge)
        loss.append(b*L*charge/m)
    need(all(math.isfinite(x) for x in [*loss,net,qsum]),"滑棒参数超出数值范围")
    need(loss[-1]>0, "末段无制动力，不能在该段渐近停止")
    expected=math.fsum(loss)
    need(math.isclose(u,expected,rel_tol=1e-10),f"使极限位置在目标点的初速应为 {expected:.12g} m/s，核对是否提前停下或越过")
    need(u>math.fsum(loss[:-1]),"到达末段前已停止，检查阶段顺序和输入精度")
    need(isinstance(printed,str) and re.fullmatch(r"\d+(?:\.\d+)?\s*m/s",printed),
         "brake 的 printed 引用普通十进制标示初速，含 m/s")
    token=printed.split("m")[0].strip()
    tol=.5*10**(-len(token.partition(".")[2]))
    need(float(token)>0 and abs(float(token)-expected)<=tol+8*math.ulp(expected),"标示初速与极限位置反推不符")
    return (f"分段制动反推初速 {expected:.9g} m/s，按给定正方向净电荷 {net:.9g} C，"
            f"累计 {qsum:.9g} C，末段时间常数 {m*R/(b*L)**2:.9g} s，极限到达")

def gas(p1,v1,p2,v2,heat,delta,mode):
    need(min(p1,v1,p2,v2)>0,"气体端点必须为正")
    work=(p1+p2)*(v1-v2)/2
    change=p2*v2-p1*v1
    eps=max(abs(p1*v1),abs(p2*v2),abs(delta),abs(heat))*1e-10
    need(abs(delta-heat-work)<=eps,"第一定律不符，检查吸放热及外功符号")
    need(mode in ("mono","classical"),"选用 mono 或 classical")
    if mode=="mono" or change==0:
        need(abs(delta-1.5*change)<=eps,"单原子或等温端点的内能变化不自洽")
    else:
        need(math.copysign(1,change)*(delta-1.5*change)>=-eps,
             "热容低于三维经典理想气体平动下限，请修订热量或状态数据")
    return f"外功 {work:.7g} J，ΔU {delta:.7g} J，平动贡献 {1.5*change:.7g} J"

def spectrum(m,dm,q,u,b,span,threshold,u2,b2,span2,threshold2):
    need(min(m,dm,q,u,b,span,threshold,u2,b2,span2,threshold2)>0,"质谱参数须取正值，轻离子在前")
    # 用有理化的差值，防止极近质量相减时丢失精度。
    t=math.sqrt(1+dm/m)
    fraction=(dm/m)/(t*(1+t))
    def pair(V,B):
        far=math.sqrt(8*(m+dm)*V/q)/B
        return far,far*fraction
    old,initial=pair(u,b)
    far,gap=pair(u2,b2)
    need(far<=span2*(1+1e-12),f"改进后远点 {far:.9g} m 超过量程 {span2:.9g} m")
    need(gap>=threshold2*(1-1e-12),f"改进后间距 {gap:.9g} m，未达到 {threshold2:.9g} m，不能按舍入值判断")
    ok=old<=span and initial>=threshold
    return (f"原间距 {initial:.7g} m，原量程内上限 {span*fraction:.7g} m，原设置"
            +("可分辨" if ok else "不能分辨")+f"。改进后远点 {far:.7g} m，间距 {gap:.7g} m")

def validate(expected,actual,teacher):
    need(set(actual)==set(expected),"缺少或多出参数专项，重新运行 blind")
    result=[]
    for k,d in actual.items():
        basis=d.get("basis","")
        need(isinstance(basis,str) and len(basis)>=8,k+" 需说明取值依据、单位和约束")
        printed=d.get("printed","")
        need(isinstance(printed,str) and len(printed)>=3 and printed in teacher,k+" 需引用实际解析中的结论")
        if "outside" in d:
            why=d["outside"]
            need(isinstance(why,str) and len(why)>=18 and not d.get("data"),
                 k+" 仅当模型不适用时说明原因及替代推导")
            result.append("适用性复判："+why)
            continue
        data=d["data"]
        if k=="brake":
            need(re.search(r"(?<![\d.\-−])"+re.escape(printed)+r"(?![²^/a-zA-Z])",teacher),
                 "brake 需完整引用速度，不能截去负号、位数或指数")
            result.append(brake(data,printed)+"。对应解析："+printed)
            continue
        expected_len=7 if k=="gas" else 11
        need(isinstance(data,list) and len(data)==expected_len,k+" 数据项数应为 "+str(expected_len))
        vals=data[:-1] if k=="gas" else data
        need(all(type(x) in (int,float) and math.isfinite(x) for x in vals),"须输入有限实数")
        result.append((gas if k=="gas" else spectrum)(*data)+"。对应解析："+printed)
    return result

