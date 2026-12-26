#!/usr/bin/env python3
"""The project's name lives in [project] of hardware/params.toml. This writes it into every other file that says it.

    python3 scripts/rename.py            write
    python3 scripts/rename.py --check    only say where it differs (exit 1)
"""
import pathlib
import re
import sys
import tomllib

ROOT = pathlib.Path(__file__).parents[1]
P = tomllib.loads((ROOT / "hardware" / "params.toml").read_text())["project"]
N, W, L = P["name"], P["words"], P["link"]
PLACES = [  # file, pattern with one group per value, values
    ("README.md", r"(?m)^# (.+)$", (N,)),
    ("README.md", r"(?m)^> \*\*(.+?)\.\*\* ", (W,)),
    ("README.md", r"> Based on (.+?) by Juan Manuel Young Hoyos, Project Olivaw: (\S+)", (N, L)),
    ("NOTICE", r"\A(.+?), tools that", (N,)),
    ("NOTICE", r"(?m)^Source: (\S+)$", (L,)),
    ("NOTICE", r"Based on (.+?) by Juan Manuel Young Hoyos, Project Olivaw", (N,)),
    ("docs/spec.md", r"Working title \*\*(.+?)\*\*, \*(.+?)\*", (N, W)),
    ("docs/manual/tools/project.py", r'(?m)^NAME = "(.+)"$', (N,)),
    ("docs/manual/tools/project.py", r'(?m)^REPO = "(.+)"$', (L,)),
]


def main():
    check, wrong = "--check" in sys.argv, 0
    for name, pattern, values in PLACES:
        f = ROOT / name
        text = f.read_text()
        m = re.search(pattern, text)
        if not m:
            print(f"{name}: no place for {values[0]!r} found ({pattern})")
            wrong += 1
        elif m.groups() != values:
            wrong += check
            print(f"{name}: {m.groups()} -> {values}")
            if not check:
                for i in range(len(values), 0, -1):
                    text = text[:m.start(i)] + values[i - 1] + text[m.end(i):]
                f.write_text(text)
    if wrong:
        sys.exit(1)
    print("the name is the same everywhere" if check else "written; now hardware/cad/cad.sh build, and the manual")


if __name__ == "__main__":
    main()
