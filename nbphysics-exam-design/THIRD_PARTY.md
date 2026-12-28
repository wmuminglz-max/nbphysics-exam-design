# 引用项目与改动范围

本系统保留 NBphysics 的技能名称、绘图、公式、标记语法、版式与师生卷生成方式。引入的部分源于 [YWqi07 / zhejiang-physics](https://github.com/YWqi07/zhejiang-physics/tree/2664279e5dc23c398737eaf44c723ef4101ef4c9)，固定版本 2664279e5dc23c398737eaf44c723ef4101ef4c9，Copyright (c) 2026 YWqi07。随包保留该部分的 [MIT 许可原文](LICENSE-YWqi07.txt)。

| 本包路径 | 来源与变化 |
|---|---|
| references/exams.tsv、methods.tsv、questions.tsv、models.md | 原项目相应文件。题号和方法是定位线索，不含整卷、原始讲义或授权声明。 |
| references/transfer.md | 调整教材术语、索引说明和审题链接。 |
| scripts/search.py、methods.py | 基于同名脚本，将浙江四卷与讲义分开，加入按主编号和历史范围查询。 |
| scripts/zjproof/physics.py、limits.py | 保留原项目同名物理校验模块。 |
| scripts/zjproof/core.py | 摘取 solve.py 的条件、数值和引文核验函数，调整导入和正碰识别。 |
| scripts/zjreview.py、references/zj-review.md | 借鉴上游复算流程与条件检查思路，为 NB 标记稿另写适配，使用本包的题号、师生分离、图与采分规则。 |

上游 MIT 许可适用于上述原项目内容。NBphysics 原有内容和新增内容保留各自权利，本包未另行授予统一的开源许可。教材、试卷、网页等外部资料的权利归各自权利人。
