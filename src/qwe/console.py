import sys

from rich import print


def log(label: str, message: str, color: str = "white") -> None:
    print(f"[bold {color}]{label}:[/bold {color}] {message}")


def error(message: str) -> None:
    log("Error", message, "red")
    sys.exit(1)
