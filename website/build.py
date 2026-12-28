import argparse
import ast
import importlib
import importlib.machinery
import importlib.util
import inspect
import io
import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
import urllib.request
import zipfile
from contextlib import suppress
from pathlib import Path
from typing import Any, TypedDict, cast

DIR_ROOT = Path(__file__).parent.parent.resolve()  # Ensure we can import xulbux.

DIR_SRC = DIR_ROOT / "src"
DIR_SRC_XULBUX = DIR_SRC / "xulbux"

DIR_WEBSITE = DIR_ROOT / "website"
DIR_WEBSITE_SRC = DIR_WEBSITE / "src"
DIR_WEBSITE_BUILD = DIR_WEBSITE / ".build"

DIR_API_OUT = DIR_WEBSITE_BUILD / "docs" / "api"
DIR_THEMES_BUILD = DIR_WEBSITE_BUILD / ".vitepress" / "themes"
DIR_LOCAL_ISOLUX_DIST = DIR_ROOT.parent / "vscode-theme-isolux" / "dist"
ISOLUX_THEME_FILES = ("isolux-pro-dark.json", "isolux-pro-light.json")
URL_ISOLUX_OPENVSX = "https://open-vsx.org/api/xulbux/theme-isolux/latest"
URL_ISOLUX_GITHUB = "https://api.github.com/repos/xulbux/vscode-theme-isolux/releases/latest"
PATH_STYLE_CSS_BUILD = DIR_WEBSITE_BUILD / ".vitepress" / "theme" / "style.css"
ISOLUX_ROOT_VARS: tuple[tuple[str, str, str], ...] = (
    # Terminal ANSI Colors (always Isolux Pro Dark):
    ("--term-black", "dark", "terminal.ansiBlack"),
    ("--term-br-black", "dark", "terminal.ansiBrightBlack"),
    ("--term-red", "dark", "terminal.ansiRed"),
    ("--term-br-red", "dark", "terminal.ansiBrightRed"),
    ("--term-green", "dark", "terminal.ansiGreen"),
    ("--term-br-green", "dark", "terminal.ansiBrightGreen"),
    ("--term-yellow", "dark", "terminal.ansiYellow"),
    ("--term-br-yellow", "dark", "terminal.ansiBrightYellow"),
    ("--term-blue", "dark", "terminal.ansiBlue"),
    ("--term-br-blue", "dark", "terminal.ansiBrightBlue"),
    ("--term-magenta", "dark", "terminal.ansiMagenta"),
    ("--term-br-magenta", "dark", "terminal.ansiBrightMagenta"),
    ("--term-cyan", "dark", "terminal.ansiCyan"),
    ("--term-br-cyan", "dark", "terminal.ansiBrightCyan"),
    ("--term-white", "dark", "terminal.ansiWhite"),
    ("--term-br-white", "dark", "terminal.ansiBrightWhite"),
    # Isolux Pro Light Surfaces, Borders & Text:
    ("--vp-c-white", "light", "editor.background"),
    ("--vp-c-black", "light", "badge.foreground"),
    ("--vp-c-bg", "light", "editor.background"),
    ("--vp-c-bg-soft", "light", "sideBar.background"),
    ("--vp-c-bg-alt", "light", "sideBar.background"),
    ("--vp-c-bg-elv", "light", "chat.requestBackground"),
    ("--vp-c-divider", "light", "panel.border"),
    ("--vp-c-gutter", "light", "panel.border"),
    ("--c-border-strong", "light", "checkbox.border"),
    ("--c-focus", "light", "focusBorder"),
    ("--vp-code-block-selection", "light", "editor.selectionBackground"),
    ("--vp-c-text-1", "light", "editor.foreground"),
    ("--vp-c-text-2", "light", "sideBar.foreground"),
    ("--vp-c-text-3", "light", "breadcrumb.foreground"),
    # Isolux Pro Light Scales & Roles:
    ("--vp-c-gray-1", "light", "checkbox.border"),
    ("--vp-c-gray-2", "light", "terminal.ansiBrightWhite"),
    ("--vp-c-gray-3", "light", "chat.requestBubbleBackground"),
    ("--vp-c-gray-soft", "light", "editor.lineHighlightBackground"),
    ("--vp-c-indigo-1", "light", "textLink.foreground"),
    ("--vp-c-indigo-2", "light", "textLink.activeForeground"),
    ("--vp-c-indigo-3", "light", "textLink.foreground"),
    ("--vp-c-indigo-soft", "raw", "color-mix(in srgb, var(--vp-c-indigo-1) 12%, transparent)"),
    ("--vp-c-purple-1", "light", "symbolIcon.booleanForeground"),
    ("--vp-c-purple-2", "light", "markdownAlert.important.foreground"),
    ("--vp-c-purple-3", "light", "charts.purple"),
    ("--vp-c-purple-soft", "raw", "color-mix(in srgb, var(--vp-c-purple-3) 12%, transparent)"),
    ("--vp-c-green-1", "light", "terminal.ansiGreen"),
    ("--vp-c-green-2", "light", "terminal.ansiBrightGreen"),
    ("--vp-c-green-3", "light", "markdownAlert.tip.foreground"),
    ("--vp-c-green-soft", "raw", "color-mix(in srgb, var(--vp-c-green-3) 12%, transparent)"),
    ("--vp-c-yellow-1", "light", "scope:log.warning"),
    ("--vp-c-yellow-2", "light", "charts.yellow"),
    ("--vp-c-yellow-3", "light", "terminal.ansiYellow"),
    ("--vp-c-yellow-soft", "raw", "color-mix(in srgb, var(--vp-c-yellow-1) 12%, transparent)"),
    ("--vp-c-red-1", "light", "markdownAlert.caution.foreground"),
    ("--vp-c-red-2", "light", "charts.red"),
    ("--vp-c-red-3", "light", "terminal.ansiRed"),
    ("--vp-c-red-soft", "raw", "color-mix(in srgb, var(--vp-c-red-1) 12%, transparent)"),
    ("--vp-c-sponsor", "light", "gitDecoration.modifiedResourceForeground"),
    # Isolux Pro Light Controls & Primary Buttons:
    ("--vp-input-switch-bg-color", "light", "chat.requestBubbleBackground"),
    ("--vp-button-brand-border", "light", "button.border"),
    ("--vp-button-brand-text", "light", "button.foreground"),
    ("--vp-button-brand-bg", "light", "button.background"),
    ("--vp-button-brand-hover-border", "light", "button.border"),
    ("--vp-button-brand-hover-text", "light", "button.foreground"),
    ("--vp-button-brand-hover-bg", "light", "button.hoverBackground"),
    ("--vp-button-brand-active-border", "light", "button.border"),
    ("--vp-button-brand-active-text", "light", "button.foreground"),
    ("--vp-button-brand-active-bg", "light", "button.background"),
    # Always-Dark Terminal Surface Tokens on :root:
    ("--dvp-c-bg", "dark", "sideBar.background"),
    ("--dvp-c-bg-elv", "dark", "chat.requestBackground"),
    ("--dvp-c-divider", "dark", "panel.border"),
    ("--dvp-c-border-strong", "dark", "checkbox.border"),
    ("--dvp-c-text-2", "dark", "sideBar.foreground"),
    ("--dvp-c-text-3", "dark", "breadcrumb.foreground"),
)
ISOLUX_DARK_VARS: tuple[tuple[str, str, str], ...] = (
    # Isolux Pro Dark Surfaces, Borders & Text:
    ("--vp-c-bg", "dark", "sideBar.background"),
    ("--vp-c-bg-soft", "dark", "editor.background"),
    ("--vp-c-bg-alt", "dark", "editor.background"),
    ("--vp-c-bg-elv", "dark", "chat.requestBackground"),
    ("--vp-c-divider", "dark", "panel.border"),
    ("--vp-c-gutter", "dark", "panel.border"),
    ("--c-border-strong", "dark", "checkbox.border"),
    ("--c-focus", "dark", "focusBorder"),
    ("--vp-code-block-selection", "dark", "editor.selectionHighlightBackground"),
    ("--vp-c-text-1", "dark", "editor.foreground"),
    ("--vp-c-text-2", "dark", "sideBar.foreground"),
    ("--vp-c-text-3", "dark", "breadcrumb.foreground"),
    # Isolux Pro Dark Scales & Roles:
    ("--vp-c-gray-1", "dark", "checkbox.border"),
    ("--vp-c-gray-2", "dark", "panel.border"),
    ("--vp-c-gray-3", "dark", "chat.requestBubbleBackground"),
    ("--vp-c-gray-soft", "dark", "editor.lineHighlightBackground"),
    ("--vp-c-indigo-1", "dark", "textLink.foreground"),
    ("--vp-c-indigo-2", "dark", "textLink.activeForeground"),
    ("--vp-c-indigo-3", "dark", "badge.background"),
    ("--vp-c-indigo-soft", "raw", "color-mix(in srgb, var(--vp-c-indigo-1) 14%, transparent)"),
    ("--vp-c-purple-1", "dark", "charts.purple"),
    ("--vp-c-purple-2", "dark", "markdownAlert.important.foreground"),
    ("--vp-c-purple-3", "light", "charts.purple"),
    ("--vp-c-purple-soft", "raw", "color-mix(in srgb, var(--vp-c-purple-1) 14%, transparent)"),
    ("--vp-c-green-1", "dark", "terminal.ansiGreen"),
    ("--vp-c-green-2", "dark", "editorBracketHighlight.foreground5"),
    ("--vp-c-green-3", "light", "markdownAlert.tip.foreground"),
    ("--vp-c-green-soft", "raw", "color-mix(in srgb, var(--vp-c-green-1) 14%, transparent)"),
    ("--vp-c-yellow-1", "dark", "scope:log.warning"),
    ("--vp-c-yellow-2", "dark", "statusBarItem.warningHoverForeground"),
    ("--vp-c-yellow-3", "light", "scope:log.warning"),
    ("--vp-c-yellow-soft", "raw", "color-mix(in srgb, var(--vp-c-yellow-1) 14%, transparent)"),
    ("--vp-c-red-1", "dark", "markdownAlert.caution.foreground"),
    ("--vp-c-red-2", "dark", "terminal.ansiBrightRed"),
    ("--vp-c-red-3", "light", "markdownAlert.caution.foreground"),
    ("--vp-c-red-soft", "raw", "color-mix(in srgb, var(--vp-c-red-1) 14%, transparent)"),
    ("--vp-c-sponsor", "dark", "gitDecoration.modifiedResourceForeground"),
    # Isolux Pro Dark Controls & Primary Buttons:
    ("--vp-input-switch-bg-color", "dark", "chat.requestBubbleBackground"),
    ("--vp-button-brand-border", "dark", "button.border"),
    ("--vp-button-brand-text", "dark", "button.foreground"),
    ("--vp-button-brand-bg", "dark", "button.background"),
    ("--vp-button-brand-hover-border", "dark", "button.border"),
    ("--vp-button-brand-hover-text", "dark", "button.foreground"),
    ("--vp-button-brand-hover-bg", "dark", "button.hoverBackground"),
    ("--vp-button-brand-active-border", "dark", "button.border"),
    ("--vp-button-brand-active-text", "dark", "button.foreground"),
    ("--vp-button-brand-active-bg", "dark", "button.background"),
)
PATH_CHANGELOG = DIR_ROOT / "CHANGELOG.md"
PATH_WEBSITE_CHANGELOG = DIR_WEBSITE_BUILD / "changelog.md"
DIR_BRAND_ASSETS = DIR_ROOT / "assets"
DIR_WEBSITE_PUBLIC = DIR_WEBSITE_BUILD / "public"
WEBSITE_BRAND_ASSET_NAMES: tuple[str, ...] = ("icon.png", "logo-dark.png", "logo-light.png")
WEBSITE_BRAND_ASSET_SET: set[str] = {"icon.png", "logo-dark.png", "logo-light.png"}
PATH_SIDEBAR_REL = Path(".vitepress") / "sidebar.json"
PATH_SIDEBAR = DIR_WEBSITE_BUILD / PATH_SIDEBAR_REL
PATH_API_LINKS = DIR_WEBSITE_BUILD / ".vitepress" / "api-links.json"
PATH_MODULES_BUILD = DIR_WEBSITE_BUILD / "docs" / "guide" / "modules.md"
PATH_LLMS_TXT_BUILD = DIR_WEBSITE_BUILD / "public" / "llms.txt"
SITE_URL = "https://xulbux.github.io/python-lib-xulbux"
API_LINKS: dict[str, str] = {}

RE_DEPRECATED_ANNOTATED = re.compile(
    r"(\[?)\s*Annotated\[\s*([\s\S]*?)\s*,\s*deprecated\([\s\S]*?\)\s*,?\s*\]\s*(\]?)",
)
"""Pattern to strip `Annotated[…, deprecated(…)]` wrappers if they exist."""
RE_ATTACHED_CODE = re.compile(
    r"<!--\s*DOCS:\s*<AttachedCode>(?:\s*-->)?(.*?)(?:<!--\s*DOCS:\s*)?</AttachedCode>\s*-->|"
    r"<AttachedCode>(.*?)</AttachedCode>",
    re.DOTALL,
)
"""Pattern to match both commented and uncommented `<AttachedCode>` blocks."""
RE_TERMINAL_OUTPUT = re.compile(
    r"<!--\s*DOCS:\s*<TerminalOutput>(?:\s*-->)?(.*?)(?:<!--\s*DOCS:\s*)?</TerminalOutput>\s*-->|"
    r"<TerminalOutput>(.*?)</TerminalOutput>",
    re.DOTALL,
)
"""Pattern to match both commented and uncommented `<TerminalOutput>` blocks."""

sys.path.insert(0, str(DIR_SRC))


class PyOnlyFinder:
    """A custom module finder that only allows importing Python files from the `src` directory."""

    @classmethod
    def find_spec(cls, fullname: str, path: Any, target: Any = None) -> Any:
        """Finds the module spec for a given module name, but only if it starts with `xulbux`."""

        if not fullname.startswith("xulbux"):
            return None

        parts = fullname.split(".")

        if (
            not (py_path := DIR_SRC.joinpath(*parts).with_suffix(".py")).exists()
            and not (py_path := DIR_SRC.joinpath(*parts, "__init__.py")).exists()
        ):
            return None

        return importlib.util.spec_from_file_location(
            fullname, str(py_path), loader=importlib.machinery.SourceFileLoader(fullname, str(py_path))
        )


sys.meta_path.insert(0, PyOnlyFinder)


def _get_line_number(obj: Any) -> int:
    """Safely extracts the source-code line number of a given object."""

    try:
        return inspect.getsourcelines(obj)[1]
    except Exception:
        return getattr(getattr(obj, "__code__", None), "co_firstlineno", 0)


def _build_api_markdown_block(title: str, badge: str, signature: str, doc_parts: list[str], def_name: str = "") -> str:
    """Builds a consistent HTML/Markdown block for an API item."""

    info_str = f' def="{def_name}"' if def_name else ""
    lines = [
        '<div class="api-item">\n\n',
        f"{title}{badge}\n\n",
        '<div class="api-signature-col">\n\n',
        f"```python{info_str}\n{signature}\n```\n\n",
        '</div>\n\n<div class="api-docs-col">\n\n',
    ]

    if doc_parts:
        docs_text = "\n\n".join(doc_parts)
        if def_name:
            docs_text = re.sub(r"```python(?!\s+def=)[ \t]*\n", f'```python def="{def_name}"\n', docs_text)
        lines.append(docs_text + "\n\n")
    lines.append("</div>\n\n</div>\n\n")

    return "".join(lines)


def _dedent_source_segment(segment: str, stmt: ast.stmt) -> str:
    """Restores the first line's indentation and de-dents the entire block."""

    if not segment:
        return segment

    return textwrap.dedent((" " * getattr(stmt, "col_offset", 0)) + segment).strip()


def _extract_ast_vars(body: list[ast.stmt], source_code: str) -> dict[str, dict[str, Any]]:
    """Extracts variables, type aliases, and their docstrings from an AST body."""

    last_target: str | None = None
    vars_info: dict[str, dict[str, Any]] = {}

    for stmt in body:
        if isinstance(stmt, (ast.Assign, ast.AnnAssign)):
            for target in stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target]:
                if isinstance(target, ast.Name):
                    last_target = (var_name := target.id)
                    seg = ast.get_source_segment(source_code, stmt)
                    # Use original formatting via `seg` if available, otherwise fallback to `ast.unparse()`:
                    rep = _dedent_source_segment(seg, stmt) if seg else ast.unparse(stmt)

                    # Truncate large multiline calls (e.g., `S(…)`) by replacing arguments with `...`:
                    if rep.count("\n") > 3 and isinstance(stmt.value, ast.Call):
                        stmt.value.args = [ast.Constant(value=Ellipsis)]
                        stmt.value.keywords = []
                        rep = ast.unparse(stmt)

                    vars_info[var_name] = {
                        "sig": RE_DEPRECATED_ANNOTATED.sub(r"\1\2\3", rep),
                        "doc": "",
                        "dep": "deprecated" in ast.unparse(stmt),
                        "line": getattr(stmt, "lineno", 0),
                    }

        elif type(stmt).__name__ == "TypeAlias":
            # Handle PEP 695 `type Name = ...` aliases:
            if not (var_name := str(getattr(name_node, "id", "")) if (name_node := getattr(stmt, "name", None)) else ""):
                continue
            last_target = var_name
            seg = ast.get_source_segment(source_code, stmt)
            rep = _dedent_source_segment(seg, stmt) if seg else ast.unparse(stmt)
            vars_info[var_name] = {
                "sig": RE_DEPRECATED_ANNOTATED.sub(r"\1\2\3", rep),
                "doc": "",
                "dep": False,
                "line": getattr(stmt, "lineno", 0),
            }

        elif isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant) and isinstance(stmt.value.value, str):
            # Treat string literals immediately following a variable assignment as its docstring:
            if last_target and last_target in vars_info:
                vars_info[last_target]["doc"] = stmt.value.value
                last_target = None
        else:
            last_target = None

    return vars_info


def _generate_markdown_for_var(
    name: str,
    var_info: dict[str, Any],
    is_class_attr: bool = False,
    class_name: str = "",
) -> str:
    """Generates Markdown documentation for a given variable or class attribute."""

    badge = ' <Badge type="danger" text="deprecated" />' if var_info["dep"] else ""
    if is_class_attr and class_name:
        title = (
            f'#### <code><a class="class-prefix" href="#{class_name.lower().replace("_", "-")}"'
            f' data-class-prefix="{class_name}"></a>.{name}</code>'
        )
    elif is_class_attr:
        title = f"#### `.{name}`"
    else:
        title = f"### `{name}`"

    doc_parts = [process_docstring(var_info["doc"])] if var_info["doc"] else []

    return _build_api_markdown_block(title, badge, var_info["sig"], doc_parts, def_name=name)


def transform_special_docs_components(text: str) -> str:
    """Transforms special docs components (`<AttachedCode>` and `<TerminalOutput>`) into HTML."""

    def attached_code_replacer(match: re.Match[str]) -> str:
        # Wrap code block in a custom `<AttachedCode>` component for proper rendering in the docs:
        content_str = (match.group(1) if match.group(1) is not None else match.group(2) or "").strip()
        if len(parts := content_str.split("```", 1)) == 2:
            return f'<AttachedCode title="{parts[0].strip().strip(":")}">\n\n{"```" + parts[1].rstrip()}\n\n</AttachedCode>'
        return match.group(0)

    text = RE_ATTACHED_CODE.sub(attached_code_replacer, text)

    def terminal_output_replacer(match: re.Match[str]) -> str:
        # Wrap each line in a `<span class="line">` and replace newlines with `<br>` for proper formatting in the docs:
        content_str = (match.group(1) if match.group(1) is not None else match.group(2) or "").strip("\r\n")
        if content_str.lstrip().startswith("<pre") and "</pre>" in content_str:
            return match.group(0)

        wrapped_lines = [f'<span class="line">{line.rstrip()}</span>' for line in content_str.split("\n")]
        content = f'<pre class="shiki vp-code" tabindex="0"><code class="term">{"<br>".join(wrapped_lines)}</code></pre>'
        return f"<TerminalOutput>{content}</TerminalOutput>"

    return RE_TERMINAL_OUTPUT.sub(terminal_output_replacer, text)


def process_docstring(doc: str | None) -> str:
    """Cleans up docstring indentation and converts `>>> ` doc-tests into Python code blocks."""

    if not doc:
        return ""

    lines = (doc := inspect.cleandoc(doc)).split("\n")
    out: list[str] = []
    in_code = False

    for line in lines:
        if (stripped := line.lstrip()).startswith(">>> ") or stripped.startswith("... "):
            if not in_code:
                out.append("```python")
                in_code = True
            out.append(stripped)
        else:
            if in_code:
                out.append("```")
                in_code = False
            out.append(line)

    if in_code:
        out.append("```")

    return transform_special_docs_components("\n".join(out))


def insert_minor_version_headers(content: str) -> str:
    """Inserts `## vX.Y` headers before the first release of a minor series."""

    seen_minors: set[str] = set()
    out: list[str] = []

    for line in content.split("\n"):
        if match := re.match(r'^<Release\s+version="([^"]+)"', line):
            first_ver_parts = match.group(1).split("-")[0].strip().lstrip("v").split(".")
            if len(first_ver_parts) >= 2 and (minor_ver := f"v{first_ver_parts[0]}.{first_ver_parts[1]}") not in seen_minors:
                seen_minors.add(minor_ver)
                out.append(f"\n## {minor_ver}\n")

        out.append(line)

    return "\n".join(out)


def generate_md_for_api(api_path: str) -> str:  # ruff:ignore[complex-structure]
    """Generates Markdown documentation for a given API path (e.g., `xulbux.console`)."""

    try:
        # Attempt to import the API path as a full module:
        module = importlib.import_module(api_path)
        is_module = True

    except ModuleNotFoundError:
        # Fallback: check if the path points to a specific class or function inside a module:
        if len(parts := api_path.rsplit(".", 1)) == 2:
            try:
                module = importlib.import_module(parts[0])
                is_module = False
                return _generate_markdown_for_obj(parts[1], getattr(module, parts[1]))

            except (ModuleNotFoundError, AttributeError):
                return f"> **Error**: Could not find API reference for `{api_path}`"

        return f"> **Error**: Could not find module `{api_path}`"

    if is_module:
        lines: list[str] = []
        lines.append(f"# {api_path.split('.')[-1].replace('_', ' ').title()} Module\n")

        if module.__doc__:
            lines.append(process_docstring(module.__doc__) + "\n")

        tree = None
        source_code = ""
        # Parse the AST to extract exact variable definitions and docstrings (which `inspect` cannot see):
        with suppress(Exception):
            if source_file := inspect.getsourcefile(module):
                source_code = Path(source_file).read_text("utf-8")
                tree = ast.parse(source_code)

        # Extract module-level variables:
        module_vars = _extract_ast_vars(tree.body, source_code) if tree else {}
        classes_ast: dict[str, dict[str, dict[str, Any]]] = {}

        # Extract class-level variables (attributes):
        if tree:
            for stmt in tree.body:
                if isinstance(stmt, ast.ClassDef):
                    classes_ast[stmt.name] = _extract_ast_vars(stmt.body, source_code)

        items_to_document: list[tuple[int, str, Any, Any]] = []

        for name, var_info in module_vars.items():
            if not name.startswith("_"):
                # Skip variable aliases for module-defined classes/functions, as they get fully documented below:
                if (
                    (obj := getattr(module, name, None))
                    and (inspect.isfunction(obj) or inspect.isclass(obj))
                    and getattr(obj, "__module__", "") == api_path
                ):
                    continue
                items_to_document.append((var_info.get("line", 0), "var", name, var_info))

        # List functions and classes:
        for name, obj in inspect.getmembers(module):
            if name.startswith("_"):
                continue
            elif (inspect.isfunction(obj) or inspect.isclass(obj)) and getattr(obj, "__module__", "") == api_path:
                items_to_document.append((_get_line_number(obj), "obj", name, obj))

        # Sort items by their source-code line number to ensure a logical reading flow:
        items_to_document.sort(key=lambda x: x[0])

        url_path = f"/docs/api/{api_path.split('.', 1)[-1]}"

        for item in items_to_document:
            API_LINKS[item[2]] = f"{url_path}#{item[2].lower().replace('_', '-')}"
            if item[1] == "var":
                lines.append(_generate_markdown_for_var(item[2], item[3]))
            else:
                lines.append(_generate_markdown_for_obj(item[2], item[3], classes_ast.get(item[2], {})))

        return "\n".join(lines)

    else:
        return f"> **Error**: Could not find API reference for `{api_path}`"


def format_signature_multiline(sig_text: str) -> str:
    """Forces the signature to span multiple lines with one argument per line."""

    # Add a trailing comma if missing to force Ruff to format the signature across multiple lines:
    sig = re.sub(r",?\s*\)\s*(->\s*[^:]+)?\s*:?$", r",) \1:", sig_text)
    # Append a dummy body so the code is syntactically valid for Ruff:
    sig += "\n    pass\n"

    try:
        res = subprocess.run(
            [sys.executable, "-m", "ruff", "format", "-", "--config", "format.skip-magic-trailing-comma=false"],
            input=sig,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )

        if (formatted := res.stdout.strip()).endswith("\n    pass"):
            formatted = formatted[:-9]
        if formatted.endswith(":"):
            formatted = formatted[:-1]

        # Put consecutive `/` and `*` (positional/keyword-only markers) onto the same line:
        formatted = re.sub(r"\n\s*/,\n\s*\*,\n", "\n    /, *,\n", formatted)
        # Strip `self` and `cls` parameters since they don't need to be in the public docs:
        formatted = re.sub(r"\(\n    (?:self|cls)(?:\s*:[^,]*)?,\n\s*", "(\n    ", formatted)
        # If this leaves a stray `/` as the first argument, remove it:
        formatted = re.sub(r"\(\n    /,\n\s*", "(\n    ", formatted)

        # Remove internal private arguments (starting with `_`).
        formatted = re.sub(r"\n\s+_[a-zA-Z0-9_]*[^\n]*", "", formatted)
        # Clean up stray markers if they are left dangling at the end of the arguments list:
        formatted = re.sub(r"\n(\s*)/,\s*\*,\n\)", r"\n\1/,\n)", formatted)
        formatted = re.sub(r"\n\s*\*,\n\)", "\n)", formatted)

        # Clean up any empty parentheses caused by stripping arguments:
        formatted = formatted.replace("(\n    )", "()")

        return formatted

    except Exception:
        if sig_text.endswith(":"):
            return sig_text[:-1]

        return sig_text


def get_source_signature(obj: Any) -> str:
    """Returns the source signature of a function or class, including decorators and docstring if available."""

    try:
        lines, _ = inspect.getsourcelines(obj)
    except Exception:
        try:
            return str(inspect.signature(obj))
        except Exception:
            return "(...)"

    sig_lines: list[str] = []
    in_sig: bool = False

    for line in lines:
        if not in_sig:
            if (stripped := line.strip()).startswith("def ") or stripped.startswith("class "):
                sig_lines.append(line)
                in_sig = True
        else:
            sig_lines.append(line)

        if (
            in_sig
            and (combined := "".join(sig_lines)).count("(") == combined.count(")")
            and ":" in combined[combined.rfind(")") + 1 :]
        ):
            break

    if (sig_text := "".join(sig_lines).strip()).endswith(":"):
        sig_text = sig_text[:-1].strip()

    return format_signature_multiline(sig_text)


def get_class_signature(cls_obj: Any, cls_name: str) -> str:
    """Returns the class signature by parsing its __init__ method, matching VS Code's style."""
    try:
        if (
            (init_obj := cls_obj.__dict__.get("__init__")) is None
            or getattr(init_obj, "__name__", "") != "__init__"
            or init_obj is object.__init__
        ):
            return f"class {cls_name}"

        init_sig = get_source_signature(init_obj)

        sig = re.sub(r"^def\s+__init__", f"class {cls_name}", init_sig)
        sig = re.sub(r"\(\s*\n\s*\n", "(\n", sig)
        sig = re.sub(r"\)\s*(?:->\s*.*)?$", ")", sig)

        return sig.replace("()", "")

    except Exception:
        return f"class {cls_name}"


def _generate_markdown_for_obj(  # ruff:ignore[complex-structure]
    name: str,
    obj: Any,
    class_vars: dict[str, dict[str, Any]] | None = None,
    class_name: str = "",
) -> str:
    """Generates Markdown documentation for a given function, class, or method object."""

    if class_vars is None:
        class_vars = {}

    badge: str = ' <Badge type="danger" text="deprecated" />' if hasattr(obj, "__deprecated__") else ""
    doc_parts: list[str] = []
    lines: list[str] = []

    if inspect.isfunction(obj) or inspect.ismethod(obj):
        if class_name:
            title = (
                f'#### <code><a class="class-prefix" href="#{class_name.lower().replace("_", "-")}"'
                f' data-class-prefix="{class_name}"></a>.{name}()</code>'
            )
        else:
            title = f"### `{name}()`"

        if obj.__doc__:
            doc_parts.append(process_docstring(obj.__doc__))

        lines.append(_build_api_markdown_block(title, badge, get_source_signature(obj), doc_parts, def_name=name))

    elif inspect.isclass(obj):
        title = f"### `{name}`"

        if obj.__doc__:
            doc_parts.append(process_docstring(obj.__doc__))
        if (
            "__init__" in obj.__dict__
            and (init_obj := getattr(obj, "__init__", None))
            and init_obj is not object.__init__
            and init_obj.__doc__
            and process_docstring(init_obj.__doc__) not in process_docstring(obj.__doc__)
        ):
            doc_parts.append(process_docstring(init_obj.__doc__))

        lines.append(_build_api_markdown_block(title, badge, get_class_signature(obj, name), doc_parts, def_name=name))

        items_to_doc: list[tuple[int, str, Any, Any]] = []

        # Class variables:
        for v_name, v_info in class_vars.items():
            if not v_name.startswith("_"):
                items_to_doc.append((v_info.get("line", 0), "var", v_name, v_info))

        # Methods:
        for m_name, m_obj in inspect.getmembers(obj):
            if m_name.startswith("_"):
                continue

            if inspect.isfunction(m_obj) or inspect.ismethod(m_obj):
                items_to_doc.append((_get_line_number(m_obj), "meth", m_name, m_obj))

        # Sort items by their source-code line number to ensure a logical reading flow:
        items_to_doc.sort(key=lambda x: x[0])

        for item in items_to_doc:
            if item[1] == "var":
                lines.append(_generate_markdown_for_var(item[2], item[3], is_class_attr=True, class_name=name))
            else:
                lines.append(_generate_markdown_for_obj(item[2], item[3], class_name=name))

    return "\n".join(lines)


def _extract_module_summary(file_path: Path) -> str:
    """Extracts the introductory summary from a module's docstring."""

    try:
        tree = ast.parse(file_path.read_text(encoding="utf-8"))
        doc = ast.get_docstring(tree) or ""
    except Exception:
        return ""

    if not doc:
        return ""

    lines: list[str] = []
    for line in doc.strip().splitlines():
        stripped = line.strip()
        if stripped.startswith("---") or stripped.startswith("###") or stripped.startswith("```"):
            break
        lines.append(line)

    summary_text = "\n".join(lines).strip()
    paragraphs = [re.sub(r"\s+", " ", part.strip()) for part in summary_text.split("\n\n") if part.strip()]

    return " ".join(paragraphs)


class _SubpackageInfo(TypedDict):
    title: str
    description: str
    modules: list[tuple[str, str, str]]


def _extract_subpackage_info(init_path: Path) -> tuple[str, str]:
    """Extracts the section title and introductory summary from a subpackage's `__init__.py`."""

    raw_name = init_path.parent.name
    fallback_title = raw_name.upper() if raw_name.lower() == "cli" else raw_name.replace("_", " ").title()

    try:
        source_code = init_path.read_text(encoding="utf-8")
        tree = ast.parse(source_code)
    except Exception:
        return fallback_title, ""

    title = ""
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "__title__" and isinstance(node.value, ast.Constant):
                    title = str(node.value.value)
                    break
        elif (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == "__title__"
            and isinstance(node.value, ast.Constant)
        ):
            title = str(node.value.value)
            break

    if not title:
        title = fallback_title

    doc = ast.get_docstring(tree) or ""
    if not doc:
        return title, ""

    lines: list[str] = []
    for line in doc.strip().splitlines():
        stripped = line.strip()
        if stripped.startswith("---") or stripped.startswith("###") or stripped.startswith("```"):
            break
        lines.append(line)

    summary_text = "\n".join(lines).strip()
    paragraphs = [
        re.sub(r"[ \t]+", " ", "\n".join(part.strip() for part in p.splitlines()))
        for p in summary_text.split("\n\n")
        if p.strip()
    ]

    return title, "\n\n".join(paragraphs)


def _discover_subpackages() -> dict[str, _SubpackageInfo]:
    """Discovers all subpackages and their metadata directly under the `src/xulbux/` directory."""

    subpackages: dict[str, _SubpackageInfo] = {}

    for subpkg_dir in sorted(DIR_SRC_XULBUX.iterdir()):
        if (
            subpkg_dir.is_dir()
            and not subpkg_dir.name.startswith((".", "_"))
            and (init_file := subpkg_dir / "__init__.py").exists()
        ):
            title, description = _extract_subpackage_info(init_file)
            subpackages[subpkg_dir.name] = {
                "title": title,
                "description": description,
                "modules": [],
            }

    return subpackages


def generate_modules_overview() -> str:
    """Generates Markdown documentation for the modules overview guide page."""

    core_modules: list[tuple[str, str, str]] = []
    subpackages = _discover_subpackages()

    for py_file in sorted(DIR_SRC_XULBUX.rglob("*.py")):
        if py_file.name.startswith("_"):
            continue

        rel_path = py_file.relative_to(DIR_SRC_XULBUX).with_suffix("")
        parts = rel_path.parts
        flat_name = ".".join(parts)
        link = f"/docs/api/{flat_name}"
        summary = _extract_module_summary(py_file)

        if len(parts) == 1:
            core_modules.append((flat_name, link, summary))
        elif (top_pkg := parts[0]) in subpackages:
            subpackages[top_pkg]["modules"].append((flat_name, link, summary))

    lines: list[str] = [
        "# Modules Overview",
        "",
        "This page provides a quick overview of all available modules and their purpose.<br>",
        "For detailed API documentation, click on any module name.",
        "",
        "## Core Modules",
        "",
        "These are the main modules you'll interact with most.",
        "",
    ]

    for name, link, summary in core_modules:
        lines.append(f"### [`{name}`]({link})")
        lines.append("")
        if summary:
            lines.append(summary)
            lines.append("")

    for subpkg in subpackages.values():
        lines.append("<br>")
        lines.append("")
        lines.append(f"## {subpkg['title']}")
        lines.append("")
        if description := subpkg["description"]:
            lines.append(description)
            lines.append("")

        for name, link, summary in subpkg["modules"]:
            lines.append(f"### [`{name}`]({link})")
            lines.append("")
            if summary:
                lines.append(summary)
                lines.append("")

    return "\n".join(lines)


def generate_llms_txt() -> str:
    """Generates `/llms.txt` documenting guides and all API modules for AI assistants."""

    core_modules: list[tuple[str, str, str]] = []
    subpackages = _discover_subpackages()

    for py_file in sorted(DIR_SRC_XULBUX.rglob("*.py")):
        if py_file.name.startswith("_"):
            continue

        rel_path = py_file.relative_to(DIR_SRC_XULBUX).with_suffix("")
        parts = rel_path.parts
        flat_name = ".".join(parts)
        link = f"{SITE_URL}/docs/api/{flat_name}"
        summary = " ".join(_extract_module_summary(py_file).replace("<br>", " ").split())

        if len(parts) == 1:
            core_modules.append((f"xulbux.{flat_name}", link, summary))
        elif (top_pkg := parts[0]) in subpackages:
            subpackages[top_pkg]["modules"].append((f"xulbux.{flat_name}", link, summary))

    lines: list[str] = [
        "# XulbuX Python Library",
        "",
        (
            "> A modern, high-performance Python 3.12+ library compiled to C via MyPyC for terminal styling,"
            " color manipulation, console UI, file system operations, data processing, regex building,"
            " string utilities, and system introspection."
        ),
        "",
        "## Guides",
        "",
        (
            f"- [Getting Started]({SITE_URL}/docs/guide/get-started):"
            " Installation, package aliasing (`import xulbux as xx`), and quickstart examples."
        ),
        (
            f"- [Modules Overview]({SITE_URL}/docs/guide/modules):"
            " High-level overview of all core modules, base utilities, and CLI tools."
        ),
        (
            f"- [CLI Tools]({SITE_URL}/docs/guide/cli-tools):"
            " Command-line previews (`xulbux-lib ansi`, `xulbux-lib c256`, `xulbux-lib tc`)."
        ),
        f"- [Changelog]({SITE_URL}/changelog): Release history and breaking changes.",
        "",
        "## Core Modules",
        "",
    ]

    for name, link, summary in core_modules:
        lines.append(f"- [`{name}`]({link}): {summary}")

    for subpkg in subpackages.values():
        lines.append("")
        lines.append(f"## {subpkg['title']}")
        lines.append("")
        for name, link, summary in subpkg["modules"]:
            lines.append(f"- [`{name}`]({link}): {summary}")

    lines.append("")
    return "\n".join(lines)


def get_base_sidebar(website_src_dir: Path) -> list[Any]:
    """Returns the base sidebar structure from the `.vitepress/sidebar.json` file in<br>
    the `website/src` directory, or an empty list if the file doesn't exist or is invalid."""

    if (src_sidebar_file := website_src_dir / PATH_SIDEBAR_REL).exists() and (
        src_content := src_sidebar_file.read_text(encoding="utf-8").strip()
    ):
        with suppress(json.JSONDecodeError):
            parsed = json.loads(src_content)
            if isinstance(parsed, list):
                return cast("list[Any]", parsed)

    return []


def _process_single_file(file_path: Path) -> None:
    """Processes a single changed file (Python source or Markdown docs) and updates the build."""

    # Handle root change log:
    if (resolved := file_path.resolve()) == PATH_CHANGELOG.resolve():
        PATH_WEBSITE_CHANGELOG.parent.mkdir(parents=True, exist_ok=True)
        if not (content := PATH_CHANGELOG.read_text(encoding="utf-8")).startswith("---"):
            content = "---\ntitle: Changelog\nsidebar: false\noutline: [2, 3]\npageClass: changelog-page\n---\n\n" + content
        PATH_WEBSITE_CHANGELOG.write_text(
            transform_special_docs_components(insert_minor_version_headers(content)), encoding="utf-8"
        )
        print(f"  generated {PATH_WEBSITE_CHANGELOG.name}")

    # Handle project brand icons & logos:
    elif resolved.parent == DIR_BRAND_ASSETS.resolve() and resolved.name in WEBSITE_BRAND_ASSET_SET:
        DIR_WEBSITE_PUBLIC.mkdir(parents=True, exist_ok=True)
        shutil.copy2(resolved, DIR_WEBSITE_PUBLIC / resolved.name)
        print(f"  copied {resolved.name}")

    # Handle Python source file:
    elif resolved.suffix == ".py" and DIR_SRC_XULBUX in resolved.parents:
        if PATH_API_LINKS.exists():
            with suppress(json.JSONDecodeError):
                API_LINKS.update(json.loads(PATH_API_LINKS.read_text("utf-8")))

        flat_module_path = str(file_path.relative_to(DIR_SRC_XULBUX).with_suffix("")).replace("\\", "/").replace("/", ".")
        api_path = f"xulbux.{flat_module_path}"

        md_file_path = DIR_API_OUT / f"{flat_module_path}.md"
        md_file_path.parent.mkdir(parents=True, exist_ok=True)

        md_file_path.write_text(generate_md_for_api(api_path), encoding="utf-8")
        PATH_API_LINKS.write_text(json.dumps(API_LINKS, indent=2), encoding="utf-8")

        print(f"  generated {md_file_path.name} ({api_path})")

        # Update modules overview in case module docstring changed:
        modules_md = generate_modules_overview()
        PATH_MODULES_BUILD.parent.mkdir(parents=True, exist_ok=True)
        PATH_MODULES_BUILD.write_text(modules_md, encoding="utf-8")
        print(f"  updated {PATH_MODULES_BUILD.name}")

    # Handle local Isolux theme file:
    elif DIR_LOCAL_ISOLUX_DIST in resolved.parents and resolved.name in ISOLUX_THEME_FILES:
        DIR_THEMES_BUILD.mkdir(parents=True, exist_ok=True)
        (DIR_THEMES_BUILD / resolved.name).write_bytes(resolved.read_bytes().replace(b"\r\n", b"\n"))
        if (src_style := DIR_WEBSITE_SRC / ".vitepress" / "theme" / "style.css").is_file():
            shutil.copy2(src_style, PATH_STYLE_CSS_BUILD)
            _apply_isolux_theme_colors()
        print(f"  synced local Isolux theme ({resolved.name})")

    # Handle manual docs source file:
    elif DIR_WEBSITE_SRC in resolved.parents:
        dest_path = DIR_WEBSITE_BUILD / resolved.relative_to(DIR_WEBSITE_SRC)
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        if resolved.suffix == ".md":
            dest_path.write_text(transform_special_docs_components(resolved.read_text("utf-8")), encoding="utf-8")
        else:
            shutil.copy2(resolved, dest_path)
            if dest_path == PATH_STYLE_CSS_BUILD:
                _apply_isolux_theme_colors()

        print(f"  copied {dest_path.name}")


def _format_css_var_lines(
    var_specs: tuple[tuple[str, str, str], ...],
    palettes: dict[str, dict[str, Any]],
) -> list[str]:
    """Formats a sequence of `(css_var, source, key_or_expr)` specs into CSS declaration lines."""

    lines: list[str] = []
    for css_var, source, key_or_expr in var_specs:
        if source == "raw":
            lines.append(f"  {css_var}: {key_or_expr};")
        elif isinstance(hex_val := palettes.get(source, {}).get(key_or_expr), str) and hex_val.startswith("#"):
            lines.append(f"  {css_var}: {hex_val.lower()};")
    return lines


def _load_theme_palette(theme_path: Path) -> dict[str, str] | None:
    """Loads workbench `colors` and `tokenColors` (`scope:<name>`) from an Isolux theme JSON file."""

    if not isinstance(raw_colors := (theme_data := json.loads(theme_path.read_text(encoding="utf-8"))).get("colors"), dict):
        return None

    palette: dict[str, str] = {
        str(key): str(val) for key, val in cast("dict[str, Any]", raw_colors).items() if isinstance(val, str)
    }
    if isinstance(token_colors := theme_data.get("tokenColors"), list):
        for entry in cast("list[Any]", token_colors):
            if (
                isinstance(entry, dict)
                and isinstance(settings := cast("dict[str, Any]", entry).get("settings"), dict)
                and isinstance(fg := cast("dict[str, Any]", settings).get("foreground"), str)
            ):
                scopes = cast("dict[str, Any]", entry).get("scope")
                scope_list: list[Any] = (
                    [scopes] if isinstance(scopes, str) else cast("list[Any]", scopes) if isinstance(scopes, list) else []
                )
                for scope in scope_list:
                    if isinstance(scope, str):
                        palette[f"scope:{scope}"] = fg

    return palette


def _apply_isolux_theme_colors() -> None:
    """Injects the Isolux Pro light, dark, and ANSI terminal colors into `:root` and `.dark` of the built `style.css`."""

    dark_theme_path = DIR_THEMES_BUILD / "isolux-pro-dark.json"
    light_theme_path = DIR_THEMES_BUILD / "isolux-pro-light.json"
    if not dark_theme_path.is_file() or not light_theme_path.is_file() or not PATH_STYLE_CSS_BUILD.is_file():
        return

    with suppress(Exception):
        if (dark_palette := _load_theme_palette(dark_theme_path)) is None or (
            light_palette := _load_theme_palette(light_theme_path)
        ) is None:
            return

        palettes: dict[str, dict[str, Any]] = {"dark": dark_palette, "light": light_palette}
        root_lines = _format_css_var_lines(ISOLUX_ROOT_VARS, palettes)
        dark_lines = _format_css_var_lines(ISOLUX_DARK_VARS, palettes)
        if not root_lines or not dark_lines:
            return

        css_content = PATH_STYLE_CSS_BUILD.read_text(encoding="utf-8")
        if "--term-black:" not in css_content and ":root {" in css_content and ".dark {" in css_content:
            root_block = "\n".join(root_lines)
            dark_block = "\n".join(dark_lines)
            updated_css = css_content.replace(":root {", f":root {{\n{root_block}\n", 1).replace(
                ".dark {", f".dark {{\n{dark_block}\n", 1
            )
            PATH_STYLE_CSS_BUILD.write_text(updated_css, encoding="utf-8")


def _download_bytes(url: str, headers: dict[str, str] | None = None, timeout: int = 10) -> bytes:
    """Downloads raw bytes from a URL with a standard `User-Agent` header."""

    req_headers = {"User-Agent": "xulbux-website-builder/1.0"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return cast("bytes", response.read())


def _fetch_isolux_vsix_openvsx() -> tuple[bytes, str] | None:
    """Fetches the latest published Isolux VSIX from Open VSX, returning `(bytes, label)` or `None`."""

    with suppress(Exception):
        meta = json.loads(_download_bytes(URL_ISOLUX_OPENVSX))
        if download_url := meta.get("files", {}).get("download"):
            version = meta.get("version", "latest")
            return _download_bytes(download_url, timeout=15), f"v{version} via Open VSX"
    return None


def _fetch_isolux_vsix_github() -> tuple[bytes, str] | None:
    """Fetches the latest published Isolux VSIX from GitHub Releases, returning `(bytes, label)` or `None`."""

    with suppress(Exception):
        headers = {"Accept": "application/vnd.github+json"}
        if gh_token := os.environ.get("GITHUB_TOKEN"):
            headers["Authorization"] = f"Bearer {gh_token}"
        meta = json.loads(_download_bytes(URL_ISOLUX_GITHUB, headers=headers))
        tag_name = meta.get("tag_name", "latest")
        for asset in meta.get("assets", []):
            if str(asset.get("name", "")).endswith(".vsix") and (download_url := asset.get("browser_download_url")):
                return _download_bytes(download_url, timeout=15), f"{tag_name} via GitHub Releases"
    return None


def _extract_themes_from_vsix(vsix_bytes: bytes) -> bool:
    """Extracts the compiled Isolux Pro theme JSON files from a `.vsix` archive into `DIR_THEMES_BUILD`."""

    with suppress(Exception), zipfile.ZipFile(io.BytesIO(vsix_bytes)) as archive:
        names = set(archive.namelist())
        entries = {file_name: f"extension/dist/{file_name}" for file_name in ISOLUX_THEME_FILES}
        if not all(entry in names for entry in entries.values()):
            return False

        DIR_THEMES_BUILD.mkdir(parents=True, exist_ok=True)
        for file_name, entry in entries.items():
            (DIR_THEMES_BUILD / file_name).write_bytes(archive.read(entry).replace(b"\r\n", b"\n"))
        return True
    return False


def _copy_local_isolux_themes() -> bool:
    """Copies the compiled Isolux Pro theme JSON files from local `../vscode-theme-isolux/dist` if present."""

    local_files = [DIR_LOCAL_ISOLUX_DIST / file_name for file_name in ISOLUX_THEME_FILES]
    if all(path.is_file() for path in local_files):
        DIR_THEMES_BUILD.mkdir(parents=True, exist_ok=True)
        for src_file in local_files:
            (DIR_THEMES_BUILD / src_file.name).write_bytes(src_file.read_bytes().replace(b"\r\n", b"\n"))
        _apply_isolux_theme_colors()
        print("  copied Isolux theme from local ../vscode-theme-isolux/dist")
        return True
    return False


def _sync_isolux_themes(prefer_local: bool = False) -> None:
    """Syncs the Isolux Pro syntax themes (preferring local `../vscode-theme-isolux/dist` when `prefer_local=True`)."""

    if prefer_local and _copy_local_isolux_themes():
        return

    if (fetched := _fetch_isolux_vsix_openvsx() or _fetch_isolux_vsix_github()) and _extract_themes_from_vsix(fetched[0]):
        _apply_isolux_theme_colors()
        print(f"  synced Isolux theme ({fetched[1]})")
        return

    if not prefer_local and _copy_local_isolux_themes():
        return

    print("[WARN] Could not fetch Isolux theme; falling back to built-in syntax theme.")


def _copy_brand_assets() -> None:
    """Copies the brand icon and dark/light logo variants from `assets/` into `DIR_WEBSITE_PUBLIC`."""

    DIR_WEBSITE_PUBLIC.mkdir(parents=True, exist_ok=True)

    for asset_name in WEBSITE_BRAND_ASSET_NAMES:
        if (src_asset := DIR_BRAND_ASSETS / asset_name).exists():
            shutil.copy2(src_asset, DIR_WEBSITE_PUBLIC / asset_name)
            print(f"  copied {asset_name}")


def _build_all_api_docs(prefer_local_theme: bool = False) -> None:
    """Discovers all Python modules, generates Markdown docs, and builds the sidebar structure."""

    # [1] Clean and recreate the build directory to ensure a fresh slate:
    if DIR_WEBSITE_BUILD.exists():
        shutil.rmtree(DIR_WEBSITE_BUILD)

    shutil.copytree(DIR_WEBSITE_SRC, DIR_WEBSITE_BUILD)
    print(f"\nCopied {DIR_WEBSITE_SRC.name} to {DIR_WEBSITE_BUILD.name}\n")

    _sync_isolux_themes(prefer_local=prefer_local_theme)

    for md_file_path in DIR_WEBSITE_BUILD.rglob("*.md"):
        if (transformed := transform_special_docs_components(content := md_file_path.read_text(encoding="utf-8"))) != content:
            md_file_path.write_text(transformed, encoding="utf-8")

    if PATH_CHANGELOG.exists():
        PATH_WEBSITE_CHANGELOG.parent.mkdir(parents=True, exist_ok=True)
        if not (content := PATH_CHANGELOG.read_text(encoding="utf-8")).startswith("---"):
            content = "---\ntitle: Changelog\nsidebar: false\noutline: [2, 3]\npageClass: changelog-page\n---\n\n" + content
        PATH_WEBSITE_CHANGELOG.write_text(
            transform_special_docs_components(insert_minor_version_headers(content)), encoding="utf-8"
        )
        print(f"  generated {PATH_WEBSITE_CHANGELOG.name}")

    _copy_brand_assets()

    # [2] Generate modules overview guide page and llms.txt:
    modules_md = generate_modules_overview()
    PATH_MODULES_BUILD.parent.mkdir(parents=True, exist_ok=True)
    PATH_MODULES_BUILD.write_text(modules_md, encoding="utf-8")
    print(f"  generated {PATH_MODULES_BUILD.name}")

    PATH_LLMS_TXT_BUILD.parent.mkdir(parents=True, exist_ok=True)
    PATH_LLMS_TXT_BUILD.write_text(generate_llms_txt(), encoding="utf-8")
    print(f"  generated {PATH_LLMS_TXT_BUILD.name}")

    # [3] Auto-discover all Python modules and generate markdown files for them:
    sidebar_root_items: list[dict[str, Any]] = []
    sidebar_groups: dict[str, list[dict[str, str]]] = {}
    sidebar_items: list[dict[str, Any]] = []

    for py_file in sorted(DIR_SRC_XULBUX.rglob("*.py")):
        if py_file.name.startswith("_"):
            continue

        rel_path = py_file.relative_to(DIR_SRC_XULBUX).with_suffix("")
        flat_module_path = str(rel_path).replace("\\", "/").replace("/", ".")

        api_path = f"xulbux.{flat_module_path}"
        page_title = py_file.stem.replace("_", " ").title()

        md_file_path = DIR_API_OUT / f"{flat_module_path}.md"
        link_path = f"/docs/api/{flat_module_path}"

        final_md = generate_md_for_api(api_path)
        md_file_path.parent.mkdir(parents=True, exist_ok=True)
        md_file_path.write_text(final_md, encoding="utf-8")
        print(f"  generated {md_file_path.name} ({api_path})")

        item = {"text": page_title, "link": link_path}

        if len(rel_path.parts) > 1:
            group_name = rel_path.parts[0].title()
            if group_name not in sidebar_groups:
                sidebar_groups[group_name] = []
            sidebar_groups[group_name].append(item)
        else:
            sidebar_root_items.append(item)

    for group_name, items in sorted(sidebar_groups.items()):
        sidebar_items.append({"text": group_name, "collapsed": False, "items": items})
    sidebar_items.extend(sidebar_root_items)

    # [4] Write `sidebar.json`:
    sidebar_data = get_base_sidebar(DIR_WEBSITE_SRC)
    sidebar_data.append({"text": "API Reference", "items": sidebar_items})

    sidebar_file = DIR_WEBSITE_BUILD / PATH_SIDEBAR
    sidebar_file.parent.mkdir(parents=True, exist_ok=True)
    sidebar_file.write_text(json.dumps(sidebar_data, indent=2), encoding="utf-8")
    print(f"\nGenerated sidebar.json with {len(sidebar_root_items) + sum(len(i) for i in sidebar_groups.values())} items\n")

    # [5] Write `api-links.json`:
    PATH_API_LINKS.parent.mkdir(parents=True, exist_ok=True)
    PATH_API_LINKS.write_text(json.dumps(API_LINKS, indent=2), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build xulbux website.")
    parser.add_argument("--dev", action="store_true", help="Run VitePress in dev mode")
    parser.add_argument("--process-file", help="Process a single changed file")
    args = parser.parse_args()

    if args.process_file:
        _process_single_file(Path(args.process_file))
        return

    _build_all_api_docs(prefer_local_theme=args.dev)

    # [3] Build or serve the final site using VitePress:
    if not (pnpm_exe := shutil.which("pnpm")):
        print("[ERROR] pnpm is not installed or not in PATH.")
        raise SystemExit(1)

    print(f"\nRunning VitePress {'dev' if args.dev else 'build'}...\n")

    try:
        subprocess.run([pnpm_exe, "exec", "vitepress", "dev" if args.dev else "build", ".build"], cwd=DIR_WEBSITE, check=True)
    except subprocess.CalledProcessError as exc:
        print(f"VitePress failed with exit code {exc.returncode}\n")
        raise SystemExit(exc.returncode) from exc


if __name__ == "__main__":
    main()
