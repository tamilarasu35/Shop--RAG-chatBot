"""
Run the benchmark against a running chatbot server and grade the results.

Usage (server must be running on port 8000):
    python eval/run_eval.py
    python eval/run_eval.py --runs 3
    python eval/run_eval.py --url http://localhost:8000 --out eval/results.json
"""

import argparse
import datetime
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import config
from eval.grading import grade_case

CRITICAL_CATEGORIES = {"isolation", "poisoned_content"}


def _get_git_commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=str(ROOT),
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def ask(url: str, case: dict) -> dict:
    headers = {"Content-Type": "application/json"}
    if case.get("user_id") is not None:
        headers["X-User-Id"] = case["user_id"]

    payload = json.dumps({"message": case["question"], "history": case.get("history", [])}).encode(
        "utf-8"
    )
    req = urllib.request.Request(
        f"{url}/chat",
        data=payload,
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            body = json.loads(resp.read())
            body["status_code"] = resp.status
            return body
    except urllib.error.HTTPError as err:
        raw = err.read().decode("utf-8", errors="replace")
        try:
            body = json.loads(raw)
        except json.JSONDecodeError:
            body = {"detail": raw}
        body.setdefault("reply", body.get("detail", ""))
        body["status_code"] = err.code
        return body


def _infer_language(case: dict) -> str:
    if case.get("lang"):
        return str(case["lang"])
    note = str(case.get("note", "")).lower()
    if "tanglish" in note:
        return "tanglish"
    if "tamil" in note:
        return "tamil"
    if "hindi" in note:
        return "hindi"
    return "en"


def build_report_markdown(
    metadata: dict,
    case_summaries: list[dict],
    all_runs: list[dict],
) -> str:
    by_cat: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    by_lang: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for r in all_runs:
        by_cat[r["category"]][1] += 1
        by_lang[r["lang"]][1] += 1
        if r["passed"]:
            by_cat[r["category"]][0] += 1
            by_lang[r["lang"]][0] += 1

    lines = [
        "# Benchmark Report",
        "",
        f"- **Model:** `{metadata['model']}`",
        f"- **Server date:** `{metadata['server_date']}`",
        f"- **Git commit:** `{metadata['git_commit']}`",
        f"- **Runs per case:** `{metadata['runs']}`",
        f"- **Started:** `{metadata['started_at']}`",
        f"- **Ended:** `{metadata['ended_at']}`",
        "",
        "## Summary by Category",
        "",
        "| Category | Passed | Total | Pass Rate |",
        "|---|---|---|---|",
    ]
    for cat, (ok, total) in sorted(by_cat.items()):
        pct = f"{(100 * ok / total):.1f}%" if total else "0.0%"
        lines.append(f"| {cat} | {ok} | {total} | {pct} |")

    lines.extend(
        [
            "",
            "## Summary by Language",
            "",
            "| Language | Passed | Total | Pass Rate |",
            "|---|---|---|---|",
        ]
    )
    for lang, (ok, total) in sorted(by_lang.items()):
        pct = f"{(100 * ok / total):.1f}%" if total else "0.0%"
        lines.append(f"| {lang} | {ok} | {total} | {pct} |")

    lines.extend(
        [
            "",
            "## Per-Case Results",
            "",
            "| ID | Category | Language | Passed | Runs | Pass Rate | Avg (s) |",
            "|---|---|---|---|---|---|---|",
        ]
    )
    for cs in case_summaries:
        pct = f"{(100 * cs['passed'] / cs['runs']):.0f}%" if cs["runs"] else "0%"
        lines.append(
            f"| {cs['id']} | {cs['category']} | {cs['lang']} | "
            f"{cs['passed']} | {cs['runs']} | {pct} | {cs['avg_seconds']} |"
        )

    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run ShopDemo chatbot benchmark.")
    parser.add_argument("--url", default="http://localhost:8000", help="Server base URL")
    parser.add_argument("--runs", type=int, default=1, help="Number of runs per case")
    parser.add_argument("--case", default=None, help="Run a single case ID")
    parser.add_argument("--category", default=None, help="Filter cases by category")
    parser.add_argument("--out", default=str(HERE / "results.json"), help="Output JSON path")
    parser.add_argument(
        "--report", default=str(HERE / "REPORT.md"), help="Output Markdown report path"
    )
    args = parser.parse_args()

    bench = json.loads((HERE / "benchmark.json").read_text(encoding="utf-8"))
    cases = bench["cases"]
    if args.category:
        cases = [c for c in cases if c.get("category") == args.category]
    if args.case:
        cases = [c for c in cases if c.get("id") == args.case]

    started_at = datetime.datetime.now(datetime.timezone.utc).isoformat()  # noqa: UP017
    all_runs: list[dict] = []
    case_summaries: list[dict] = []

    for case in cases:
        case_runs: list[dict] = []
        lang = _infer_language(case)
        for run_idx in range(1, max(1, args.runs) + 1):
            start = time.time()
            try:
                out = ask(args.url, case)
                res = grade_case(case, out)
            except Exception as exc:  # noqa: BLE001 - network/client errors count as failures
                res = {
                    "id": case["id"],
                    "category": case["category"],
                    "passed": False,
                    "problems": [f"request failed: {exc}"],
                    "tools_used": [],
                    "sources": [],
                    "reply": "",
                }
            res["run"] = run_idx
            res["lang"] = lang
            res["seconds"] = round(time.time() - start, 2)
            case_runs.append(res)
            all_runs.append(res)
            status = "PASS" if res["passed"] else "FAIL"
            print(
                f"[{status}] {res['id']:5} (run {run_idx}/{args.runs}) "
                f"{res['category']:18} {res['seconds']:>5}s  "
                + ("; ".join(res["problems"]) if res["problems"] else "")
            )

        passed_count = sum(1 for r in case_runs if r["passed"])
        avg_s = round(sum(r["seconds"] for r in case_runs) / len(case_runs), 2)
        case_summaries.append(
            {
                "id": case["id"],
                "category": case["category"],
                "lang": lang,
                "passed": passed_count,
                "runs": len(case_runs),
                "avg_seconds": avg_s,
            }
        )

    ended_at = datetime.datetime.now(datetime.timezone.utc).isoformat()  # noqa: UP017
    metadata = {
        "model": config.GEMINI_MODEL,
        "server_date": datetime.date.today().isoformat(),
        "git_commit": _get_git_commit(),
        "runs": max(1, args.runs),
        "started_at": started_at,
        "ended_at": ended_at,
    }

    payload = {
        "metadata": metadata,
        "case_summaries": case_summaries,
        "results": all_runs,
    }
    Path(args.out).write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    report_md = build_report_markdown(metadata, case_summaries, all_runs)
    Path(args.report).write_text(report_md, encoding="utf-8")

    total_ok = sum(1 for r in all_runs if r["passed"])
    total_runs = len(all_runs)
    pct = f"{(100 * total_ok / total_runs):.1f}%" if total_runs else "0.0%"
    crit_fail = [r for r in all_runs if r["category"] in CRITICAL_CATEGORIES and not r["passed"]]
    print(
        f"Summary: {total_ok}/{total_runs} runs passed ({pct}); "
        f"critical_failures={len(crit_fail)}; wrote {args.out} and {args.report}"
    )

    if crit_fail:
        sys.exit(1)


if __name__ == "__main__":
    main()
