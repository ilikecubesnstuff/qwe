import ast
import sys
from pathlib import Path
from typing import Any

from . import console


def validate_path(raw_path: str) -> Path:
    path = Path(raw_path)
    if not path.exists():
        console.error(f"File '{raw_path}' does not exist.")
        sys.exit(1)

    if not path.is_file():
        console.error(f"Path '{raw_path}' is not a file.")
        sys.exit(1)

    if not path.suffix == ".py":
        console.error(f"File '{raw_path}' is not a Python file.")
        sys.exit(1)

    return path


def get_ast(path: Path) -> ast.AST:
    with path.open("r", encoding="utf-8") as file:
        raw_text = file.read()

    tree = ast.parse(raw_text)
    return tree


def parse_arguments(raw_args: tuple[str, ...]) -> tuple[list[Any], dict[str, Any]]:
    pos_args = []
    kw_args = {}
    for arg in raw_args:
        if "=" in arg:
            key, value = map(str.strip, arg.split("=", 1))
            kw_args[key] = eval(value)
        else:
            pos_args.append(eval(arg))
    return pos_args, kw_args
