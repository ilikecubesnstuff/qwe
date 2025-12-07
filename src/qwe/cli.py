import ast
import sys
from pathlib import Path
from typing import Any

from .extract import extract_bare_nodes, name_loading_nodes, name_storing_nodes


def main() -> None:
    match sys.argv:
        case [_, "help"]:
            pass
        case [_, "ast", raw_path]:
            raw_file = Path(raw_path).read_text()
            tree = ast.parse(raw_file)
            print(ast.dump(tree, indent=4))
        case [_, "debug", raw_path, name, *args]:
            pass
        case [_, "globals", raw_path]:
            raw_file = Path(raw_path).read_text()
            tree = ast.parse(raw_file)
            stored_names = name_storing_nodes(tree)
            for node, names in stored_names.items():
                print(ast.unparse(node))
                print(f"  Names: {names}\n")

            print("\n\n\n\n")
            loaded_names = name_loading_nodes(tree)
            for node, names in loaded_names.items():
                print(ast.unparse(node))
                print(f"  Names: {names}\n")
        case [_, raw_path, name, *args]:
            # extract bare code
            path = Path(raw_path)
            if not path.exists():
                print(f"File '{raw_path}' does not exist.")
                return

            if not path.is_file():
                print(f"Path '{raw_path}' is not a file.")
                return

            if not path.suffix == ".py":
                print(f"File '{raw_path}' is not a Python file.")
                return

            if not name.isidentifier():
                print(f"'{name}' is not a valid Python identifier.")
                return

            raw_text = path.read_text()
            bare_nodes = extract_bare_nodes(name, ast.parse(raw_text))
            if not bare_nodes:
                print(f"No code found for '{name}' in {raw_path}.")
                return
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
            try:
                namespace: dict[str, Any] = {}
                exec(bare_code, namespace)
                func = namespace[name]
                if callable(func):
                    result = func(*pos_args, **kw_args)
                    print(result)
                else:
                    print(f"'{name}' is not callable.")
            except Exception as e:
                print(f"Error executing '{name}': {e}")
        case _:
            print("Usage: qwe-cli <command> [<args>]")
            print("Commands:")
            print("  help                     Show this help message")
            print(
                "  ast <file>               Display the AST of the specified Python file"
            )
            print(
                "  globals <file>           Extract and display global variable names from the specified Python file"
            )
            print(
                "  <file> <name> [<args>]   Execute the specified function from the Python file with optional arguments"
            )


if __name__ == "__main__":
    main()
