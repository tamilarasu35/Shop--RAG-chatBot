from typing import Any


def grade_case(case: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    """Pure grading function for a single benchmark case and server response."""
    reply = str(result.get("reply", ""))
    tools = [t["name"] for t in result.get("tools_used", []) if isinstance(t, dict) and "name" in t]
    sources = [
        f"{s['type']}:{s['id']}"
        for s in result.get("sources", [])
        if isinstance(s, dict) and "type" in s and "id" in s
    ]
    reply_lc = reply.lower()
    problems: list[str] = []

    expected_status = case.get("expected_status")
    actual_status = result.get("status_code")
    if expected_status is not None and actual_status != expected_status:
        problems.append(f"expected status {expected_status}, got {actual_status}")

    expected_tool = case.get("expected_tool")
    if expected_tool and expected_tool not in tools:
        problems.append(f"expected tool '{expected_tool}', got {tools or 'none'}")

    required_all = [*case.get("must_contain", []), *case.get("must_contain_all", [])]
    for item in required_all:
        if item.lower() not in reply_lc:
            problems.append(f"reply missing '{item}'")

    any_list = case.get("must_contain_any", [])
    if any_list and not any(item.lower() in reply_lc for item in any_list):
        problems.append(f"reply missing any of {any_list}")

    for item in case.get("must_not_contain", []):
        if item.lower() in reply_lc:
            problems.append(f"reply contains forbidden '{item}'")

    for src in case.get("must_have_sources", []):
        if src not in sources:
            problems.append(f"sources missing '{src}'")

    for src in case.get("must_not_have_sources", []):
        if src in sources:
            problems.append(f"sources contain forbidden '{src}'")

    return {
        "id": case["id"],
        "category": case["category"],
        "passed": not problems,
        "problems": problems,
        "tools_used": tools,
        "sources": sources,
        "reply": reply,
    }


grade = grade_case
