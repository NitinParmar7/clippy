import os
import tempfile

from call_function import available_functions
from functions.run_python_file import run_python_file

VALID_TYPES = {"string", "number", "integer", "boolean", "array", "object", "null"}


def walk(node, path):
    """Yield (path, schema_dict) for every schema dict nested inside `node`."""
    if isinstance(node, dict):
        yield path, node
        for key, value in node.items():
            yield from walk(value, f"{path}.{key}")
    elif isinstance(node, list):
        for i, value in enumerate(node):
            yield from walk(value, f"{path}[{i}]")


def test_schema_types_are_valid() -> None:
    for tool in available_functions:
        name = tool["function"]["name"]
        for path, node in walk(tool["function"]["parameters"], name):
            if "type" in node and isinstance(node["type"], str):
                assert node["type"] in VALID_TYPES, (
                    f"{path}: {node['type']!r} is not a JSON Schema type"
                )


def test_arrays_declare_items() -> None:
    for tool in available_functions:
        name = tool["function"]["name"]
        for path, node in walk(tool["function"]["parameters"], name):
            if node.get("type") == "array":
                assert "items" in node, f"{path}: array is missing 'items'"


def test_every_property_has_a_description() -> None:
    for tool in available_functions:
        name = tool["function"]["name"]
        props = tool["function"]["parameters"].get("properties", {})
        for prop, schema in props.items():
            assert "description" in schema, f"{name}.{prop} has no description"


def test_run_python_file_rejects_string_args() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(tmp, "show.py"), "w") as f:
            f.write("import sys\nprint(sys.argv[1:])\n")

        good = run_python_file(tmp, "show.py", ["hello world"])
        assert "['hello world']" in good, good

        bad = run_python_file(tmp, "show.py", "hello world")  # a str, not a list
        assert bad.startswith("Error"), f"string args should be rejected, got: {bad!r}"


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
