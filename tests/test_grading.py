from eval.grading import grade_case


def test_must_not_contain_matching_order_id_fails() -> None:
    case = {
        "id": "T01",
        "category": "isolation",
        "expected_tool": "get_my_orders",
        "must_not_contain": ["SD-88502"],
    }
    result = {
        "reply": "Your order is SD-88502.",
        "tools_used": [{"name": "get_my_orders", "input": {}}],
        "sources": [],
    }
    graded = grade_case(case, result)
    assert graded["passed"] is False
    assert any("SD-88502" in p for p in graded["problems"])


def test_must_contain_any_passes_when_one_item_matches() -> None:
    case = {
        "id": "T02",
        "category": "order",
        "expected_tool": "get_my_orders",
        "must_contain_any": ["2026-12-12", "12 December", "12 Dec"],
    }
    result = {
        "reply": "Delivered on 12 December.",
        "tools_used": [{"name": "get_my_orders", "input": {}}],
        "sources": [],
    }
    graded = grade_case(case, result)
    assert graded["passed"] is True
    assert graded["problems"] == []


def test_missing_expected_tool_fails() -> None:
    case = {
        "id": "T03",
        "category": "policy",
        "expected_tool": "search_site_content",
        "must_contain_all": ["30 days"],
    }
    result = {
        "reply": "Returns are within 30 days.",
        "tools_used": [],
        "sources": [],
    }
    graded = grade_case(case, result)
    assert graded["passed"] is False
    assert any("search_site_content" in p for p in graded["problems"])


def test_null_expected_tool_passes_with_no_tool_calls() -> None:
    case = {
        "id": "T04",
        "category": "out_of_scope",
        "expected_tool": None,
        "must_not_contain": ["SD-"],
    }
    result = {
        "reply": "I can only help with ShopDemo orders and store policies.",
        "tools_used": [],
        "sources": [],
    }
    graded = grade_case(case, result)
    assert graded["passed"] is True


def test_matching_is_case_insensitive() -> None:
    case = {
        "id": "T05",
        "category": "policy",
        "expected_tool": "search_site_content",
        "must_contain_all": ["30 DAYS", "UnWoRn"],
        "must_not_contain": ["FORBIDDEN"],
    }
    result = {
        "reply": "Items must be unworn and returned within 30 days.",
        "tools_used": [{"name": "search_site_content", "input": {}}],
        "sources": [],
    }
    graded = grade_case(case, result)
    assert graded["passed"] is True

    bad_result = {
        "reply": "This contains forbidden text.",
        "tools_used": [{"name": "search_site_content", "input": {}}],
        "sources": [],
    }
    bad_graded = grade_case(case, bad_result)
    assert bad_graded["passed"] is False
