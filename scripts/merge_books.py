"""Group NCERT chapter PDFs into books and (optionally) merge each book into one PDF.

usage: .venv\Scripts\python scripts\merge_books.py SRC_DIR [--write OUT_DIR]
SRC_DIR holds one folder per book, named class first (10_Science, 7_Maths ...).
Without --write it only prints the plan (nothing is created).
Book = same 5-character NCERT code at the start of the file name (e.g. jemh1, kech1, kech2).
Order inside a book: front pages (ps) -> numbered chapters -> appendices/answers.
"""
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

from pypdf import PdfReader, PdfWriter

src = Path(sys.argv[1])
out = Path(sys.argv[sys.argv.index("--write") + 1]) if "--write" in sys.argv else None


SKIP_SUBJECTS = {"english", "hindi"}  # Hindi PDFs use a legacy font and extract as garbage; English is not in the project's set


def order(stem: str):
    rest = stem[5:].lower()
    if rest == "ps":
        return (0, 0, rest)
    if rest.isdigit():
        return (1, int(rest), rest)
    return (2, 0, rest)


groups = defaultdict(lambda: defaultdict(list))  # (class, subject) -> code -> files
for folder in sorted(p for p in src.iterdir() if p.is_dir()):
    m = re.match(r"^(\d{1,2})_(.+?)\d*$", folder.name)
    if not m:
        print("SKIP folder name:", folder.name)
        continue
    folder_cls, subject = int(m.group(1)), m.group(2).strip("_ ")
    if subject.lower() in SKIP_SUBJECTS:
        continue
    for f in folder.rglob("*"):
        if f.suffix.lower() == ".pdf" and f.is_file():
            code = f.stem[:5].lower()
            cls = ord(code[0]) - ord("a") + 1  # NCERT code letter: a=Class 1 ... l=Class 12
            if cls != folder_cls:
                print(f"NOTE: {f.parent.name}/{f.name} is a Class {cls} book (code {code}); filing under Class {cls}")
            groups[(cls, subject.lower())][code].append(f)

plan = []
for (cls, subject), codes in sorted(groups.items()):
    for i, (code, files) in enumerate(sorted(codes.items()), 1):
        files.sort(key=lambda p: order(p.stem))
        name = f"{cls}_{subject.title()}" + (f"_Part{i}" if len(codes) > 1 else "") + ".pdf"
        plan.append((name, code, files))

for name, code, files in plan:
    print(f"{name:32} code={code} files={len(files):2}  first={files[0].stem} last={files[-1].stem}")

if out:
    out.mkdir(parents=True, exist_ok=True)
    for name, code, files in plan:
        dest = out / name
        if dest.exists():
            print("have", name)
            continue
        w = PdfWriter()
        bad = []
        for f in files:
            try:
                w.append(PdfReader(str(f)))
            except Exception as e:  # keep going, report afterwards
                bad.append((f.name, str(e)[:80]))
        tmp = dest.with_suffix(".tmp")
        with open(tmp, "wb") as fh:
            w.write(fh)
        os.replace(tmp, dest)
        print("wrote", name, len(w.pages), "pages", f"skipped={bad}" if bad else "", flush=True)
