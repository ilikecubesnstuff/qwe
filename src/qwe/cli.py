import ast
import sys
from pathlib import Path
from typing import Any

from . import console
from .extract import extract_bare_nodes, name_loading_nodes, name_storing_nodes


def create_valid_path(raw_path: str) -> Path:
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


def get_bare_nodes(raw_text: str, name: str) -> list[ast.AST]:
    tree = ast.parse(raw_text)
    bare_nodes = extract_bare_nodes(name, tree)
    if not bare_nodes:
        console.error(f"No code found for '{name}'.")
        sys.exit(1)

    return bare_nodes


def main() -> None:
    match sys.argv:
        case [_, "help"]:
            console.send_help()

        case [_, "ast", raw_path]:
            path = create_valid_path(raw_path)
            raw_text = path.read_text()

            tree = ast.parse(raw_text)
            console.print(ast.dump(tree, indent=4))

        case [_, "ast", raw_path, name]:
            if not name.isidentifier():
                console.error(f"'{name}' is not a valid Python identifier.")
                sys.exit(1)

            path = create_valid_path(raw_path)
            raw_text = path.read_text()

            bare_nodes = get_bare_nodes(raw_text, name)
            for node in bare_nodes:
                console.print(ast.dump(node, indent=4))

        case [_, "debug", raw_path]:
            path = create_valid_path(raw_path)
            raw_text = path.read_text()

            tree = ast.parse(raw_text)
            loading_nodes = name_loading_nodes(tree)
            storing_nodes = name_storing_nodes(tree)

            for node in ast.iter_child_nodes(tree):
                console.print(ast.unparse(node))
                console.print(
                    f"  [bold turquoise2]Loads:[/bold turquoise2] {", ".join(loading_nodes.get(node, set())) or "None"}"
                )
                console.print(
                    f"  [bold orange1]Stores:[/bold orange1] {", ".join(storing_nodes.get(node, set())) or "None"}"
                )
                console.print()

        case [_, "debug", raw_path, name]:
            if not name.isidentifier():
                console.error(f"'{name}' is not a valid Python identifier.")
                sys.exit(1)

            path = create_valid_path(raw_path)
            raw_text = path.read_text()

            tree = ast.parse(raw_text)
            loading_nodes = name_loading_nodes(tree)
            storing_nodes = name_storing_nodes(tree)

            for node in extract_bare_nodes(name, tree):
                console.print(ast.unparse(node))
                console.print(
                    f"  [bold turquoise2]Loads:[/bold turquoise2] {", ".join(loading_nodes.get(node, set())) or "None"}"
                )
                console.print(
                    f"  [bold orange1]Stores:[/bold orange1] {", ".join(storing_nodes.get(node, set())) or "None"}"
                )
                console.print()

        case [_, raw_path, name, *args]:
            if not name.isidentifier():
                console.error(f"'{name}' is not a valid Python identifier.")
                sys.exit(1)

            path = create_valid_path(raw_path)
            raw_text = path.read_text()

            bare_nodes = get_bare_nodes(raw_text, name)
            bare_code = "\n".join(ast.unparse(node) for node in bare_nodes)

            # extract arguments
            pos_args = []
            kw_args = {}
            for arg in args:
                if "=" in arg:
                    key, value = arg.split("=", 1)
                    kw_args[key] = eval(value)
                else:
                    pos_args.append(eval(arg))

            # execute the function
            sys.path.append(str(path.parent))
            try:
                namespace: dict[str, Any] = {
                    "__file__": str(path),
                    "__name__": "__main__",
                }
                exec(bare_code, namespace)
                func = namespace[name]
                if callable(func):
                    result = func(*pos_args, **kw_args)
                    console.print(result)
                else:
                    console.error(f"'{name}' is not callable.")
            except Exception as e:
                console.error(f"Error executing '{name}': {e}")
        case _:
            console.error("Invalid command. Use 'qwe help' for usage information.")


if __name__ == "__main__":
    main()
