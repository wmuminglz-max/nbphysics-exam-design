#!/usr/bin/env python3
"""浙江选考 NB 标记稿的盲解与复核。scan 快查，blind 导出学生材料，check 核验复算记录。
python scripts/zjreview.py blind 试卷.md -o 本轮
python scripts/zjreview.py check 试卷.md -o 本轮
字段及限制见 references/zj-review.md。仅在新目录写盲稿，不修改试卷、插图或原记录。"""
import argparse
import hashlib
import json
import re
import sys
import phmath
from pathlib import Path
from build_paper import edition, IMG
from zjproof import physics, limits
from zjproof.core import require, fact, cite, numbers, condition_tests, RULES

QN = re.compile(r"^\s*(\d{1,2})\s*(?:[．、]|\.(?!\d))\s*\S")
OPT = re.compile(r"(?m)^[ \t]*([A-D])\s*[．.、]")
PART = re.compile(r"^\s*(?:([ⅠⅡⅢ])\s*[.．、]?\s*)?(?:[（(](\d+)[）)])?\s*([①②③④⑤⑥⑦⑧⑨⑩])?")
TAG = re.compile(r"</?(?:i|b|k|em|u|h)>")
KEY = re.compile(r"【(?:参考)?答案(?:与细则)?】\s*[:：]?\s*([ABCD]{1,4})(?![A-Za-z])")
BLANK = re.compile(r"\[\[(.+?)(?:\|\|\d+)?\]\](?!\])")
def sha(data):
    return hashlib.sha256(data).hexdigest()

def source_blocks(src):
    """以 NB 主编号分组。并排图在主编号上一行时归本题。教师内容仅用作比对。"""
    mode = None
    rows = []
    start = {}
    for line in src.splitlines():
        s = line.strip()
        if s in ("%t{","%s{"):
            require(not mode,"师生标记不能嵌套")
            mode=s[1]
        elif s in ("%t}","%s}"):
            require(mode==s[1],"师生标记错配")
            mode=None
        elif mode is None and QN.match(s):
            n=QN.match(s)[1]
            require(n not in start, "第 "+n+" 题重复，卷头说明用 %note")
            j=len(rows)
            while j and not rows[j-1].strip():
                j-=1
            if j and rows[j-1].lstrip().startswith(":::") and "![" in rows[j-1]:
                j-=1
            start[n]=j
        rows.append(line)
    require(not mode,"师生标记未闭合")
    require(start,"请用 NB 标记稿，主编号写成 16. 题干")
    bounds=list(start.values()) + [len(rows)]
    preamble="\n".join(rows[:bounds[0]])
    return preamble,{n:"\n".join(rows[a:b]) for n,a,b in zip(start,bounds,bounds[1:])}

def clean(s):
    return TAG.sub("",IMG.sub(lambda x:x[1],s))

def groups(raw):
    """按Ⅰ/Ⅱ、（1）及独立起行的圈号分开。组首说明不另算一问。"""
    data={}
    roman=num=circle=""
    prev=None
    for line in raw.splitlines():
        r,j,c=PART.match(line).groups()
        if r: roman,num,circle=r,"",""
        if j: num,circle=j,""
        if c: circle=c
        if r or j or c:
            name=(roman+"." if roman and num else roman)+num+circle
            if name in data and name!=prev:
                raise ValueError("重复的小问编号 "+name+"，请将另解放在【另解】后")
            data.setdefault(name,[])
            prev=name
        if prev:
            data[prev].append(line)
    return {k:"\n".join(v) for k,v in data.items()
            if not any(t.startswith(k+".") or (t.startswith(k) and t[len(k):len(k)+1] in list("①②③④⑤⑥⑦⑧⑨⑩")) for t in data if t!=k)}

def key_text(raw):
    teacher=[]
    inside=False
    for line in raw.splitlines():
        s=line.strip()
        if s=="%t{": inside=True
        elif s=="%t}": inside=False
        elif inside: teacher.append(line)
        elif s.startswith(("%t ","%t\t")): teacher.append(s[3:])
    return clean("\n".join(teacher))

def key_groups(raw,teacher):
    block=re.split(r"(?m)^\s*【(?:另解|连带|不给分|检验|命题)",teacher,1)[0]
    # 单行答案总表不作分问依据，优先取解析。行内填空只归到所在小问。
    block=re.sub(r"(?m)^\s*【(?:答案与细则|解析与细则|评分细则|解析)】[ \t]*","",block)
    inline=groups(raw.split("%t{",1)[0])
    answers=groups(block)
    for k,body in inline.items():
        answers[k]=answers.get(k,"")+"\n"+"\n".join(BLANK.findall(body))
    return answers

def snapshot(path):
    raw=path.read_text(encoding="utf-8-sig")
    pre,items=source_blocks(raw)
    visible=edition(raw,False)
    require(not re.search(r"【(?:参考答案|答案|解析|评分细则)|\[\[|\]\]|^\s*%[ts][{}]",visible,re.M),
            "学生稿疑似残留答案或标记，请将解析放入 %t{ … %t}，检查填空")
    pics={}
    aliases={}
    def anonymize(m):
        src=(path.parent/m[2]).resolve()
        require(path.parent.resolve() in src.parents and src.is_file() and src.suffix.lower() in (".png",".jpg",".jpeg"),
                "盲解图必须是题稿目录内的 PNG/JPEG 文件，请检查 "+m[2])
        data=src.read_bytes()
        require(data.startswith((b"\x89PNG\r\n\x1a\n",b"\xff\xd8\xff")),"图像格式不符 "+m[2])
        name=aliases.setdefault(m[2],f"fig-{len(aliases)+1:02d}"+src.suffix.lower())
        pics[name]=data
        return m[0][:m.start(2)-m.start()]+name+m[0][m.end(2)-m.start():]
    visible=IMG.sub(anonymize,visible)
    # 版本包含师生源稿及两版全部图。教师图不进盲稿。
    hashes={}
    for m in IMG.finditer(raw):
        src=(path.parent/m[2]).resolve()
        require(path.parent.resolve() in src.parents and src.is_file(),"原图缺失或在题稿目录外 "+m[2])
        hashes[m[2]]=sha(src.read_bytes())
    version=sha((raw+json.dumps(hashes,sort_keys=True)).encode())
    template={"version":version,"figures":dict.fromkeys(pics,""),"items":{}}
    context={}
    first=clean(edition(pre,False))
    header=re.split(r"(?m)^## ",first)[0]
    section="\n".join(re.findall(r"(?m)^## (.+)$",first)[-1:])
    for n,chunk in items.items():
        body=clean(edition(chunk,False))
        sections=re.split(r"(?m)^## ",body)
        body=sections[0]
        opts=OPT.findall(body)
        parts=groups(body)
        choice=bool(opts) and not parts
        if choice:
            require(opts==list("ABCD"),"第 "+n+" 题选项应逐行列出 A 至 D")
        stem=body[:OPT.search(body).start()] if choice else body
        focus=header+"\n"+section+"\n"+stem
        if len(sections)>1:
            section=sections[-1].strip()
        gaps=condition_tests(focus,False)
        cases=physics.topics(focus)
        compact=re.sub(r"\s+","",stem)
        for topic,patterns in RULES.items():
            if all(re.search(pat,compact) for pat in patterns):
                cases.setdefault(topic,"按题面实际条件独立复核，有多种解释时试举反例")
        p={"判断":"","误判":"","复判":{k:"" for k in {**gaps,**cases}},"units":[],"limits":limits.required(stem)}
        if choice:
            p.update(ask="",truth="",why=[""]*4,given="",calc=[])
        else:
            p["parts"]={slot:{"given":"","answer":"","test":"","calc":[],"edges":[]} for slot in (parts or {"整题":body})}
        template["items"][n]=p
        context[n]=(focus,chunk,key_text(chunk),{**gaps,**cases})
    return visible,pics,template,context

def exact_keys(got,want,where):
    require(isinstance(got,dict) and set(got)==set(want),where+" 缺项或多项，请保留盲解模板的编号")

def units_text(s):
    """把 NB 的单位命令还原成带单位的结果，避免 6\\u{m/s} 绕过逐值核验。"""
    return re.sub(r"\\u\{([^{}]+)\}",lambda m:" "+m[1],s).replace("m/s^2","m/s²")

def grade_one(n,p,blank,ctx):
    focus,chunk,key,tips=ctx
    require(isinstance(p,dict),"需按模板逐题填写")
    fact(p["判断"],"学生依据哪项信息做什么判断")
    fact(p["误判"],"典型误解会得到什么不同结论")
    require(p["判断"].strip()!=p["误判"].strip(),"判断与误判重复")
    exact_keys(p["复判"],tips,"物理复判")
    for k,why in p["复判"].items():
        fact(why,k+"，"+tips[k])
    physics.units(p["units"],key)
    info=limits.validate(blank["limits"],p["limits"],key)
    if "truth" in blank:
        cite(p["given"],focus,"题干依据")
        require(p["ask"] in ("对","错") and re.fullmatch("[01]{4}",p["truth"]),"需说明选对/选错以及四项真假")
        if re.search(r"(?:不正确|错误|不符合题意|不成立)的(?:选项|说法|判断)?(?:是|有)",focus):
            require(p["ask"]=="错","否定设问请核对选错方向")
        require(isinstance(p["why"],list) and len(p["why"])==4 and len({fact(x,"逐项理由") for x in p["why"]})==4,"四项各写独立依据")
        ans="".join(x for x,b in zip("ABCD",p["truth"]) if b==("1" if p["ask"]=="对" else "0"))
        match=KEY.search(key)
        require(match and ans and ans=="".join(sorted(match[1])),"据真假应选 "+(ans or "空集")+"，与【答案】不符或未提供答案")
        if re.search(r"只有一个|单选",focus) and not re.search(r"两个选项|至少有一个|多选题",focus):
            require(len(ans)==1,"单选有多个符合项")
        numbers(p["calc"],units_text(key),"选择题")
        info.append("逐项判真后选 "+ans)
    else:
        exact_keys(p["parts"],blank["parts"],"分问复核")
        keys=key_groups(chunk,key)
        for slot,r in p["parts"].items():
            label="小问 "+slot
            cite(r["given"],focus,label+"题面依据")
            fact(r["test"],label+"独立检验")
            answer=r["answer"]
            text=(key+"\n"+"\n".join(BLANK.findall(chunk))) if slot=="整题" else keys.get(slot,"")
            if isinstance(answer,str) and len(answer)==1 and answer.strip():
                require(re.search(r"(?<![\d.−-])"+re.escape(answer)+r"(?!\d|\.\d)",text) if answer.isdigit() else answer in text,label+"未找到单字结论或数字被截断")
            else:
                cite(answer,text,label+"教师结论")
            numeric=units_text(answer)
            numbers(r["calc"],numeric,label)
            physics.coverage(numeric,r["calc"])
            physics.edges(answer,r["edges"],fact)
            if "\\" in answer and "$" not in answer: answer="$"+answer+"$"
            info.append(label+"　"+readable(answer)+"　"+r["test"])
    info.extend("量纲核至 "+row[3]+"，按 "+row[1]+" 校核" for row in p["units"])
    return info

def readable(s):
    def formula(m):
        try: return phmath.text(phmath.parse(m[1]))
        except (phmath.Bad, ValueError): return m[1]
    return re.sub(r"\$([^$]+)\$",formula,s)
    
def check(path,out):
    visible,pics,template,ctx=snapshot(path)
    proof=json.loads((out/"proof.json").read_text(encoding="utf-8-sig"))
    require(proof["version"]==template["version"],"题稿、图或解析已变，请新建一轮盲解")
    require((out/"student.md").read_text(encoding="utf-8")==visible,"盲解题面已变")
    exact_keys(proof["figures"],pics,"逐图反读")
    exact_keys(proof["items"],template["items"],"复算题号")
    lines=["# 浙江选考物理复核记录","", "稿件版本 "+template["version"][:16],"",
           "本表仅比对标记稿、插图和填写的复算证据。题意、图像与最终分页仍需独立审阅。",""]
    for name,data in pics.items():
        require((out/name).read_bytes()==data,"盲解图已变 "+name)
        lines.append("- "+name+"　"+fact(proof["figures"][name],"从图中读出条件并解释用途"))
    errors=[]
    for n,blank in template["items"].items():
        try:
            p=proof["items"][n]
            details=grade_one(n,p,blank,ctx[n])
            lines+=["","## 第 "+n+" 题","",p["判断"],"",p["误判"],""]
            lines+=["- "+s for s in details+list(p["复判"].values())]
        except (KeyError,ValueError,TypeError,IndexError,ArithmeticError,AttributeError) as exc:
            errors.append("第 "+n+" 题　"+str(exc))
    require(not errors,"\n".join(errors))
    return "\n".join(lines)+"\n"

def main():
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action",choices=("scan","blind","check"))
    ap.add_argument("paper",type=Path)
    ap.add_argument("-o","--out",type=Path,help="每一轮用新目录。check 指定该轮已有目录")
    a=ap.parse_args()
    if a.action!="scan" and not a.out: ap.error("请加 -o 复核目录")
    if a.action=="check":
        print(check(a.paper,a.out),end="")
        return
    visible,pics,tpl,ctx=snapshot(a.paper)
    for n,(_,_,_,tips) in ctx.items():
        print("第"+n+"题", "、".join(tpl["items"][n].get("parts",{})) or "选择题")
        for k,v in tips.items(): print("  请核",k,v)
        for k in tpl["items"][n]["limits"]: print("  参数复核",k)
    print(f"识别 {len(ctx)} 题、{len(pics)} 幅学生图。关键词提示不判定物理正误。")
    if a.action=="blind":
        a.out.mkdir(parents=True,exist_ok=False)
        (a.out/"student.md").write_text(visible,encoding="utf-8")
        for name,data in pics.items(): (a.out/name).write_bytes(data)
        (a.out/"proof.json").write_text(json.dumps(tpl,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
        print("先只读 student.md 和图，独立作答后填 proof.json，再对照教师稿。")
if __name__=="__main__":
    try: main()
    except FileExistsError: sys.exit("该轮目录已经存在。为保留旧记录，请换新目录。")
    except (KeyError,ValueError,TypeError,IndexError,OSError,ArithmeticError,AttributeError) as e:
        sys.exit("未完成复核　"+str(e))
