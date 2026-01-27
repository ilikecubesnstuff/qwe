import ast
import sys
from pathlib import Path
from typing import Any, Optional

from . import console
from .extract import _ast_loaded_names, _ast_stored_names, filter_nodes
from .util import get_ast, parse_arguments, validate_path

# colors
c_qwe = "medium_purple1"
c_cmd = "chartreuse3"
c_file = "dark_orange"
c_func = "indian_red1"
c_args = "dark_cyan"

# strings + string factories
s_qwe = f"[{c_qwe}]qwe[/{c_qwe}]"
s_qwe_title = f"The [bold {c_qwe}]Q[/bold {c_qwe}]uick [bold {c_qwe}]W[/bold {c_qwe}]hatever [bold {c_qwe}]E[/bold {c_qwe}]xecutor"
s_cmd = lambda x: f"[bold {c_cmd}]{x}[/bold {c_cmd}]"
s_file = lambda x: f"[not bold {c_file}]{x}[/not bold {c_file}]"
s_func = lambda x: f"[not bold {c_func}]{x}[/not bold {c_func}]"
s_args = lambda x: f"[not bold {c_args}]{x}[/not bold {c_args}]"


def cmd_help(*args) -> None:
    match args:
        case ("ast", *_):
            console.print(
                f"""
  {s_qwe} {s_cmd("ast")} {s_file("<file>")} {s_func(r"\[function]")}

Display the {s_cmd("abstract syntax tree")} (AST) of the specified {s_file("file")}. If a {s_func("function")}
name is provided, only the AST nodes related to that {s_func("function")} will be shown.
""".strip()
            )
        case ("debug", *_):
            console.print(
                f"""
  {s_qwe} {s_cmd("debug")} {s_file("<file>")} {s_func(r"\[function]")}

Display blocks of Python code, as separated by first-level nodes from the
abstract syntax tree (AST), extracted from the specified {s_file("file")}. Under each
block, the {s_cmd("variables that are loaded and stored")} within that block are shown.
If a {s_func("function")} name is provided, only the blocks related to that {s_func("function")} will
be shown.
""".strip()
            )
        case (name, *_):
            console.print(
                f"""
[i]"{s_cmd(name)}"[/i] is not a recognized command. Use {s_qwe} {s_cmd("help")} to see the list of available commands.
""".strip()
            )
        case tuple():
            console.print(
                f"""
{s_qwe} - {s_qwe_title}

  {s_qwe} {s_file('<file>')} {s_func('<function>')} {s_args(r'\[args...]')}

{s_qwe} is a command-line utility for executing {s_func('functions')} from Python {s_file('scripts')} as
though they were exposed in a command-line interface. {s_args('Arguments')} can be passed
positionally or as key-value pairs in the form {s_args('key=value')}. All {s_args('arguments')} are
evaluated as Python expressions, meaning standard data types and structures
can be passed in directly.

By default, {s_qwe} extracts the bare code required for executing the specified
{s_func('function')} from the given {s_file('file')}, along with any other functions or variables that
it depends on. This means that the rest of the {s_file('file')} need not contain working
Python code, though it does need to be valid Python syntax that can be parsed
into an [i]abstract syntax tree[/i] (AST). [i bold]Be wary of name collisions.[/i bold]

Example usage:
  {s_qwe} {s_file('script.py')} {s_func('test')} {s_args('42 "hello" key="value"')}

All commands:
  {s_qwe} {s_file('<file>')} {s_func('<function>')} {s_args(r'\[args...]')}  Execute a function from a file.
  {s_qwe} {s_cmd('ast')} {s_file('<file>')} {s_func(r'\[function]')}        Show AST of the file or specific function, optionally filtering for the function provided
  {s_qwe} {s_cmd('debug')} {s_file('<file>')} {s_func(r'\[function]')}      Show python code blocks alongside loaded/stored variables, optionally filtering for the function provided
  {s_qwe} {s_cmd('help')}                         Show this help message
""".strip()
            )


def cmd_ast(raw_path: str, name: Optional[str] = None) -> None:
    if name is not None and not name.isidentifier():
        console.error(f"{s_func(name)} is not a valid Python identifier.")
        return

    path = validate_path(raw_path)
    tree = get_ast(path)
    if name is None:
        console.print(ast.dump(tree, indent=4))
        return

    nodes = filter_nodes(tree, name)
    for node in nodes:
        console.print(ast.dump(node, indent=4))


def cmd_debug(raw_path: str, name: Optional[str] = None) -> None:
    path = validate_path(raw_path)
    if name is not None and not name.isidentifier():
        console.error(f"{s_func(name)} is not a valid Python identifier.")
        return

    tree = get_ast(path)
    nodes = (
        list(ast.iter_child_nodes(tree)) if name is None else filter_nodes(tree, name)
    )
    loaded_names = _ast_loaded_names(tree)
    stored_names = _ast_stored_names(tree)
    for node in nodes:
        console.print(ast.unparse(node))
        console.log(
            "Loads",
            ", ".join(loaded_names.get(node, set())) or "None",
            color="turquoise2",
        )
        console.log(
            "Stores",
            ", ".join(stored_names.get(node, set())) or "None",
            color="orange1",
        )
        console.print()


def cmd_qwe(raw_path: str, name: str, *raw_args: str) -> None:
    path = validate_path(raw_path)
    if not name.isidentifier():
        console.error(f"{s_func(name)} is not a valid Python identifier.")
        return

    tree = get_ast(path)
    nodes = filter_nodes(tree, name)
    if not nodes:
        console.error(f"Name {s_func(name)} not found.")
        sys.exit(1)
    bare_code = "\n".join(ast.unparse(node) for node in nodes)

    try:
        sys.path.append(str(path.parent))  # for local module imports
        pos_args, kw_args = parse_arguments(raw_args)
        namespace: dict[str, Any] = {
            "__file__": str(path),
            "__name__": "__main__",
        }
        exec(bare_code, namespace)

        if name not in namespace:
            console.error(f"Name {s_func(name)} not found.")
            sys.exit(1)
        func = namespace[name]

        if not callable(func):
            console.error(f"{s_func(name)} is not callable.")
            sys.exit(1)
        result = func(*pos_args, **kw_args)

        console.log("Return", str(result), color="yellow")

    except Exception as e:
        console.error(f"{e}")


def main() -> None:
    match sys.argv:
        # help command
        case [_, "help", *args]:
            cmd_help(*args)

        # ast command
        case [_, "ast"]:
            console.error("Please provide a file.")
        case [_, "ast", raw_path]:
            cmd_ast(raw_path)
        case [_, "ast", raw_path, name]:
            cmd_ast(raw_path, name)
        case [_, "ast", *args]:
            cmd_help("ast", *args)

        # debug command
        case [_, "debug"]:
            console.error("Please provide a file.")
        case [_, "debug", raw_path]:
            cmd_debug(raw_path)
        case [_, "debug", raw_path, name]:
            cmd_debug(raw_path, name)
        case [_, "debug", *args]:
            cmd_help("debug", *args)

        # qwe command
        case [_, raw_path, name, *args]:
            cmd_qwe(raw_path, name, *args)

        # bad arguments
        case [_]:
            console.error(
                f"Please provide a file and function to call. Use {s_qwe} {s_cmd('help')} for usage information."
            )
        case _:
            console.error(
                f"Invalid command. Use {s_qwe} {s_cmd('help')} for usage information."
            )


if __name__ == "__main__":
    main()
