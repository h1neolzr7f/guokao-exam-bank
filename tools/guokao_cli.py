#!/usr/bin/env python3
"""Zero-dependency CLI toolkit for guokao-exam-bank (search, stats, quiz export & integrity validation)."""
from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CSV = ROOT / "题库_按题型_去重.csv"
VALID_ANSWERS = {"A", "B", "C", "D"}


def load_questions(csv_path: Path = DEFAULT_CSV) -> list[dict[str, str]]:
    with Path(csv_path).open("r", encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def filter_questions(
    rows: list[dict[str, str]],
    *,
    keyword: str = "",
    module: str = "",
    year: str = "",
) -> list[dict[str, str]]:
    kw = keyword.strip().lower()
    mod = module.strip()
    yr = year.strip()
    out: list[dict[str, str]] = []
    for r in rows:
        if mod and mod not in (r.get("题型一级", "") + "/" + r.get("题型二级", "")):
            continue
        if yr and yr not in r.get("出现年份", ""):
            continue
        if kw:
            hay = " ".join(
                r.get(k, "") for k in ("题干", "考点", "题型一级", "题型二级", "A", "B", "C", "D", "解析")
            ).lower()
            if kw not in hay:
                continue
        out.append(r)
    return out


def validate_bank(rows: list[dict[str, str]]) -> dict:
    seen_qids: set[str] = set()
    dup_qids: list[str] = []
    missing_stem = 0
    invalid_answer = 0
    for r in rows:
        qid = (r.get("qid") or "").strip()
        if qid in seen_qids:
            dup_qids.append(qid)
        seen_qids.add(qid)
        if not (r.get("题干") or "").strip():
            missing_stem += 1
        ans = (r.get("答案") or "").strip().upper()
        if ans and not set(ans).issubset(VALID_ANSWERS):
            invalid_answer += 1
    return {
        "total_rows": len(rows),
        "unique_qids": len(seen_qids),
        "duplicate_qids": len(dup_qids),
        "missing_stem": missing_stem,
        "invalid_answer": invalid_answer,
        "ok": len(dup_qids) == 0 and missing_stem == 0 and invalid_answer == 0,
    }


def export_quiz_markdown(rows: list[dict[str, str]], title: str = "国考行测自测练习卷") -> str:
    lines = [f"# {title}", "", f"> 共 {len(rows)} 题（由 `tools/guokao_cli.py` 自动抽题生成）", ""]
    answers: list[str] = []
    for idx, r in enumerate(rows, 1):
        lines.append(f"## 第 {idx} 题 [{r.get('题型一级', '')} · {r.get('题型二级', '')}]（{r.get('出现年份', '')}）")
        lines.append("")
        lines.append((r.get("题干") or "").strip())
        lines.append("")
        for opt in ("A", "B", "C", "D"):
            val = (r.get(opt) or "").strip()
            if val:
                lines.append(f"- **{opt}.** {val}")
        lines.append("")
        answers.append(f"{idx}. **{r.get('答案', '?')}**（考点：{r.get('考点', '-') or '-'}）")
    lines.extend(["---", "", "## 参考答案", "", *answers, ""])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python3 tools/guokao_cli.py", description="国考行测题库检索、抽题组卷与完整性校验工具")
    ap.add_argument("--csv", type=Path, default=DEFAULT_CSV, help="题库 CSV 路径（默认：题库_按题型_去重.csv）")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("stats", help="统计各模块与年份题目分布")
    sub.add_parser("validate", help="校验题库去重完整性与答案格式")

    p_search = sub.add_parser("search", help="按关键词/模块/年份检索题目")
    p_search.add_argument("keyword", nargs="?", default="", help="搜索关键词")
    p_search.add_argument("--module", default="", help="按题型模块过滤（如 资料分析 / 判断推理）")
    p_search.add_argument("--year", default="", help="按年份过滤（如 2026）")
    p_search.add_argument("--limit", type=int, default=10)

    p_quiz = sub.add_parser("quiz", help="按条件随机抽题并导出练习卷（Markdown / JSON）")
    p_quiz.add_argument("--module", default="", help="限定模块")
    p_quiz.add_argument("--year", default="", help="限定年份")
    p_quiz.add_argument("-n", "--count", type=int, default=10)
    p_quiz.add_argument("--seed", type=int, default=42)
    p_quiz.add_argument("-o", "--out", type=Path, default=None, help="导出文件路径（.md 或 .json）")

    args = ap.parse_args(argv)
    if not args.csv.is_file():
        print(f"error: CSV not found: {args.csv}", file=sys.stderr)
        return 2
    rows = load_questions(args.csv)

    if args.cmd == "stats":
        by_mod = Counter(r.get("题型一级", "未知") for r in rows)
        with_img = sum(1 for r in rows if r.get("含图", "").strip() in {"1", "True", "true", "是"})
        print(json.dumps({
            "total_unique_questions": len(rows),
            "with_images": with_img,
            "by_module": dict(by_mod.most_common()),
        }, indent=2, ensure_ascii=False))
        return 0

    if args.cmd == "validate":
        rep = validate_bank(rows)
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0 if rep["ok"] else 1

    if args.cmd == "search":
        hits = filter_questions(rows, keyword=args.keyword, module=args.module, year=args.year)
        preview = [
            {
                "qid": r.get("qid"),
                "module": f"{r.get('题型一级')}/{r.get('题型二级')}",
                "years": r.get("出现年份"),
                "answer": r.get("答案"),
                "stem": (r.get("题干") or "").replace("\n", " ")[:100],
            }
            for r in hits[: args.limit]
        ]
        print(json.dumps({"total_hits": len(hits), "shown": len(preview), "items": preview}, indent=2, ensure_ascii=False))
        return 0

    if args.cmd == "quiz":
        pool = filter_questions(rows, module=args.module, year=args.year)
        rng = random.Random(args.seed)
        picked = rng.sample(pool, min(args.count, len(pool)))
        if args.out and args.out.suffix.lower() == ".json":
            args.out.write_text(json.dumps(picked, indent=2, ensure_ascii=False), encoding="utf-8")
            print(f"exported {len(picked)} questions -> {args.out}")
        else:
            md = export_quiz_markdown(picked)
            if args.out:
                args.out.write_text(md, encoding="utf-8")
                print(f"exported {len(picked)} questions -> {args.out}")
            else:
                print(md)
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
