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


def name_storing_nodes(tree: ast.AST) -> OrderedDict[ast.AST, set[str]]:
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


def name_loading_nodes(tree: ast.AST) -> OrderedDict[ast.AST, set[str]]:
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


def extract_bare_nodes(name: str, tree: ast.AST) -> list[ast.AST]:
    stored_names = name_storing_nodes(tree)

    nodes = [node for node, names in stored_names.items() if name in names]
    if not nodes:
        raise RuntimeError(f"Name '{name}' not found.")

    loaded_names = name_loading_nodes(tree)
    names: list[str] = list(
        reduce(
            lambda a, b: b.union(a),
            (loaded_names[node] for node in nodes if node in loaded_names),
            set[str](),
        )
    )
    while names:
        name = names.pop()
        for node, node_names in stored_names.items():
            if name in node_names and node not in nodes:
                nodes.insert(0, node)
    return nodes
