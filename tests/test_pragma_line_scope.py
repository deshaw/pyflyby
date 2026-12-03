"""
``# tidy-imports: ignore-import`` on an import spanning several physical lines
covers the whole statement, whichever line it is on, and is moved to the first
line when the statement is reformatted.

See "Pragmas on multi-line imports" in README.rst.
"""

import ast
from   textwrap                 import dedent, indent

import pytest

from   pyflyby._autoimp         import scan_for_import_issues
from   pyflyby._importdb        import ImportDB
from   pyflyby._imports2s       import fix_unused_and_missing_imports
from   pyflyby._importstmt      import ImportStatement
from   pyflyby._format          import FormatParams
from   pyflyby._parse           import PythonBlock

P = "# tidy-imports: ignore-import"

# id -> source importing a, b and c
SCENARIOS = {
    "after_open_paren": f"from foo import (  {P}\n    a, b,\n    c)\n",
    "first_name": f"from foo import (a,  {P}\n    b,\n    c)\n",
    "inner_line": f"from foo import (a,\n    b,  {P}\n    c)\n",
    "last_name": f"from foo import (a,\n    b,\n    c)  {P}\n",
    "close_paren_own_line": f"from foo import (\n    a,\n    b,\n    c,\n)  {P}\n",
    "backslash": f"from foo import a, \\\n    b, c  {P}\n",
    "plain_import_backslash": f"import a, \\\n    b, c  {P}\n",
    "other_comment": f"from foo import (a,  # some note\n    b,  {P}\n    c)\n",
}

scenarios = pytest.mark.parametrize(
    "source", list(SCENARIOS.values()), ids=list(SCENARIOS))


def _imported_names(source):
    return {
        alias.asname or alias.name
        for node in ast.walk(ast.parse(source))
        if isinstance(node, (ast.Import, ast.ImportFrom))
        for alias in node.names
    }


def _tidy(source, tidy_local_imports=False):
    return str(fix_unused_and_missing_imports(
        PythonBlock(source),
        db=ImportDB(""),
        remove_unused=True,
        tidy_local_imports=tidy_local_imports,
    ))


@scenarios
def test_pragma_keeps_whole_statement(source):
    assert _imported_names(_tidy(source)) == {"a", "b", "c"}


@scenarios
def test_pragma_keeps_whole_local_statement(source):
    source = "def func():\n" + indent(source, "    ") + "    return 1\n"
    result = _tidy(source, tidy_local_imports=True)
    assert _imported_names(result) == {"a", "b", "c"}


@scenarios
def test_unused_scan_honours_pragma_on_any_line(source):
    _, unused = scan_for_import_issues(PythonBlock(source))
    assert unused == []


def test_unmarked_statement_is_not_protected():
    source = f"from foo import (  {P}\n    a,\n    b)\nfrom foo import c\n"
    assert _imported_names(_tidy(source)) == {"a", "b"}


NAMES = "setup_logging, setup_metrics, setup_tracing, setup_warnings"
WRAPPED = f"""\
from foo import (  {P}
    {NAMES})
"""


@pytest.mark.parametrize(
    "source",
    [
        f"from foo import {NAMES}  {P}\n",
        f"from foo import ({NAMES.replace(', ', ',' + chr(10))})  {P}\n",
        WRAPPED,
    ],
    ids=["one_line", "last_line", "already_first"],
)
@pytest.mark.parametrize("hanging_indent", ["never", "auto", "always"])
def test_pragma_moves_to_first_line(source, hanging_indent):
    params = FormatParams(hanging_indent=hanging_indent)
    assert ImportStatement(source).pretty_print(params) == WRAPPED


def test_pragma_lone_name():
    """A lone name isn't wrapped just because of the pragma."""
    module = "m" * 40
    fits = f"from {module} import foo {P}\n"
    assert ImportStatement(fits).pretty_print() == fits
    name = "n" * 40
    assert ImportStatement(f"from {module} import {name} {P}").pretty_print() == (
        f"from {module} import (  {P}\n    {name})\n")


def test_pragma_without_parens():
    """Statements that can't be parenthesized stay on one line."""
    star = f"from {'m' * 80} import * {P}\n"
    assert ImportStatement(star).pretty_print() == star


def test_pragma_not_wrapped_with_backslash():
    """Import alignment doesn't push the pragma off the first line."""
    source = f"from foo.bar.baz import a {P}\n"
    assert ImportStatement(source).pretty_print(import_column=10) == source


def test_pragma_lone_name_with_other_comment():
    source = f"from foo import (  {P}\n    a)  # some note\n"
    assert _imported_names(_tidy(source)) == {"a"}


def test_plain_import_is_split_with_pragma_on_each_name():
    lines = _tidy(f"import os, \\\n    sys  {P}\n").splitlines()
    assert lines == [f"import os {P}", f"import sys {P}"]


def test_other_comments_on_statement_are_dropped():
    """Ordinary comments are ambiguous when a statement is rewritten."""
    result = _tidy(SCENARIOS["other_comment"])
    assert P in result
    assert "some note" not in result


@pytest.mark.xfail(
    strict=True,
    reason="Known issue: several distinct pragma comments on one statement "
           "are ambiguous, so the pragma is dropped and every name is removed",
)
def test_distinct_pragma_comments_keep_names():
    source = dedent(
        f"""\
        from foo import (a,  {P}
                         b,
                         c)  # tidy-imports: ignore-import, ignore-undefined[x]
        """
    )
    assert _imported_names(_tidy(source)) == {"a", "b", "c"}
