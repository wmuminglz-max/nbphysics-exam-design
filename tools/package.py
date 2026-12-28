"""从发布清单构建字节一致的技能包。只读取清单中的文件，不访问网络。"""
import hashlib
import io
import json
from pathlib import Path
import shutil
from zipfile import ZipFile, ZipInfo, ZIP_STORED

ROOT = Path(__file__).resolve().parent.parent
NAME = "nbphysics-exam-design"
DIST = ROOT / "dist"


def build():
    package = ROOT / NAME
    files = (ROOT / "tools" / "files.txt").read_text(encoding="utf-8").splitlines()
    if not files or files[0] != "SKILL.md" or len(files) != len(set(files)):
        raise ValueError("请核对安装包清单的入口及重复路径")
    data = io.BytesIO()
    with ZipFile(data, "w", compression=ZIP_STORED) as archive:
        for path in files:
            f = package / path
            if (not f.is_file() or not f.resolve().is_relative_to(package.resolve())
                    or path != f.relative_to(package).as_posix() or ".." in f.relative_to(package).parts
                    or "\\" in path):
                raise ValueError(f"文件缺失或路径不合法 {path}")
            entry = ZipInfo(NAME + "/" + path, date_time=(2026, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (0o100755 if path.endswith(".sh") else 0o100644) << 16
            archive.writestr(entry, f.read_bytes())
    DIST.mkdir(exist_ok=True)
    output = DIST / (NAME + ".zip")
    output.write_bytes(data.getvalue())
    shutil.copyfile(output, output.with_suffix(".skill"))
    digest = hashlib.sha256(data.getvalue()).hexdigest()
    checks = "".join(f"{digest}  {NAME}.{ext}\n" for ext in ["zip", "skill"])
    (DIST / "SHA256SUMS.txt").write_bytes(checks.encode("ascii"))
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    metadata = {"name": NAME, "version": version, "sha256": digest}
    (DIST / "version.json").write_bytes((json.dumps(metadata, separators=(",", ":")) + "\n").encode("utf-8"))
    print("nbphysics-v" + version, len(files), "files")
    print(checks, end="")


if __name__ == "__main__":
    build()
