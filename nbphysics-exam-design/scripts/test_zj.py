"""以临时目录验证浙江选考索引、师生分离、NB 复算与故障拦截。Python 3.9+。"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import methods
import zjreview as review
from zjproof import limits
from zjproof.core import condition_tests,compute

ROOT=Path(__file__).resolve().parents[1]
CASE=ROOT/"assets"/"zj-case"

def run_cli(*args):
    return subprocess.run([sys.executable,"-B","-X","utf8",str(ROOT/"scripts"/args[0]),*map(str,args[1:])],
                          capture_output=True,encoding="utf-8",check=True).stdout

class IndexTests(unittest.TestCase):
    def test_recent_only(self):
        a=run_cli("search.py","-n","1000")
        self.assertEqual(len(re.findall(r"(?m)^202[56]年",a)),72)
        self.assertNotRegex(a,"202[34]年|讲义/模拟索引")
    def test_eight_sittings(self):
        a=run_cli("search.py","--history","-n","1000")
        refs=set(re.findall(r"(?m)^(202[3-6]年[16]月·\d+)",a))
        self.assertEqual(refs,{f"{year}年{month}月·{n}" for year in range(2023,2027)
                         for month in (1,6) for n in range(1,21 if year<2025 else 19)})
    def test_placement(self):
        a=run_cli("search.py","--slot","16")
        self.assertIn("磁场检测",a)
        self.assertIn("弹簧",a)
        self.assertEqual(a.count("·16"),4)
        self.assertIn("电磁样本",run_cli("zjcheck.py",CASE/"paper.md","--slot","16","--profile","电磁"))
    def test_methods(self):
        rows=methods.read_table("methods.tsv")
        items=methods.read_table("questions.tsv")
        self.assertEqual(len(items),738)
        self.assertEqual(len(set(r[0] for r in rows)),62)
        self.assertTrue(all(len(r)==7 for r in rows))
        self.assertFalse({src for r in rows for src in r[-1].split("、")}-{r[0] for r in items})
        self.assertIn("08",[r[0] for r in methods.find(["传送带"])])
        self.assertTrue(methods.find(["波形"],True))
    def test_explicit_mix(self):
        self.assertIn("讲义/模拟索引",run_cli("search.py","--bank","资料","-n","1"))
    def test_original_six(self):
        text,figs,tpl,_=review.snapshot(ROOT/"assets"/"sample-set"/"paper.md")
        self.assertEqual(len(tpl["items"]),6)
        self.assertEqual(len(figs),10)
        self.assertEqual(list(tpl["items"]["6"]["parts"]),["1","2","3①","3②"])
        for hidden in ("【答案","欧姆调零","【解析","3b-graph-key","1-water.png","%t{","[["):
            self.assertNotIn(hidden,text)
        self.assertIn("▲",text)
        self.assertEqual(text.count("fig-"),10)

class ReviewTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        d=Path(t.name)
        self.paper=shutil.copytree(CASE,d/"data")/"paper.md"
        self.out=d/"round"
        self.out.mkdir()
        self.visible,self.pics,self.tpl,_=review.snapshot(self.paper)
        (self.out/"student.md").write_text(self.visible,encoding="utf-8")
        for name,data in self.pics.items(): (self.out/name).write_bytes(data)
        self.proof=json.loads((CASE/"proof.json").read_text(encoding="utf-8"))
        self.row=self.proof["items"]["16"]
    def verify(self):
        (self.out/"proof.json").write_text(json.dumps(self.proof,ensure_ascii=False),encoding="utf-8")
        return review.check(self.paper,self.out)
    def test_reference(self):
        self.assertIn("2.45 m",self.verify())
        self.assertNotIn("2.45",self.visible)
        self.assertNotIn("评分",self.visible)
        self.assertEqual(len(self.pics),2)
    def test_blind_cli(self):
        out=self.out/"first"
        run_cli("zjreview.py","blind",self.paper,"-o",out)
        with self.assertRaises(subprocess.CalledProcessError):
            run_cli("zjreview.py","blind",self.paper,"-o",out)
        with self.assertRaises(ValueError):
            review.check(self.paper,out)
    def test_bad_boundary(self):
        self.row["parts"]["3"]["edges"][1][1]="110"
        with self.assertRaisesRegex(ValueError,"临界判据"): self.verify()
    def test_missed_quantity(self):
        self.row["parts"]["1"]["calc"].pop()
        with self.assertRaisesRegex(ValueError,"逐项复算"): self.verify()
    def test_nb_unit_command(self):
        self.row["parts"]["3"]["calc"]=[]
        with self.assertRaisesRegex(ValueError,"逐项复算"): self.verify()
    def test_wrong_result(self):
        self.row["parts"]["2"]["calc"][0][1]="2+0.44"
        with self.assertRaisesRegex(ValueError,"复算"): self.verify()
    def test_wrong_dimension(self):
        self.row["units"][0][1]="m*u/4"
        with self.assertRaisesRegex(ValueError,"量纲"): self.verify()
    def test_question_scope(self):
        self.row["parts"]["1"]["answer"]="2.45 m"
        with self.assertRaisesRegex(ValueError,"引文"): self.verify()
    def test_missing_part(self):
        del self.row["parts"]["1"]
        with self.assertRaisesRegex(ValueError,"分问复核"): self.verify()
    def test_new_image(self):
        shutil.copy(self.paper.parent/"layout.png",self.paper.parent/"force.png")
        with self.assertRaisesRegex(ValueError,"已变"): self.verify()
    def test_new_teacher(self):
        self.paper.write_text(self.paper.read_text(encoding="utf-8").replace("2.45","2.46"),encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"已变"): self.verify()
    def test_student_changed(self):
        (self.out/"student.md").write_text("1. 新条件",encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"题面已变"): self.verify()
    def test_excerpt_preserves_slot(self):
        answer=run_cli("lint_paper.py",self.paper)
        self.assertIn("识别题目 1 道（第16题）",answer)
        self.assertIn("【应改】0 条",answer)
    def test_full_paper(self):
        text=["## 一、选择题Ⅰ（本题共10小题，每小题3分，只有一个选项符合题意）"]
        for i in range(1,14):
            if i==11: text.append("## 二、选择题Ⅱ（本题共3小题，每小题4分，至少有一个选项符合题意）")
            text.append(f"{i}. 模拟物理量的单位判断\nA. 甲\nB. 乙\nC. 丙\nD. 丁\n%t 【答案】"+("A" if i<=10 else "AC"))
        text+=["## 三、非选择题","14. 实验题（Ⅰ、Ⅱ两题共14分）\nⅠ. 测量\n（1）操作方法[[读数甲]]。\nⅡ. 测量\n（1）误差[[读数乙]]。"]
        for n,score in enumerate((8,11,12,13),15):
            text.append(f"{n}.（{score}分）实验中的内能\n（1）判断初态\n（2）讨论范围\n%t{{\n（1）给出初态\n（2）给出范围\n%t}}")
        self.paper.write_text("\n".join(text),encoding="utf-8")
        s,_,tpl,ctx=review.snapshot(self.paper)
        self.assertEqual(len(tpl["items"]),18)
        self.assertIn("至少有一个",ctx["11"][0])
        self.assertNotIn("只有一个",ctx["11"][0])
        self.assertNotIn("读数甲",s)
        self.assertNotIn("给出范围",s)
        self.assertIn("13 道选择题加 5 道大题",run_cli("zjcheck.py",self.paper))
        self.assertIn("= 100",run_cli("lint_paper.py",self.paper,"--total","100"))
    def test_negative_choice(self):
        self.paper.write_text("1. 做匀速直线运动的物体，下列说法<em>错误</em>的是\nA. 速度不变\nB. 合力恒定且不为零\nC. 加速度为零\nD. 动能不变\n%t 【答案】B",encoding="utf-8")
        _,_,tpl,ctx=review.snapshot(self.paper)
        b=tpl["items"]["1"]
        p=dict(b,判断="速度恒定意味着加速度为零",误判="将力误当成维持直线运动的条件",
               ask="错",truth="1011",given="匀速直线运动",
               why=["速度方向和大小都不变","合力必须等于零","速度变化量为零","质量和速率不变"])
        review.grade_one("1",p,b,ctx["1"])
        for field,bad in (("ask","对"),("truth","1101"),("given","合力恒定")):
            with self.assertRaises(ValueError):
                review.grade_one("1",dict(p,**{field:bad}),b,ctx["1"])
    def test_double_experiment(self):
        self.paper.write_text("14. 实验题\nⅠ. 杠杆平衡\n（1）记录[[甲]]。\n（2）记录[[乙]]。\nⅡ. 实验数据\n（1）换接后[[丙]]。",encoding="utf-8")
        s,_,tpl,ctx=review.snapshot(self.paper)
        p=tpl["items"]["14"]
        self.assertEqual(list(p["parts"]),["Ⅰ.1","Ⅰ.2","Ⅱ.1"])
        self.assertFalse(any(i in s for i in "甲乙丙"))
        p.update(判断="不同子实验各自记录",误判="不能用前一实验的结论代替后一实验")
        for row,ans in zip(p["parts"].values(),"甲乙丙"):
            row.update(given="实验题",answer=ans,test="按本实验独立读数")
        review.grade_one("14",p,p,ctx["14"])
    def test_faulty_markers(self):
        self.paper.write_text("1. 题干\n%t{\n答案\n%s}",encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"错配"): review.snapshot(self.paper)
    def test_path_boundaries(self):
        self.paper.write_text("1. 如图\n![图](../outside.png)",encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"目录内"): review.snapshot(self.paper)

class PhysicsTests(unittest.TestCase):
    def test_limits(self):
        limits.gas(100000,0.003,200000,0.001,-450,-150,"mono")
        with self.assertRaises(ValueError): limits.gas(100000,0.003,200000,0.001,450,-150,"mono")
        limits.brake([.2,.4,.8,.6,[[1,.5],[-.5,.4]]],"0.60 m/s")
        with self.assertRaises(ValueError): limits.brake([.2,.4,.8,.6,[[1,.5],[0,.4]]],"0.60 m/s")
        limits.spectrum(1,3,1,1,1,10,1,1,1,10,1)
        with self.assertRaises(ValueError): limits.spectrum(1,3,1,1,1,10,1,1,1,1,1)
    def test_formula(self):
        self.assertAlmostEqual(compute("sqrt(2)*sqrt(8)"),4)
        with self.assertRaises(ValueError): compute("mystery(1)")
    def test_trigger(self):
        self.assertTrue(condition_tests("只有到达阈值才报警"))
        self.assertFalse(condition_tests("当且仅当达到阈值时立即报警"))
if __name__=="__main__":
    unittest.main(verbosity=2)
