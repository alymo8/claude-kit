"""Expand a task bundle: one text file holding many files, each after a line `=== <path> ===`."""

import pathlib
import sys


def parse(bundle: pathlib.Path) -> dict[str, str]:
    files, cur, buf = {}, None, []
    for line in bundle.read_text(encoding="utf-8").splitlines(keepends=True):
        if line.startswith("=== ") and line.rstrip().endswith(" ==="):
            if cur:
                files[cur] = "".join(buf)
            cur, buf = line.strip()[4:-4].strip(), []
        else:
            buf.append(line)
    if cur:
        files[cur] = "".join(buf)
    return files


def read(bundle: pathlib.Path, path: str) -> str:
    return parse(bundle)[path]


def expand(bundle: pathlib.Path, dest: pathlib.Path, prefix: str = "") -> list[str]:
    files = parse(bundle)
    out = []
    for path, text in files.items():
        if prefix and not path.startswith(prefix):
            continue
        rel = path[len(prefix):] if prefix else path
        p = dest / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="\n")
        out.append(rel)
    return out


if __name__ == "__main__":
    print(expand(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else ""))
