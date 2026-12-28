# 一起研究浙江卷

[NBphysics](https://github.com/wmuminglz-max/nbphysics-exam-design) 主导浙江卷研究、教材体系、绘图与排版。[YWqi07](https://github.com/YWqi07/zhejiang-physics) 与 NBphysics 共同完善命题方法和科学性审查。两个仓库保留各自历史，联合版本共用一份安装包。

## 教师怎样提出一道好问题

可以直接提 Issue，写出版本、题号、学生能看到的条件、你得到的结论以及它改变了哪一处评分。若能给出反例，请附必要的计算。请勿上传学生姓名、个人成绩、未公开试题、整本教材或未获许可的扫描件。

例如，第 16 题把测速门槛改成 1 m/s 后，取入射速率 5 m/s，两种装法都能触发测速器且不触板。此时末问应改为“能否判断安装方向？用计算说明理由”。这类修改可以用两份解法和评分细则一同讨论。

## 两边怎样复核

| 内容 | 需要留下的证据 |
|---|---|
| 浙江卷研究 | 指定场次与题号，说明学生在读图、建模或推理上要完成哪一步。新真卷与讲义分开，未见原卷处标明来源。 |
| 教材与实验 | 册、章、节、栏目，原有操作与改动后的读数差异。核对过原书才写版次和页码。 |
| 命题方法 | 至少给出一种合理误判，写明什么可见证据能排除它。新方法要说明旧方法在哪个条件下失效。 |
| 科学性审查 | 交换学生版独立试做，核对单位、等号、首次事件、反例与另解。保留争议和修改依据，不代签审题结论。 |
| 绘图与排版 | 提交图源、学生可见图和标记稿。说明遮图后缺哪项证据。按 NBphysics 模板检查 Word 与 PDF、页码、图题位置、教师信息隔离。 |

改动题稿、图片或解析后重新生成复核记录。只改文档无需重做物理题。测试指令见[复核记录](docs/CHECKS.md)。

## 双仓发布

1. 更新 VERSION，运行 `python -B tools/package.py`。将生成的四份 dist 文件和已核对的 docs/SHA256SUMS.txt 随源码一起提交。安装包名保持不变。双方核对版本标签、附件文件名、SHA-256 和约定时间。保留既有项目及版本。
2. 在两个仓库分别保存 [GitHub Release 草稿](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository)。候选版标记为 Pre-release。发布说明见[发布稿](docs/RELEASE.md)。
3. 同一时刻各自在自己的仓库发布。核对下载得到的安装附件，GitHub 自动生成的仓库源码可以不同。若附件有误，记录受影响版本和勘误，另发修订版。

## 国内常用下载地址

[常用 ZIP](https://cdn.jsdmirror.com/gh/wmuminglz-max/nbphysics-exam-design@main/dist/nbphysics-exam-design.zip) 与 [版本信息](https://cdn.jsdmirror.com/gh/wmuminglz-max/nbphysics-exam-design@main/dist/version.json) 读取 main 分支的 dist。打包脚本会一并更新 ZIP、.skill、校验值和版本文件。把这些产物合并到 main 后，[JSDMirror](https://github.com/jsdmirror/www.jsdmirror.com) 在缓存刷新后会从同一地址提供新包。维护者无需为常用链接更换网址。**单独修改 GitHub Release 附件不会改动 main。**

定版时将 README 和发布稿中的固定版本链接换为新标签，核对两个仓库的附件、main 的 ZIP 和固定版三个来源的 SHA-256。若镜像仍是上一版，先使用 GitHub 当次附件。为避免草稿提前出现在常用地址，待发布的新版本先放分支，定时合入 main。
