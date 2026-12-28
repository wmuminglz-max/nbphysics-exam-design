# 第一次使用 NBphysics

## 安装技能

1. 直接下载[国内常用 ZIP](https://cdn.jsdmirror.com/gh/wmuminglz-max/nbphysics-exam-design@main/dist/nbphysics-exam-design.zip)，或从 [NBphysics](https://github.com/wmuminglz-max/nbphysics-exam-design/releases) 或 [zhejiang-physics](https://github.com/YWqi07/zhejiang-physics/releases) 选择标签以 `nbphysics-` 开头的联合版本。下载附件中的 `nbphysics-exam-design.zip`。按对应版本附带的 SHA256SUMS.txt 核对完整性。
2. 解压后确认直接看到 `nbphysics-exam-design/SKILL.md`。将这个文件夹放入宿主的 skills 目录。例如在 [Codex 的用户技能目录](https://learn.chatgpt.com/docs/build-skills)中可放入 `~/.agents/skills/`。已有同名技能请先移出备份，避免新旧脚本混用。能直接导入 `.skill` 的宿主可跳过解压。
3. 新建会话，输入“用 $nbphysics-exam-design 对比近四套浙江选考第 16 题，先列出学生需要做出的判断，暂不出题”。检查它是否把题位与知识模块分开。

只读题卷无需安装任何包。仅需要脚本时，下载本仓库源码即可。GitHub 自动生成的 Source code 包含仓库文件，安装附件只含一个技能文件夹。实验小题为额外的仓库示例。

## 从本地运行

建议使用 Python 3.12。下列命令从**源码仓库根目录**运行。若只有技能文件夹，先进入它并去掉脚本路径开头的 `nbphysics-exam-design/`。

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python nbphysics-exam-design/scripts/draw.py --doctor
python nbphysics-exam-design/scripts/search.py --slot 14
python nbphysics-exam-design/scripts/methods.py 误差 -n 2
```

Windows PowerShell 可用 `py -3 -m venv .venv` 建立环境，再用 `.venv\Scripts\python.exe` 代替后续命令中的 python。只有安装附件时，可按[依赖清单](../requirements.txt)安装需要的模块。

PDF 生成需本机 Chrome、Chromium 或 Edge。浏览器不在默认位置时可将环境变量 `NB_BROWSER` 指向可执行文件。没有浏览器时排版器会输出 HTML。宋体、黑体、楷体与 Times New Roman 等字体由本机提供。换电脑后先检查数学符号、中文和分页。

## 复现第 16 题

```sh
cd nbphysics-exam-design
python scripts/search.py --slot 16
python scripts/zjcheck.py assets/zj-case/paper.md --slot 16
python scripts/physcheck.py sim assets/zj-case/motion.json
python scripts/build_paper.py assets/zj-case/paper.md -o ../student.docx ../teacher.docx ../student.pdf ../teacher.pdf
```

分段积分应给出约 2.45 m 的首次停车位置。名称含 `teacher`、教师、答案的输出文件会显示解析。发给学生前查看实际页面。个人题稿与含学生信息的数据留在技能目录之外。模拟模型和绘图公式只使用自己编写或已经审核的可信输入。

## 审查自己的题

将题面、图片和评分写入同一份 [NB 标记稿](../nbphysics-exam-design/references/typography.md)。从技能目录运行下面的命令，图片应在稿件同目录或子目录中。

```sh
python scripts/zjreview.py scan ../paper.md
python scripts/zjreview.py blind ../paper.md -o ../round-01
```

将 `round-01/student.md` 和改名后的图片给试做者，保留其他文件。试做后再比对教师稿，按[分问复核说明](../nbphysics-exam-design/references/zj-review.md)填入 proof.json。最后运行 `python scripts/zjreview.py check ../paper.md -o ../round-01`。每次改图、改字或改评分后都用新目录重新开始。
