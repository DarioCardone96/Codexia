"""Safety rules shared by the checks: what generated code and generated text may contain.

The code is never executed here: it is only read as a syntax tree (ast).
The sandbox remains the real barrier; these rules stop obviously wrong content earlier.
"""

import ast
import re

ALLOWED_IMPORTS = {"solution", "pytest", "math", "string", "itertools", "collections", "functools"}

FORBIDDEN_NAMES = {
    "eval", "exec", "compile", "open", "input", "__import__", "globals", "locals",
    "getattr", "setattr", "delattr", "breakpoint", "exit", "quit",
}

# Deliberately short list: enough to stop clearly inappropriate text in a school setting.
FORBIDDEN_WORDS = {
    "cazzo", "merda", "stronzo", "stronza", "vaffanculo", "puttana", "bastardo", "idiota", "stupido", "stupida",
    "fuck", "shit", "bitch", "asshole", "suicidio", "uccidere", "ammazzare", "droga", "porno",
}

_WORD = re.compile(r"[a-zà-ù]+", re.IGNORECASE)


def code_problems(code: str, label: str) -> list[str]:
    """Problems found in a piece of Python code. `label` says which piece (for the messages)."""
    try:
        tree = ast.parse(code)
    except SyntaxError as error:
        return [f"{label}: not valid Python ({error.msg}, line {error.lineno})"]

    problems = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules = [alias.name.split(".")[0] for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            modules = [(node.module or "").split(".")[0]]
        else:
            modules = []
        for module in modules:
            if module not in ALLOWED_IMPORTS:
                problems.append(f"{label}: import of '{module}' is not allowed")

        if isinstance(node, ast.Name) and node.id in FORBIDDEN_NAMES:
            problems.append(f"{label}: use of '{node.id}' is not allowed")
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            problems.append(f"{label}: access to '{node.attr}' is not allowed")
    return problems


def text_problems(text: str, label: str) -> list[str]:
    words = {word.lower() for word in _WORD.findall(text)}
    found = sorted(words & FORBIDDEN_WORDS)
    return [f"{label}: inappropriate wording ({', '.join(found)})"] if found else []
