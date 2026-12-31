#!/usr/bin/env python3
"""打包 dist/einvoice-issue-helper.zip 與 .skill（內容相同，根目錄都是 einvoice-issue-helper/）。檔名帶 UTF-8 旗標。"""
import stat, time, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = "einvoice-issue-helper"
INCLUDE = ["SKILL.md", "README.md", "LICENSE", "config.example.json", "scripts", "references"]
SKIP = {".DS_Store", "__pycache__"}
DIST = ROOT / "dist"
DIST.mkdir(exist_ok=True)

files = []
for item in INCLUDE:
    p = ROOT / item
    if p.is_file():
        files.append(p)
    else:
        files += sorted(q for q in p.rglob("*") if q.is_file() and not (set(q.parts) & SKIP) and q.suffix != ".pyc")

for out in (DIST / f"{NAME}.zip", DIST / f"{NAME}.skill"):
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in files:
            info = zipfile.ZipInfo(f"{NAME}/" + p.relative_to(ROOT).as_posix(), date_time=time.localtime(p.stat().st_mtime)[:6])
            info.flag_bits |= 0x800
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, p.read_bytes())
    print(f"{out.name}: {len(files)} 個檔案, {out.stat().st_size} bytes")
