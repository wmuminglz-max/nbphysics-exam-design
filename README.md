# NBphysics 浙江高考物理命题与研题系统

面向浙江高中物理教师。对照浙江选考真卷，回到教材找原型，设计一道学生能凭图和数据作出判断的题。用同一份题稿生成学生卷、教师卷和分步评分细则。

[下载安装包](https://github.com/wmuminglz-max/nbphysics-exam-design/releases)　·　[快速上手](docs/START.md)　·　[浙江卷研究](nbphysics-exam-design/references/zj-route.md)　·　[科学性审查](nbphysics-exam-design/references/zj-review.md)　·　[共同维护](CONTRIBUTING.md)

## 先试两道题

**第 14 题实验小题 · 6 分**　用甲、丙两组数据求出连接管内的气体体积，再把结果代回这两组数据，能检验原来的假设吗？学生需要从图上找出一条独立的证据。

**第 16 题综合题 · 11 分**　制动带两端对调，全程克服摩擦力做的功不变。仅观察到测速器发出信号、滑块没有触及挡板，能判断制动带的安装方向吗？

<p align="center">
  <img src="nbphysics-exam-design/assets/zj-case/layout.png" width="57%" alt="第16题图1，滑块、制动带、测速点和挡板的位置">
  <img src="nbphysics-exam-design/assets/zj-case/force.png" width="33%" alt="第16题图2，正装时摩擦力随位置的变化">
</p>

| 教学设定，非历年真题 | 学生卷 | 教师卷 | 研题材料 |
|---|---|---|---|
| 14 · 气体实验 | [PDF](examples/q14-student.pdf) · [Word](examples/q14-student.docx) | [PDF](examples/q14-teacher.pdf) · [Word](examples/q14-teacher.docx) | [为什么留出乙组](docs/EXPERIMENT.md) |
| 16 · 制动带 | [PDF](examples/q16-student.pdf) · [Word](examples/q16-student.docx) | [PDF](examples/q16-teacher.pdf) · [Word](examples/q16-teacher.docx) | [为什么设 2 m/s](nbphysics-exam-design/assets/zj-case/card.md) |

## 浙江卷怎样影响命题

- **题位决定学生要走几步。** 比较 2025、2026 年 1 月和 6 月四卷共 72 个主编号。整卷参照 90 分钟、100 分、18 个主编号。第 16 至 18 题比较推理跨度，允许知识模块换位。需要历史对照时可查八场共 152 个主编号。[四卷统计](nbphysics-exam-design/references/zhejiang.md)
- **教材原型决定可以改什么。** 从人教版六册要点和 21 项必做实验中找一个可改变的操作。让改动影响读数、模型或结论。需要标注原书页码时核对实际版次。[教材要点](nbphysics-exam-design/references/textbook/textbook-core.md) · [实验设计](nbphysics-exam-design/references/experiments.md)
- **错误答案也要有物理依据。** 从 62 组命题方法中找可迁移的判断和反例。讲义、模拟卷与浙江选考真卷分开检索，资料位置数不等于原创题量。[方法迁移](nbphysics-exam-design/references/transfer.md)
- **用学生手里的数据复算。** 隐藏教师答案，分问检查可达性、量纲、等号和多解。改图或改稿后重新核对。保留 NBphysics 绘图、可编辑公式、字体、图题与分页规则。[绘图](nbphysics-exam-design/references/drawing.md) · [排版](nbphysics-exam-design/references/typography.md)

## 用一次

下载 Release 附件中的 `nbphysics-exam-design.zip`，将解压出的同名文件夹放入技能目录。支持导入 `.skill` 的平台也可直接使用该文件。两份安装文件内容相同。已有旧版请先备份。完整环境和本地运行示例见[快速上手](docs/START.md)。

> 用 $nbphysics-exam-design 研究近四套浙江卷第 14 题。选择一个人教版实验，改变一项实际操作，让学生用读数决定是否采纳改进。先给学生稿，再给教师解析、等价答案和评分细则。沿用 NBphysics 版式。

> 用 $nbphysics-exam-design 审查这份浙江卷。先只看学生稿，找出可能使两个选项同时成立的条件。给出一个定量反例，再提出最小改法并复算。

## 共同建设

**[NBphysics](https://github.com/wmuminglz-max/nbphysics-exam-design) 主导浙江卷研究、教材体系、绘图与排版。[YWqi07](https://github.com/YWqi07/zhejiang-physics) 与 NBphysics 共同完善命题方法和科学性审查。**

本项目保留原技能名 `nbphysics-exam-design`。来自 zhejiang-physics 的部分保留[原始 MIT 许可](nbphysics-exam-design/LICENSE-YWqi07.txt)，各文件的来源及修改范围见[来源说明](nbphysics-exam-design/THIRD_PARTY.md)。仓库不附教材原书、完整真卷或教辅原件。

[发布说明](docs/RELEASE.md) · [测试和复核记录](docs/CHECKS.md) · [参与教研与勘误](CONTRIBUTING.md)
