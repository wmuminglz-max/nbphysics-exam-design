"""复现本版测试，复核题稿、师生隔离和安装包。"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile

from package import build, ROOT, NAME, DIST


def require(condition, summary):
    if not condition:
        raise ValueError(summary)


def run(script, *args):
    subprocess.run([sys.executable, "-B", "-X", "utf8", str(ROOT / NAME / "scripts" / script),
                    *[str(s) for s in args]], check=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})


def main():
    base = ROOT / NAME
    examples = ROOT / "examples"
    case = base / "assets" / "zj-case"
    run("test_zj.py")
    for n, source, proof in [(14, examples / "q14.md", examples / "q14-proof.json"),
                              (16, case / "paper.md", case / "proof.json")]:
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "review"
            run("zjreview.py", "blind", source, "-o", folder)
            require("评分细则" not in (folder / "student.md").read_text(encoding="utf-8"), "学生稿含评分")
            require(str(n) in json.loads(proof.read_text(encoding="utf-8"))["items"], "题号不符")
            shutil.copyfile(proof, folder / "proof.json")
            run("zjreview.py", "check", source, "-o", folder)
        for edition in ["student", "teacher"]:
            f = examples / f"q{n}-{edition}.docx"
            with ZipFile(f) as doc:
                xml = doc.read("word/document.xml").decode("utf-8")
                require(("评分细则" in xml) == (edition == "teacher"), f"{f.name} 师生内容混用")
                require(xml.count("<w:drawing>") == (1 if n == 14 else 2), f"{f.name} 图片数量不符")
            require(f.with_suffix(".pdf").read_bytes().startswith(b"%PDF"), "PDF 缺失")
    filenames = [NAME + ".zip", NAME + ".skill", "SHA256SUMS.txt", "version.json"]
    shipped = {f: (DIST / f).read_bytes() for f in filenames if (DIST / f).is_file()}
    build()
    for f, data in shipped.items():
        require((DIST / f).read_bytes() == data, f"原 dist/{f} 与重新构建的文件不同，请复核后再发布")
    require((DIST / "SHA256SUMS.txt").read_bytes() == (ROOT / "docs" / "SHA256SUMS.txt").read_bytes(),
            "本地源码构建出的附件与发布清单不一致")
    with ZipFile(DIST / (NAME + ".zip")) as z:
        require(z.testzip() is None, "ZIP 内容损坏")
        for f in z.namelist():
            require(z.read(f) == (ROOT / f).read_bytes(), f"文件内容有变化 {f}")
    require((DIST / (NAME + ".zip")).read_bytes() == (DIST / (NAME + ".skill")).read_bytes(),
            "两份安装包不一致")
    print("两道样题复核、师生版结构及发布包校验全部通过。")


if __name__ == "__main__":
    main()
