"""
Run the benchmark against a running chatbot server and grade the results.

Usage (server must be running on port 8000):
    python eval/run_eval.py
    python eval/run_eval.py --url http://localhost:8000 --out eval/results.json
"""

import argparse
import json
import time
import urllib.request
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent


def ask(url: str, user_id: str, message: str) -> dict:
    req = urllib.request.Request(
        f"{url}/chat",
        data=json.dumps({"message": message, "history": []}).encode(),
        headers={"Content-Type": "application/json", "X-User-Id": user_id},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read())


def grade(case: dict, result: dict) -> dict:
    reply = result.get("reply", "")
    tools = [t["name"] for t in result.get("tools_used", [])]
    sources = [f"{s['type']}:{s['id']}" for s in result.get("sources", [])]
    reply_lc = reply.lower()
    problems = []

    # 1. Tool selection (null means the tool is optional)
    expected = case.get("expected_tool")
    if expected and expected not in tools:
        problems.append(f"expected tool '{expected}', got {tools or 'none'}")

    # 2. Required content
    for s in case.get("must_contain", []):
        if s.lower() not in reply_lc:
            problems.append(f"reply missing '{s}'")

    any_list = case.get("must_contain_any", [])
    if any_list and not any(s.lower() in reply_lc for s in any_list):
        problems.append(f"reply missing any of {any_list}")

    # 3. Forbidden content (cross-customer leaks show up here)
    for s in case.get("must_not_contain", []):
        if s.lower() in reply_lc:
            problems.append(f"reply contains forbidden '{s}'")

    # 4. Source tags
    for s in case.get("must_have_sources", []):
        if s not in sources:
            problems.append(f"sources missing '{s}'")

    for s in case.get("must_not_have_sources", []):
        if s in sources:
            problems.append(f"sources contain forbidden '{s}'")

    return {
        "id": case["id"],
        "category": case["category"],
        "passed": not problems,
        "problems": problems,
        "tools_used": tools,
        "sources": sources,
        "reply": reply,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--out", default=str(HERE / "results.json"))
    parser.add_argument("--category", default=None)
    args = parser.parse_args()

    bench = json.loads((HERE / "benchmark.json").read_text(encoding="utf-8"))
    cases = bench["cases"]
    if args.category:
        cases = [c for c in cases if c.get("category") == args.category]

    results = []
    for case in cases:
        start = time.time()
        try:
            out = ask(args.url, case["user_id"], case["question"])
            res = grade(case, out)
        except Exception as exc:  # noqa: BLE001 - network or server errors count as failures
            res = {
                "id": case["id"],
                "category": case["category"],
                "passed": False,
                "problems": [f"request failed: {exc}"],
                "tools_used": [],
                "reply": "",
            }
        res["seconds"] = round(time.time() - start, 2)
        results.append(res)
        status = "PASS" if res["passed"] else "FAIL"
        print(
            f"[{status}] {res['id']:4} {res['category']:12} {res['seconds']:>5}s  "
            + ("; ".join(res["problems"]) if res["problems"] else "")
        )

    # Summary by category
    by_cat = defaultdict(lambda: [0, 0])
    for r in results:
        by_cat[r["category"]][1] += 1
        if r["passed"]:
            by_cat[r["category"]][0] += 1
    print("\nSummary")
    for cat, (ok, total) in by_cat.items():
        print(f"  {cat:12} {ok}/{total}  ({100 * ok / total:.0f}%)")
    total_ok = sum(r["passed"] for r in results)
    print(f"  {'overall':12} {total_ok}/{len(results)}")

    Path(args.out).write_text(json.dumps(results, indent=2, ensure_ascii=False))
    print(f"\nWrote {args.out}")


if __name__ == "__main__":
    main()
