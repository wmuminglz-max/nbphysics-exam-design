# NBphysics 浙江高考物理命题与研题系统

**1.0.0-rc.1 · 浙江选考联合预发布版**

给物理老师准备了两道能直接打开的样题。先看第 16 题的师生卷对照，再试试让 NBphysics 排一份自己的周测、画一张电表图，或从教材实验改编一道新题。

**[国内下载 ZIP，随版本更新](https://cdn.jsdmirror.com/gh/wmuminglz-max/nbphysics-exam-design@main/dist/nbphysics-exam-design.zip)　·　[本版国内备用](https://cdn.jsdmirror.com/gh/wmuminglz-max/nbphysics-exam-design@nbphysics-v1.0.0-rc.1/dist/nbphysics-exam-design.zip)　·　[GitHub 下载本版](https://github.com/wmuminglz-max/nbphysics-exam-design/releases/download/nbphysics-v1.0.0-rc.1/nbphysics-exam-design.zip)**　｜　[安装说明](https://github.com/wmuminglz-max/nbphysics-exam-design/blob/nbphysics-v1.0.0-rc.1/docs/START.md)

只需安装一个 `nbphysics-exam-design.zip`。支持导入 `.skill` 的平台也可以用同名技能包，两个文件内容相同。已安装旧版请先备份。国内镜像可能稍有延迟，版本以附件中的 SHA256SUMS.txt 为准。

### WorkBuddy 一句话安装提示词

把下面这段话直接发给 WorkBuddy。

```text
帮我下载和安装好 https://github.com/wmuminglz-max/nbphysics-exam-design ，如果 GitHub 无法访问，请使用 https://cdn.jsdmirror.com/gh/wmuminglz-max/nbphysics-exam-design@main/dist/nbphysics-exam-design.zip 下载并安装，并在后续自动使用 Skills。
```

### 一份题稿，四份文件

学生卷留出作答位置，教师卷保留解析、另解和每一步的分值。两版都能导出可继续改公式的 Word 和可直接打印的 PDF。

![第 16 题学生卷与教师评分页节选](https://raw.githubusercontent.com/wmuminglz-max/nbphysics-exam-design/nbphysics-v1.0.0-rc.1/docs/preview/paper.png)

| 原创练习 | 学生卷 | 教师卷 |
|---|---|---|
| 第 14 题 · 气体实验，6 分 | [Word](https://github.com/wmuminglz-max/nbphysics-exam-design/blob/nbphysics-v1.0.0-rc.1/examples/q14-student.docx) · [PDF](https://github.com/wmuminglz-max/nbphysics-exam-design/blob/nbphysics-v1.0.0-rc.1/examples/q14-student.pdf) | [Word](https://github.com/wmuminglz-max/nbphysics-exam-design/blob/nbphysics-v1.0.0-rc.1/examples/q14-teacher.docx) · [PDF](https://github.com/wmuminglz-max/nbphysics-exam-design/blob/nbphysics-v1.0.0-rc.1/examples/q14-teacher.pdf) |
| 第 16 题 · 制动带，11 分 | [Word](https://github.com/wmuminglz-max/nbphysics-exam-design/blob/nbphysics-v1.0.0-rc.1/examples/q16-student.docx) · [PDF](https://github.com/wmuminglz-max/nbphysics-exam-design/blob/nbphysics-v1.0.0-rc.1/examples/q16-student.pdf) | [Word](https://github.com/wmuminglz-max/nbphysics-exam-design/blob/nbphysics-v1.0.0-rc.1/examples/q16-teacher.docx) · [PDF](https://github.com/wmuminglz-max/nbphysics-exam-design/blob/nbphysics-v1.0.0-rc.1/examples/q16-teacher.pdf) |

### 按浙江卷命题，也可以只画图、只审题

- **命题与组卷**　对照近四套浙江选考卷，结合人教版六册教材要点、21 项必做实验和 62 组命题方法，安排读图、建模、判断的梯度。
- **物理绘图**　21 类图、49 份示例，可画仪表读数、实物连线、立体导轨和光路图。支持 PNG、SVG 和 PDF。[打开四页题图选用手册](https://github.com/wmuminglz-max/nbphysics-exam-design/blob/nbphysics-v1.0.0-rc.1/docs/figure-guide.pdf)
- **审题与讲评**　只用学生可见条件重做，找出多解、临界等号和图文不符之处。试试把第 16 题的测速门槛降到 1 m/s，看看原结论还能否成立。[查看反例](https://github.com/wmuminglz-max/nbphysics-exam-design/blob/nbphysics-v1.0.0-rc.1/nbphysics-exam-design/assets/zj-case/card.md)

[NBphysics](https://github.com/wmuminglz-max/nbphysics-exam-design) 主导浙江卷研究、教材体系、绘图与排版。[YWqi07](https://github.com/YWqi07/zhejiang-physics) 与 NBphysics 共同完善命题方法和科学性审查。上游 MIT 许可随包保留。

样题数据为教学设定，尚无学生实测难度和区分度。正式使用前请教师复核。[查看测试记录](https://github.com/wmuminglz-max/nbphysics-exam-design/blob/nbphysics-v1.0.0-rc.1/docs/CHECKS.md)
