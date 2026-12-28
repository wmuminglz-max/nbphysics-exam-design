# NBphysics 浙江高考物理命题与研题系统

**给高中物理老师的 AI 命题助手。** 手里有一道题，可以直接排成学生卷和教师卷。只有一个考点，也可以从人教版教材出发，按浙江卷的要求设计问题、画图、写解析和评分细则。

**[国内下载 ZIP](https://cdn.jsdmirror.com/gh/wmuminglz-max/nbphysics-exam-design@main/dist/nbphysics-exam-design.zip)　·　[GitHub 下载 ZIP](https://github.com/wmuminglz-max/nbphysics-exam-design/raw/refs/heads/main/dist/nbphysics-exam-design.zip)**　｜　[看排版样卷](examples/q16-teacher.pdf)　·　[看物理题图手册](docs/figure-guide.pdf)　·　[安装说明](docs/START.md)　·　[所有版本](https://github.com/wmuminglz-max/nbphysics-exam-design/releases)

### WorkBuddy 一句话安装提示词

把下面这段话直接发给 WorkBuddy。

```text
帮我下载和安装好 https://github.com/wmuminglz-max/nbphysics-exam-design ，如果 GitHub 无法访问，请使用 https://cdn.jsdmirror.com/gh/wmuminglz-max/nbphysics-exam-design@main/dist/nbphysics-exam-design.zip 下载并安装，并在后续自动使用 Skills。
```

<details>
<summary>手动安装与版本选择</summary>

下载一个 `nbphysics-exam-design.zip` 即可。支持直接上传 ZIP 的平台可直接导入。其他平台解压后，将同名文件夹放入技能目录。已安装旧版请先备份。两个常用地址随主分支更新，国内镜像可能稍有延迟。已装到本机的旧版需要重新安装。

[本次版本的国内备用链接](https://cdn.jsdmirror.com/gh/wmuminglz-max/nbphysics-exam-design@nbphysics-v1.0.0-rc.1/dist/nbphysics-exam-design.zip) · [GitHub 版本附件](https://github.com/wmuminglz-max/nbphysics-exam-design/releases/download/nbphysics-v1.0.0-rc.1/nbphysics-exam-design.zip) · [查看当前版本](dist/version.json) · [校验值](dist/SHA256SUMS.txt)

</details>

## 排版　改一份题稿，出两套卷

周测前改了一个数，学生卷、教师卷的题干和题图要一起改。NBphysics 把题目与解析写在同一份稿子里，改完重新导出，就能拿到 **学生 Word、学生 PDF、教师 Word、教师 PDF**。Word 里的分式、根式和上下标可以继续编辑。

[![第 16 题排版实样。左侧为学生卷，右侧为教师卷的分步评分，点击查看教师卷 PDF。](docs/preview/paper.png)](examples/q16-teacher.pdf)

| 想先看看哪道题 | 学生卷 | 教师卷 | 备课时可以追问 |
|---|---|---|---|
| 第 14 题实验小题 · 6 分 | [Word](examples/q14-student.docx) · [PDF](examples/q14-student.pdf) | [Word](examples/q14-teacher.docx) · [PDF](examples/q14-teacher.pdf) | [为什么特意留出乙组数据？](docs/EXPERIMENT.md) |
| 第 16 题综合题 · 11 分 | [Word](examples/q16-student.docx) · [PDF](examples/q16-student.pdf) | [Word](examples/q16-teacher.docx) · [PDF](examples/q16-teacher.pdf) | [为什么把测速门槛设为 2 m/s？](nbphysics-exam-design/assets/zj-case/card.md) |

题卷沿用 NBphysics 的浙江选考版式。题号悬挂，选项按长度分栏，小图可放在题干右侧，图题跟随题图。学生卷隐藏答案并留出作答位置，教师卷保留推导、另解和逐步分值。上面两题是教学示例，数据为命题设定。

> **可以这样说**　把我这份周测排成浙江选考版式。题干和数据保持原样，检查图和设问是否同页。分开给我学生卷、教师卷，Word 和 PDF 都要。

## 命题　把教材里的一次操作，变成一道浙江卷实验题

人教版的等温实验要求学生改变气体体积、记录压强。现在加入一段有容积的连接管，再让学生看一看，柱塞刚停下时和过一会儿读到的压强，为什么不一样？

<img src="examples/q14-pressure.png" width="405" alt="柱塞固定后，压强从约 138 kPa 逐渐回落到约 132 kPa">

| 设问 | 学生要作出的判断 | 评分关注点 |
|---|---|---|
| 哪个读数能填进表里？ | 读图线后段的 132 kPa，解释刚压缩时读数偏大的原因 | 读数和解释各 1 分 |
| 接在外面的硬管有什么影响？ | 用甲、丙两组数据算出多出来的 3.0 mL | 建立关系和计算各 1 分 |
| 把结果代回甲、丙，能检验假设吗？ | 找出循环论证，改用没参与求参的乙组检验 | 说明理由和独立检验各 1 分 |

这也是系统设计新题的路径。先对照浙江卷同题位的任务，再从**人教版六册教材、21 项必做实验**中找原型。结合 **62 组命题方法**，比较几种设问能区分哪些理解，最后把判断依据写进评分细则。

> **可以这样说**　按浙江卷第 14 题的尺度，把测电源电动势和内阻改成一个 6 分实验小题。给出两种操作，让学生用读数作选择。给出等价答案，写清前问算错后怎样给分。

## 绘图　报出读数、接法或运动条件，就能单独出图

**21 类物理图，49 份可修改的绘图示例。** 可以只画图，也可以随试题一起排版。PNG 可插入 Word，SVG 适合放大或继续编辑，PDF 便于打印。保留绘图参数，下次换量程、调角度或改位置时可重新生成。

[![实物连线、多用电表、立体导轨、组合轨道、机械波和光路图，均由 NBphysics 绘图工具生成](docs/preview/figures.png)](docs/figure-guide.pdf)

**[打开 4 页题图选用手册](docs/figure-guide.pdf)**　·　[49 份绘图参数](nbphysics-exam-design/assets/draw-examples/)　·　[绘图说明](nbphysics-exam-design/references/drawing.md)

> **可以这样说**　画一张伏安法测电阻的实物连线图。学生版留出电压表的两根导线，教师版用虚线补齐。请核对量程和接线柱，给我 PNG、SVG 和可以修改的绘图参数。

## 组卷、审题和讲评

| 老师正在做什么 | 交给 NBphysics | 可以拿到什么 |
|---|---|---|
| 备课组研究浙江卷 | 题号、考点或两次选考的题面 | 对照教材来源、图上信息、建模步骤和末问要求，找出值得迁移的考查动作 |
| 出一份周测或模拟卷 | 考查范围、时间、总分、班级情况 | 双向细目表、题目梯度、师生卷和评分细则 |
| 检查一道可能有争议的题 | 题目、原图和参考答案 | 从学生能看到的条件重新求解，列出多解、等号、单位和图文疑点，给出修改建议 |
| 准备试卷讲评 | 脱敏的逐题得分、选项、答案与满分 | 难度、区分度、错选分布和有针对性的变式建议 |

**一个审题例子。** 第 16 题的测速门槛若从 2 m/s 降到 1 m/s，取入射速率 5 m/s，两种装法都能让测速器发出信号，滑块也都不会触板。这样一改，原来唯一的答案就消失了。讲评时可以保留这个变化，追问学生还需要增加哪一项观测。

> **可以这样说**　先遮住我的答案，按学生看得到的图和读数重做。这道题的上限能取等号吗？给一组能推翻错误结论的数据，再告诉我最少改哪一句。

## 浙江卷研究依据与分工

默认对照 2025、2026 年 1 月和 6 月四套浙江选考卷。整卷以 90 分钟、100 分、18 个主编号为参考。第 16 至 18 题按推理跨度安排，知识模块可以换位。历史索引覆盖八场、152 个主编号，讲义和模拟材料单独检索。正式使用前请教师复核题意、图表和评分。

[浙江卷研究](nbphysics-exam-design/references/zj-route.md) · [教材体系](nbphysics-exam-design/references/textbook/textbook-core.md) · [必做实验](nbphysics-exam-design/references/experiments.md) · [科学性审查](nbphysics-exam-design/references/zj-review.md) · [排版规范](nbphysics-exam-design/references/typography.md)

**[NBphysics](https://github.com/wmuminglz-max/nbphysics-exam-design) 主导浙江卷研究、教材体系、绘图与排版。[YWqi07](https://github.com/YWqi07/zhejiang-physics) 与 NBphysics 共同完善命题方法和科学性审查。**

[版本说明](docs/RELEASE.md) · [测试记录](docs/CHECKS.md) · [贡献和勘误](CONTRIBUTING.md) · [来源与授权范围](nbphysics-exam-design/THIRD_PARTY.md) · [上游 MIT 许可](nbphysics-exam-design/LICENSE-YWqi07.txt)
