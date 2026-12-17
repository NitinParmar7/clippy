import json
from types import SimpleNamespace

import call_function as cf
from call_function import call_function


def run_fake_tool(return_value):
    cf.function_map["fake_tool"] = lambda **kwargs: return_value
    try:
        return cf.call_function(make_tool_call("fake_tool", "{}"))
    finally:
        del cf.function_map["fake_tool"]


def test_empty_results_become_no_output() -> None:
    for value in (None, "", "  \n"):
        result = run_fake_tool(value)
        check_valid_answer(result)
        assert result["content"] == "No output", f"{value!r} -> {result['content']!r}"


def test_normal_results_are_not_modified() -> None:
    result = run_fake_tool("  hi  ")
    assert result["content"] == "  hi  "


def make_tool_call(name: str, arguments: str, call_id: str = "call_1"):
    """Build a fake tool call shaped like the one the OpenAI client returns."""
    return SimpleNamespace(
        id=call_id,
        type="function",
        function=SimpleNamespace(name=name, arguments=arguments),
    )


def check_valid_answer(result, call_id: str = "call_1") -> None:
    """The contract: every tool call gets a well-formed answer."""
    assert isinstance(result, dict), f"expected dict, got {type(result)}"
    assert result["role"] == "tool"
    assert result["tool_call_id"] == call_id
    assert isinstance(result["content"], str), (
        f"content must be str, got {type(result['content']).__name__}"
    )
    assert result["content"].strip(), "content must not be empty"
    json.dumps(result)  # must be serializable, since the API client will do this


def test_invalid_json() -> None:
    result = call_function(make_tool_call("get_file_content", "{not json"))
    check_valid_answer(result)
    assert result["content"].startswith("Error")


def test_wrong_argument_name() -> None:
    result = call_function(make_tool_call("get_file_content", '{"path": "main.py"}'))
    check_valid_answer(result)
    assert result["content"].startswith("Error")


def test_missing_required_argument() -> None:
    result = call_function(make_tool_call("get_file_content", "{}"))
    check_valid_answer(result)
    assert result["content"].startswith("Error")


def test_json_list_instead_of_object() -> None:
    result = call_function(make_tool_call("get_files_info", "[1, 2]"))
    check_valid_answer(result)
    assert result["content"].startswith("Error")


def test_json_null() -> None:
    result = call_function(make_tool_call("get_files_info", "null"))
    check_valid_answer(result)
    assert result["content"].startswith("Error")


def test_unknown_function() -> None:
    result = call_function(make_tool_call("delete_everything", "{}"))
    check_valid_answer(result)
    assert "delete_everything" in result["content"]


def test_valid_call_still_works() -> None:
    result = call_function(make_tool_call("get_files_info", '{"directory": "."}'))
    check_valid_answer(result)
    assert "main.py" in result["content"]


def test_empty_arguments_string() -> None:
    result = call_function(make_tool_call("get_files_info", ""))
    check_valid_answer(result)


def test_call_id_is_preserved() -> None:
    result = call_function(make_tool_call("get_file_content", "{oops", "call_xyz"))
    check_valid_answer(result, "call_xyz")


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"PASS  {t.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"FAIL  {t.__name__}: {type(e).__name__}: {e}")
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    raise SystemExit(1 if failed else 0)
