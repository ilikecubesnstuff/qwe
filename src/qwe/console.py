import sys

from rich import print


def error(message: str) -> None:
    print(f"[bold red]Error:[/bold red] {message}")
    sys.exit(1)


def info(message: str) -> None:
    print(f"[bold blue]Info:[/bold blue] {message}")


def debug(message: str) -> None:
    print(f"[bold green]Debug:[/bold green] {message}")


def send_help() -> None:
    s_qwe = "[medium_purple1]qwe[/medium_purple1]"
    s_qwe_title = "The [bold medium_purple1]Q[/bold medium_purple1]uick [bold medium_purple1]W[/bold medium_purple1]hatever [bold medium_purple1]E[/bold medium_purple1]xecutor"
    s_cmd = lambda x: f"[bold chartreuse3]{x}[/bold chartreuse3]"
    s_file = lambda x: f"[not bold dark_orange]{x}[/not bold dark_orange]"
    s_name = lambda x: f"[not bold indian_red1]{x}[/not bold indian_red1]"
    s_args = lambda x: f"[not bold dark_cyan]{x}[/not bold dark_cyan]"
    help_text = f"""
{s_qwe} - {s_qwe_title}
[i]{s_qwe} is a command-line tool to quickly execute Python {s_name('functions')} from {s_file('files')}, as
though they were exposed in a command-line interface. It extracts the necessary
code for the specified function and runs it with provided {s_args('arguments')}.

{s_args('Arguments')} can be positional or keyword-based. Keyword {s_args('arguments')} should be
provided in the {s_args('key=value')} format. All {s_args('arguments')} are evaluated as Python
expressions, meaning standard data types and structures can be used.[/i]

Example usage:
  {s_qwe} {s_file('script.py')} {s_name('my_function')} {s_args('42 "hello" key="value"')}

All commands:
  {s_qwe} {s_file('<file>')} {s_name('<name>')} {s_args(r'\[args...]')}  Execute the specified function with the provided arguments
  {s_qwe} {s_cmd('ast')} {s_file('<file>')} {s_name(r'\[name]')}        Show AST of the file or specific name, optionally filtering for the name provided
  {s_qwe} {s_cmd('debug')} {s_file('<file>')} {s_name(r'\[name]')}      Show python code blocks alongside loaded/stored variables, optionally filtering for the name provided
  {s_qwe} {s_cmd('help')}                     Show this help message
"""
    print(help_text.strip())
