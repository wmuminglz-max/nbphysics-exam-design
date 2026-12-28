"""按能力、物理概念或资料位置检索命题方法。只读本地 TSV，Python 3.8+。"""
import argparse
import csv
import re
import sys
from pathlib import Path

REF = Path(__file__).resolve().parents[1] / "references"


def read_table(name):
    with (REF / name).open(encoding="utf-8-sig", newline="") as src:
        return list(csv.reader(src, delimiter="\t"))[1:]


def norm(s):
    return re.sub(r"\s", "", s.replace("图象", "图像")).casefold()


def find(terms, include_sources=False):
    origins = {row[0]: " ".join(row[2:4]) for row in read_table("questions.tsv")} if include_sources else {}
    found = []
    for row in read_table("methods.tsv"):
        fields = list(map(norm, row + [" ".join(origins.get(r,"") for r in row[6].split("、"))]))
        scores = [max([w for field, w in zip(fields, (10, 8, 9, 6, 4, 5, 7, 2))
                       if norm(word) in field] or [0]) for word in terms]
        if all(scores):
            found.append((sum(scores), row))
    return [row for _, row in sorted(found, key=lambda t: -t[0])]


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("terms", nargs="+", help="如 共速、反推、波形、09，多个词取交集")
    parser.add_argument("--sources",action="store_true",help="扩展搜索讲义标签，仅用于错因迁移")
    parser.add_argument("-n", type=int, default=3)
    args = parser.parse_args()
    if args.n < 1:
        parser.error("条数须大于 0")
    hits = find(args.terms, args.sources)
    print("方法索引 · 只取判断和反例。题位、难度以浙江选考实卷为据。")
    for num, topic, method, judge, idea, limit, refs in hits[:args.n]:
        print(f"{num}  {topic}｜{method}\n  判断  {judge}\n  迁移  {idea}\n  检验  {limit}\n  讲义位置  {refs}")
    if not hits:
        print("未收录此方法。按考查目标独立设计，或换用更短的关键词。")

