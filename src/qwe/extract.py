import ast
import importlib
import inspect
import logging
import sys
from collections import OrderedDict, defaultdict
from collections.abc import Collection, Generator
from functools import reduce
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


def _ast_stored_names(tree: ast.AST) -> OrderedDict[ast.AST, set[str]]:
    node_names = OrderedDict[ast.AST, set[str]]()
    for node in ast.iter_child_nodes(tree):
        match node:
            case (
                ast.FunctionDef(name=name)
                | ast.AsyncFunctionDef(name=name)
                | ast.ClassDef(name=name)
            ):
                node_names.setdefault(node, set()).add(name)
                continue
            case ast.TypeAlias(name=name):
                node_names.setdefault(node, set()).add(name.id)
            case ast.Match(cases=cases):
                for case in cases:
                    for subnode in ast.walk(case.pattern):
                        match subnode:
                            case ast.MatchAs(name=id) if id is not None:
                                node_names.setdefault(node, set()).add(id)
                            case ast.MatchStar(name=id) if id is not None:
                                node_names.setdefault(node, set()).add(id)
            case ast.Import(names=aliases) | ast.ImportFrom(names=aliases):
                for alias in aliases:
                    node_names.setdefault(node, set()).add(
                        alias.asname or alias.name.split(".")[0]
                    )
        for subnode in ast.walk(node):
            match subnode:
                case ast.Name(id=id, ctx=ast.Store()):
                    node_names.setdefault(node, set()).add(id)
    return node_names


def _ast_loaded_names(tree: ast.AST) -> OrderedDict[ast.AST, set[str]]:
    loaded_node_names = OrderedDict[ast.AST, set[str]]()
    stored_node_names = OrderedDict[ast.AST, set[str]]()
    for node in ast.iter_child_nodes(tree):
        for subnode in ast.walk(node):
            match subnode:
                case ast.Name(id=id, ctx=ast.Load()):
                    loaded_node_names.setdefault(node, set()).add(id)
                case ast.Name(id=id, ctx=ast.Store()):
                    stored_node_names.setdefault(node, set()).add(id)
                case ast.arg(arg=id):
                    stored_node_names.setdefault(node, set()).add(id)
                case ast.Global(names=names):
                    for name in names:
                        loaded_node_names.setdefault(node, set()).add(name)
    node_names = OrderedDict[ast.AST, set[str]]()
    for node in loaded_node_names:
        loaded_names = loaded_node_names.get(node, set())
        stored_names = stored_node_names.get(node, set())
        relevant_loaded_names = loaded_names - stored_names
        if relevant_loaded_names:
            node_names[node] = relevant_loaded_names
    return node_names


def filter_nodes(tree: ast.AST, name: str) -> list[ast.AST]:
    stored_names = _ast_stored_names(tree)
    storing_nodes = [
        node for node, names in stored_names.items() if name in names or "*" in names
    ]
    if not storing_nodes:
        raise RuntimeError(f"Name '{name}' not found.")

    loaded_names = _ast_loaded_names(tree)
    all_names: list[str] = list(
        reduce(
            lambda a, b: b.union(a),
            (loaded_names[node] for node in storing_nodes if node in loaded_names),
            set[str](),
        )
    )
    loading_nodes = [
        node
        for node, names in loaded_names.items()
        if any(n in all_names for n in names)
    ]

    bare_nodes = [
        node
        for node in ast.iter_child_nodes(tree)
        if node in storing_nodes or node in loading_nodes
    ]
    return bare_nodes
