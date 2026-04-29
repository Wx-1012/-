"""Python code analysis engine using AST."""

import ast
import os
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple


class CodeAnalyzer:
    """Analyze Python source code structure via AST."""

    def __init__(self, root_path: str, include_patterns: tuple = ("*.py",),
                 exclude_patterns: tuple = ("node_modules", ".git", "__pycache__", "venv", ".venv")):
        self.root_path = Path(root_path).resolve()
        self.include_patterns = include_patterns
        self.exclude_patterns = exclude_patterns

    def _should_skip(self, path: Path) -> bool:
        rel = str(path.relative_to(self.root_path))
        for pat in self.exclude_patterns:
            if pat in path.parts:
                return True
        return False

    def _py_files(self) -> List[Path]:
        """Discover all Python files in the project."""
        return [p for p in self.root_path.rglob("*.py")
                if p.is_file() and not self._should_skip(p)]

    def analyze_module(self, file_path: Path) -> Dict[str, Any]:
        """Analyze a single Python file and extract its structure."""
        try:
            source = file_path.read_text(encoding="utf-8", errors="replace")
        except Exception as e:
            return {"name": file_path.name, "file": str(file_path), "error": str(e)}

        try:
            tree = ast.parse(source)
        except SyntaxError as e:
            return {"name": file_path.name, "file": str(file_path), "error": f"SyntaxError: {e}"}

        lines = len(source.split("\n"))
        module_docstring = ast.get_docstring(tree)
        classes = []
        functions = []

        for node in ast.iter_child_nodes(tree):
            if isinstance(node, ast.ClassDef):
                cls_info = self._extract_class(node)
                classes.append(cls_info)
            elif isinstance(node, ast.FunctionDef):
                func_info = self._extract_function(node)
                functions.append(func_info)

        return {
            "name": file_path.stem,
            "file": str(file_path.relative_to(self.root_path)),
            "lines": lines,
            "docstring": module_docstring or "",
            "classes": classes,
            "functions": functions,
        }

    def _extract_class(self, node: ast.ClassDef) -> Dict[str, Any]:
        """Extract class information from an AST node."""
        methods = []
        bases = [self._node_name(b) for b in node.bases]
        for item in node.body:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                methods.append(self._extract_function(item))
        return {
            "name": node.name,
            "line": node.lineno,
            "docstring": ast.get_docstring(node) or "",
            "bases": bases,
            "methods": methods,
        }

    def _extract_function(self, node: ast.FunctionDef) -> Dict[str, Any]:
        """Extract function/method information from an AST node."""
        args = self._format_args(node.args)
        decorators = [self._node_name(d) for d in node.decorator_list]
        return {
            "name": node.name,
            "line": node.lineno,
            "docstring": ast.get_docstring(node) or "",
            "args": args,
            "decorators": decorators,
        }

    @staticmethod
    def _node_name(node: ast.AST) -> str:
        """Convert an AST node to its name representation."""
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            return f"{CodeAnalyzer._node_name(node.value)}.{node.attr}"
        elif isinstance(node, ast.Subscript):
            return f"{CodeAnalyzer._node_name(node.value)}[{CodeAnalyzer._node_name(node.slice)}]"
        elif isinstance(node, ast.Constant):
            return str(node.value)
        elif isinstance(node, ast.Call):
            return CodeAnalyzer._node_name(node.func)
        return "?"

    @staticmethod
    def _format_args(args: ast.arguments) -> str:
        """Format function arguments as a string."""
        parts = []
        # positional
        for arg in args.args:
            parts.append(arg.arg)
        # *args
        if args.vararg:
            parts.append(f"*{args.vararg.arg}")
        # keyword-only
        for arg in args.kwonlyargs:
            parts.append(f"{arg.arg}")
        # **kwargs
        if args.kwarg:
            parts.append(f"**{args.kwarg.arg}")
        return ", ".join(parts)

    def analyze_project(self) -> List[Dict[str, Any]]:
        """Analyze all Python modules in the project."""
        modules = []
        for py_file in self._py_files():
            module = self.analyze_module(py_file)
            if "error" not in module or not module.get("error"):
                modules.append(module)
        return modules

    def extract_api(self, modules: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extract public API (non-underscore-prefixed)."""
        api_modules = []
        for mod in modules:
            public_classes = [c for c in mod.get("classes", []) if not c["name"].startswith("_")]
            public_functions = [f for f in mod.get("functions", []) if not f["name"].startswith("_")]
            if public_classes or public_functions:
                api_modules.append({
                    **mod,
                    "classes": public_classes,
                    "functions": public_functions,
                })
        return api_modules

    def analyze_dependencies(self) -> Dict[str, List[str]]:
        """Extract import dependencies from the project."""
        stdlib_imports = set()
        third_party_imports = set()
        local_imports = set()

        stdlib_modules = {
            "os", "sys", "re", "json", "csv", "math", "datetime", "pathlib",
            "collections", "itertools", "functools", "typing", "abc", "ast",
            "hashlib", "base64", "uuid", "copy", "enum", "io", "textwrap",
            "string", "struct", "tempfile", "threading", "subprocess", "logging",
            "argparse", "configparser", "platform", "pprint", "traceback",
            "inspect", "pdb", "gc", "stat", "glob", "shutil", "zipfile",
            "tarfile", "gzip", "bz2", "lzma", "http", "urllib", "xml", "html",
            "socket", "ssl", "email", "json", "pickle", "shelve", "sqlite3",
            "zoneinfo", "importlib", "pkgutil", "dataclasses", "weakref",
            "types", "numbers", "decimal", "fractions", "random", "statistics",
            "bisect", "heapq", "array",
        }

        for py_file in self._py_files():
            try:
                source = py_file.read_text(encoding="utf-8", errors="replace")
                tree = ast.parse(source)
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            top = alias.name.split(".")[0]
                            if top in stdlib_modules:
                                stdlib_imports.add(alias.name)
                            elif (self.root_path / top).exists() or (self.root_path / f"{top}.py").exists():
                                local_imports.add(alias.name)
                            else:
                                third_party_imports.add(alias.name)
                    elif isinstance(node, ast.ImportFrom):
                        if node.module:
                            top = node.module.split(".")[0]
                            if top in stdlib_modules:
                                stdlib_imports.add(node.module)
                            elif node.level and node.level > 0:
                                local_imports.add(node.module)
                            elif (self.root_path / top).exists() or (self.root_path / f"{top}.py").exists():
                                local_imports.add(node.module)
                            else:
                                third_party_imports.add(node.module)
            except (SyntaxError, Exception):
                pass

        return {
            "stdlib": sorted(stdlib_imports),
            "third_party": sorted(third_party_imports),
            "local": sorted(local_imports),
        }

    def detect_dead_code(self, modules: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Detect potentially dead code (defined but never referenced within the project)."""
        all_names = set()
        referenced_names = set()

        # collect all defined top-level names
        top_level: Dict[str, Tuple[str, int, str]] = {}
        for mod in modules:
            for cls in mod.get("classes", []):
                all_names.add(cls["name"])
                top_level[cls["name"]] = (mod["file"], cls["line"], "class")
                for method in cls.get("methods", []):
                    all_names.add(method["name"])
            for func in mod.get("functions", []):
                all_names.add(func["name"])
                top_level[func["name"]] = (mod["file"], func["line"], "function")

        # scan files for references
        for py_file in self._py_files():
            try:
                source = py_file.read_text(encoding="utf-8", errors="replace")
                for name in all_names:
                    if name in source:
                        referenced_names.add(name)
            except Exception:
                pass

        dead = []
        for name, (file, line, kind) in top_level.items():
            if name not in referenced_names:
                dead.append({"name": name, "file": file, "line": line, "type": kind})
        return dead

    def module_summary(self, modules: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Summarize modules by directory."""
        dirs: Dict[str, Dict] = {}
        for mod in modules:
            parts = Path(mod["file"]).parts
            top = parts[0] if parts else "."
            if top not in dirs:
                dirs[top] = {"name": top, "files": 0, "loc": 0}
            dirs[top]["files"] += 1
            dirs[top]["loc"] += mod.get("lines", 0)
        return sorted(dirs.values(), key=lambda x: x["loc"], reverse=True)
