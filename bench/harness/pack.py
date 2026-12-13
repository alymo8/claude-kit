"""Pack a task folder (task.json, repo/, reference/, hidden/) into one bundle file.

python pack.py <task-dir> <bundle.txt>
"""

import pathlib
import sys


def pack(src: pathlib.Path, out: pathlib.Path) -> None:
    parts = []
    for p in sorted(src.rglob("*"), key=lambda p: (p.relative_to(src).parts[0] != "task.json", str(p))):
        if p.is_file() and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts:
            text = p.read_text(encoding="utf-8")
            if not text.endswith("\n"):
                text += "\n"
            parts.append(f"=== {p.relative_to(src).as_posix()} ===\n{text}")
    out.write_text("".join(parts), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    pack(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]))
