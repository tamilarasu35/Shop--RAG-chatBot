from app.llm import build_system_prompt


def test_system_prompt_contains_clarifying_and_no_change_rules() -> None:
    prompt = build_system_prompt("2026-12-18").lower()
    assert "more than one order or product" in prompt
    assert "do not guess" in prompt
    assert "never say a change was made" in prompt
    assert "help@shopdemo.example" in prompt
