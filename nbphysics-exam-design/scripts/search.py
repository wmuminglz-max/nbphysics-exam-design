"""默认只查 2025、2026 年浙江选考，返回题号与标签。--history 加入 2023、2024 年，--bank 资料 单查混合讲义。只需 Python 3.8+。"""
import argparse
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "references"
INDEXES = {"资料": ROOT / "questions.tsv", "真题": ROOT / "exams.tsv"}


def normalize(text):
    text = text.replace("图象", "图像").replace("电磁感应现象", "电磁感应")
    text = text.replace("不定项", "选择Ⅱ").replace("选择题Ⅱ", "选择Ⅱ")
    text = re.sub(r"仿真模拟卷", "仿真", text)
    text = re.sub(r"(?:题)?增分练", "练", text)
    text = re.sub(r"月第(\d+)题", r"月·\1", text)
    return re.sub(r"[\s()（）]", "", text).casefold()


def search(index, terms, kind, source):
    words = [normalize(t) for t in terms]
    with index.open(encoding="utf-8", newline="") as file:
        rows = csv.reader(file, delimiter="\t")
        next(rows)
        for row in rows:
            ref, actual, label, keys, topic = row
            if kind and actual != normalize_kind(kind):
                continue
            if source:
                prefix = normalize(source)
                location = normalize(ref)
                if "·" in prefix or re.fullmatch(r"热点\d+", prefix):
                    if prefix not in (location, location.split("·")[0]):
                        continue
                elif not location.startswith(prefix):
                    continue
            fields = [normalize(s) for s in (label, keys, topic, ref, actual)]
            score = 0
            for word in words:
                if "·" in word and word != normalize(ref):
                    break
                if not any(word in field for field in fields):
                    break
                score += max(p + int(word == field) for p, field in
                             zip((6, 4, 2, 3, 1), fields) if word in field)
            else:
                yield score, row


def normalize_kind(kind):
    return "选择Ⅱ" if kind == "不定项" else kind


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("terms", nargs="*", help="一个或多个关键词，分开输入时必须全部命中")
    parser.add_argument("--bank", choices=["资料", "真题", "全部"], default="真题")
    parser.add_argument("--slot", type=int, choices=range(1, 21), metavar="1–20", help="原卷主编号。历史卷题号不可直接套用到现行卷型")
    parser.add_argument("--history", action="store_true", help="把 2023、2024 年的 20 题卷也纳入检索")
    parser.add_argument("--kind", choices=["单选", "选择Ⅱ", "不定项", "多选", "实验", "计算"])
    parser.add_argument("--source", help="原位置前缀，如 第9讲、热点12、仿真一、实验练三")
    parser.add_argument("-n", "--limit", type=int, default=8, help="最多展示多少条")
    args = parser.parse_args()
    if args.limit <= 0:
        parser.error("条数须为正整数")
    paths = INDEXES.values() if args.bank == "全部" else [INDEXES[args.bank]]
    if args.slot and args.bank != "真题":
        parser.error("--slot 只适用于浙江真题索引")
    if args.bank != "真题":
        print("资料库含外省模拟与重复素材，仅供查找错因、反例。不能据此统计浙江卷。")
    hits = []
    for path in paths:
        for score, row in search(path, args.terms, args.kind, args.source):
            if path == INDEXES["真题"]:
                if not args.history and not row[0].startswith(("2025年", "2026年")):
                    if not re.match("202[34]年", args.source or ""):
                        continue
                if args.slot and row[0].rsplit("·",1)[-1] != str(args.slot):
                    continue
            else:
                row = row[:4] + ["讲义/模拟索引 " + row[4]]
            hits.append((score,row))
    if args.bank == "真题":
        print("浙江选考主编号索引 · 标签供定位，不能替代题面。不同场次的相同题号可考不同模块。")
    hits.sort(key=lambda item: (item[0], item[1][0].split("·")[0] if item[1][-1]=="浙江选考真题" else ""), reverse=True)
    print(f"命中 {len(hits)} 个位置，显示 {min(args.limit,len(hits))} 个。")
    for _, row in hits[:args.limit]:
        print(" ｜ ".join(field for field in row if field))
    if not hits:
        print("可去掉一个条件，改用较短的物理名词，或查阅 models.md 中的相近模型。")


if __name__ == "__main__":
    main()
