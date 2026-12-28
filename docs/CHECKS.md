# 1.0.0-rc.1 复核记录

**技能包 SHA-256**　[校验清单](SHA256SUMS.txt) 中的 ZIP 与 .skill 字节相同。主目录为 `nbphysics-exam-design/`。本版保留 NBphysics 原排版器、公式模块、绘图模块、原试卷模板和字体规则。

| 已做的检查 | 结果 |
|---|---|
| 浙江题位与复算工具 | 27 项测试通过，包括近期与历史分流、题位与模块分开、师生隔离、改图后记录过期、选择题问法、量纲、漏算和临界等号 |
| 原绘图工具 | 49 个样例自检通过，另以实际大小查看发布示例 |
| 第 14 题实验小题 | 三问共 6 分。图上读得 132 kPa，体积差与压强比另算得 3.0 mL。用未参与求参的数据比较预测值与观察值。由命题者分步复核 |
| 第 16 题综合题 | 三问共 11 分。学生可见材料独立试做，能量法与分段动力学积分都得到 2.45 m。下限允许恰好触发，上限排除零速触板 |
| 成品 | 第 14 题师生版各 1 页。第 16 题学生版 1 页、教师版 2 页。检查打印 PDF 及 LibreOffice 渲染的 Word。未在 Microsoft Word、WPS 逐一实测 |

## 在源码仓库根目录复现

```sh
python -B tools/verify.py
python -B nbphysics-exam-design/scripts/draw.py --selftest
python -B nbphysics-exam-design/scripts/physcheck.py sim nbphysics-exam-design/assets/zj-case/motion.json
```

第一条调用测试，在临时目录导出两道题的学生稿并验证对应的分问记录，然后按 [文件清单](../tools/files.txt) 重建 dist 下的附件，逐字节对照本版校验值。使用 Python 3.9 或更新版本。另两条需安装[依赖](../requirements.txt)。调整技能源码后使用 `python tools/package.py` 生成新附件，确认新版本再更新校验清单。

## 结果怎样解释

- 八场选考的 152 个主编号用于定位，尚未逐题重新校勘全部原卷。讲义与模拟资料的 738 个位置可能重复，不进入真卷频次统计。
- 新题为教学模型，数据为设定值。自动检查能识别一部分结构、数值和记录错误，不能替代教师对图意、独立解法、合理另解与给分公平性的判断。
- 样题未经学生群体试测，没有实测难度、区分度或全网查重结论。
