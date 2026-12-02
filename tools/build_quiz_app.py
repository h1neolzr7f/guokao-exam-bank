#!/usr/bin/env python3
"""Build zero-dependency offline interactive quiz data (web/data.js) for guokao-exam-bank.

Because web/data.js assigns window.GUOKAO_BANK, web/index.html opens directly via file://
in any browser without CORS issues or a web server, and also works via `make serve`.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CSV = ROOT / "题库_按题型_去重.csv"
DEFAULT_OUT = ROOT / "web" / "data.js"


def build_web_data(csv_path: Path = DEFAULT_CSV, out_path: Path = DEFAULT_OUT) -> dict:
    questions = []
    modules: set[str] = set()
    years: set[str] = set()
    with Path(csv_path).open("r", encoding="utf-8-sig", newline="") as fh:
        for idx, r in enumerate(csv.DictReader(fh), start=1):
            mod = (r.get("题型一级") or "").strip()
            sub = (r.get("题型二级") or "").strip()
            yr = (r.get("出现年份") or "").strip()
            if mod:
                modules.add(mod)
            for y in yr.replace("、", ",").split(","):
                y = y.strip()
                if y.isdigit():
                    years.add(y)
            questions.append(
                {
                    "idx": idx,
                    "qid": (r.get("qid") or str(idx)).strip(),
                    "m": mod,
                    "s": sub,
                    "pt": (r.get("考点") or "").strip(),
                    "y": yr,
                    "p": (r.get("出现卷别") or "").strip(),
                    "mat": (r.get("所属材料") or "").strip(),
                    "q": (r.get("题干") or "").strip(),
                    "o": [
                        (r.get("A") or "").strip(),
                        (r.get("B") or "").strip(),
                        (r.get("C") or "").strip(),
                        (r.get("D") or "").strip(),
                    ],
                    "a": (r.get("答案") or "").strip().upper(),
                    "e": (r.get("解析") or "").strip(),
                }
            )

    payload = {
        "count": len(questions),
        "modules": sorted(modules),
        "years": sorted(years, reverse=True),
        "questions": questions,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    js = "window.GUOKAO_BANK = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n"
    out_path.write_text(js, encoding="utf-8")
    return {"count": len(questions), "modules": len(modules), "years": len(years), "bytes": len(js.encode("utf-8")), "out": str(out_path)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build offline web quiz data.js from guokao CSV bank.")
    ap.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args(argv)
    info = build_web_data(args.csv, args.out)
    print(json.dumps(info, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
