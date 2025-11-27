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


def extract_function_defs(tree: ast.AST) -> Generator[ast.FunctionDef, None, None]:
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            yield node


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
    func_def = candidates[0]

    # process arguments
    posargs, kwargs = translate_arguments(*args)
    posarg_string = ", ".join(repr(arg) for arg in posargs)
    kwarg_string = ", ".join(f"{key}={repr(value)}" for key, value in kwargs.items())
    all_args = ", ".join(filter(None, [posarg_string, kwarg_string]))
    invocation_string = f"{name}({all_args})"

    # execute function
    func_code = ast.get_source_segment(path.read_text(), func_def) or ""
    if not func_code:
        error(f"Could not retrieve source code for function '{name}'.")
    func_code += f"\n\nresult = {invocation_string}"

    result: Any = None
    exec(func_code)
    return result


def app() -> None:
    if len(sys.argv) < 3:
        error("Usage: qwe <path-to-python-file> <function-name> [args...]")
    result = execute_whatever(*sys.argv[1:])
    print(result)


if __name__ == "__main__":
    app()
