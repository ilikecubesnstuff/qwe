import ast
import sys
from collections.abc import Generator
from pathlib import Path
from typing import Any

from rich import print

from .converters import convert


def error(msg: str) -> None:
    print(f"Error: {msg}")
    sys.exit(1)


def extract_bare_code_recursively(
    func_name, tree: ast.AST
) -> Generator[ast.AST, None, None]:
    found = False
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == func_name:
            if found:
                raise RuntimeError(
                    f"Multiple definitions of function '{func_name}' found."
                )
            func_def = node
            found = True
    if not found:
        raise RuntimeError(f"Function '{func_name}' not found.")

    for node in ast.walk(func_def):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                yield from extract_bare_code_recursively(node.func.id, tree)
    yield func_def


def extract_function_defs(tree: ast.AST) -> Generator[ast.FunctionDef, None, None]:
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            yield node


def extract_function_calls(tree: ast.AST) -> Generator[ast.Call, None, None]:
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            yield node


def execute(*all_codes: str) -> dict[str, Any]:
    *setup_codes, invocation_code = all_codes
    namespace: dict[str, Any] = {}
    for code in setup_codes:
        exec(code, namespace)
    exec(invocation_code, namespace)
    return namespace


def translate_arguments(*args: str) -> tuple[list, dict]:
    posargs = []
    kwargs = {}
    keywords_flag = False
    gen = iter(args)
    for arg in gen:
        if arg.startswith("--"):
            keywords_flag = True
            try:
                next_key = next(gen)
            except StopIteration:
                error(f"Expected value after keyword argument '{arg}'.")
            key = arg[2:]
            value = convert(next_key)
            kwargs[key] = value
        else:
            if keywords_flag:
                error(f"Positional arguments cannot follow keyword arguments.")
            else:
                value = convert(arg)
                posargs.append(value)
    return posargs, kwargs


def execute_whatever(raw_path: str, name: str, *args: str) -> Any:
    # validate path
    path = Path(raw_path).resolve()
    if not path.exists():
        error(f"Path '{path}' does not exist.")
    if not path.is_file():
        error(f"Path '{path}' is not a file.")
    if path.suffix != ".py":
        error(f"Path '{path}' is not a Python file.")

    # extract function definition
    tree = ast.parse(path.read_text())
    candidates = [func for func in extract_function_defs(tree) if func.name == name]
    if not candidates:
        error(f"No function named '{name}' found in '{path}'.")
    if len(candidates) > 1:
        error(f"Multiple functions named '{name}' found in '{path}'.")
    # func_def = candidates[0]

    # extract function definitions recursively
    bare_code_nodes = extract_bare_code_recursively(name, tree)
    bare_codes = []
    for node in bare_code_nodes:
        code_segment = ast.get_source_segment(path.read_text(), node)
        if code_segment:
            bare_codes.append(code_segment)

    # process arguments
    posargs, kwargs = translate_arguments(*args)
    posarg_string = ", ".join(repr(arg) for arg in posargs)
    kwarg_string = ", ".join(f"{key}={repr(value)}" for key, value in kwargs.items())
    all_args = ", ".join(filter(None, [posarg_string, kwarg_string]))
    invocation_string = f"result = {name}({all_args})"

    # execute function
    namespace = execute(*bare_codes, invocation_string)
    return namespace["result"]


def qwe() -> None:
    if len(sys.argv) < 3:
        error("Usage: qwe <path-to-python-file> <function-name> [args...]")
    result = execute_whatever(*sys.argv[1:])
    print(result)


if __name__ == "__main__":
    qwe()
