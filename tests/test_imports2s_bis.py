from __future__ import print_function

import pytest
from   textwrap                 import dedent

from   pyflyby._format          import FormatParams
from   pyflyby._importdb        import ImportDB
from   pyflyby._imports2s       import fix_unused_and_missing_imports
from   pyflyby._parse           import PythonBlock


@pytest.mark.parametrize(
    ("input_str", "expected_str"),
    [
        pytest.param(
            """\
import os  --::removed::--

def foo():
    import os
    import sys  --::removed::--
    return os.getenv('FOO')
""",
            """\
def foo():
    import os
    return os.getenv('FOO')
""",
            id="local_function_unused",
        ),
        pytest.param(
            """\
def foo():
    import sys
    return sys.version
""",
            """\
def foo():
    import sys
    return sys.version
""",
            id="local_function_used",
        ),
        pytest.param(
            """\
class MyClass:
    def method(self):
        import unused_mod  --::removed::--
        return 42
""",
            """\
class MyClass:
    def method(self):
        return 42
""",
            id="local_class_method",
        ),
        pytest.param(
            """\
def outer():
    def inner():
        import unused  --::removed::--
        return 1
    return inner()
""",
            """\
def outer():
    def inner():
        return 1
    return inner()
""",
            id="local_nested_function",
        ),
        pytest.param(
            """\
import os  # Global import  --::removed::--

def foo():
    import os # Local import shadows global
    return os.getenv('FOO')  # Uses local os
""",
            """\
def foo():
    import os # Local import shadows global
    return os.getenv('FOO')  # Uses local os
""",
            id="remove_shadowed_global",
        ),
        pytest.param(
            """\
def foo():
    from os.path import (
        join,
        exists,
    )
    return join('a', 'b'), exists('/tmp')
""",
            """\
def foo():
    from os.path import (
        join,
        exists,
    )
    return join('a', 'b'), exists('/tmp')
""",
            id="multiline_local_import_all_used_no_crash",
        ),
    ],
)
def test_fix_unused_imports_local_scopes(input_str, expected_str):
    """Test unused import removal in various local scopes."""
    output = _apply_fix_unused_and_missing_imports(input_str)
    expected = _clean_code(expected_str)
    assert output == expected


@pytest.mark.parametrize(
    ("input_code", "expected_code"),
    [
        pytest.param(
            """\
import sys  # Global import

print(sys.version)  # Used at global scope

def foo():
    import sys  # Local import
    return sys.platform
""",
            """\
import sys # Global import

print(sys.version)  # Used at global scope

def foo():
    import sys  # Local import
    return sys.platform
""",
            id="keep_global_used_at_global",
        ),
        pytest.param(
            """\
import os  # Global import

def foo():
    import os  # Local import shadows global
    return os.path.join('a', 'b')

def bar():
    return os.getcwd()  # Uses global (no local import here)
""",
            """\
import os # Global import

def foo():
    import os  # Local import shadows global
    return os.path.join('a', 'b')

def bar():
    return os.getcwd()  # Uses global (no local import here)
""",
            id="keep_global_used_elsewhere",
        ),
    ],
)
def test_fix_unused_imports_keep_global(input_code, expected_code):
    """Keep global import when it's used in different scopes."""
    output = _apply_fix_unused_and_missing_imports(input_code)
    expected = _clean_code(expected_code)
    assert output == expected


def _clean_code(code: str) -> str:
    """Remove lines ending with --::removed::-- from code."""
    lines = code.split('\n')
    cleaned = [line for line in lines if not line.rstrip().endswith('--::removed::--')]
    return '\n'.join(cleaned)


def _apply_fix_unused_and_missing_imports(
    code: str, tidy_local_imports: bool = True
) -> str:
    """Apply fix_unused_and_missing_imports to code and return result as string.

    The input code can use --::removed::-- markers at the end of lines to document
    which lines are expected to be removed. These markers are stripped before processing.
    """
    cleaned_code = _clean_code(code)
    input_block = PythonBlock(dedent(cleaned_code).lstrip())
    db = ImportDB("")
    output = fix_unused_and_missing_imports(
        input_block, db=db, tidy_local_imports=tidy_local_imports
    )
    return str(output)


# TODO: Implement removal of local import when global import is used elsewhere.
@pytest.mark.xfail(strict=False)
def test_fix_unused_imports_local_and_global_same_name():
    """Remove local import when global import is used elsewhere and sufficient."""
    input_str = """\
import os  # Global import

def fun_1():
    import os  # Local import - should be removed, global is sufficient --::removed::--
    return os.path.join('a', 'b')

def fun_2():
    return os.getcwd()  # Uses global import

result = os.getcwd()  # Global scope usage
"""

    expected_str = """\
import os  # Global import

def fun_1():
    return os.path.join('a', 'b')

def fun_2():
    return os.getcwd()  # Uses global import

result = os.getcwd()  # Global scope usage
"""

    output = _apply_fix_unused_and_missing_imports(input_str)
    expected = _clean_code(expected_str)
    assert output == expected


@pytest.mark.parametrize("tidy_local_imports", (False, True))
@pytest.mark.parametrize(
    ("input_code", "expected_code"),
    [
        pytest.param(
            """\
def f():
    import math
    x = math.inf + inf
""",
            """\
from numpy import inf

def f():
    import math
    x = math.inf + inf
""",
            id="no_global_imports_with_local",
        ),
        pytest.param(
            """\
import os

def f():
    import math
    x = math.inf + inf
""",
            """\
import os
from numpy import inf

def f():
    import math
    x = math.inf + inf
""",
            id="existing_global_imports_with_local",
        ),
        pytest.param(
            """\
def f():
    x = inf
""",
            """\
from numpy import inf

def f():
    x = inf
""",
            id="no_global_no_local_imports",
        ),
    ],
)
def test_add_missing_imports_with_local_imports(
    input_code, expected_code, tidy_local_imports
):
    """Regression test: missing imports must be added at module level even when
    only local imports exist and tidy_local_imports is enabled.

    """
    input_block = PythonBlock(dedent(input_code).lstrip())
    db = ImportDB("from numpy import inf")
    output = fix_unused_and_missing_imports(
        input_block, db=db, add_missing=True, remove_unused=False,
        add_mandatory=False, tidy_local_imports=True,
    )
    result = str(output)
    expected = dedent(expected_code).lstrip()
    assert result == expected


@pytest.mark.parametrize(
    ("input_code", "expected_code"),
    [
        pytest.param(
            """\
def foo():
    from numpy import add, mean
    mean(1, 2)
""",
            """\
from __future__ import annotations

def foo():
    from numpy import mean
    mean(1, 2)
""",
            id="partial_local_removal",
        ),
        pytest.param(
            """\
def foo():
    from numpy import add
    pass
""",
            """\
from __future__ import annotations

def foo():
    pass
""",
            id="full_local_removal",
        ),
    ],
)
def test_tidy_local_imports_with_added_mandatory_import(input_code, expected_code):
    """Regression test: adding a mandatory global import shifts the block
    indices, but deferred local-import removals must still be applied to the
    correct (original) block rather than being silently dropped.

    """
    input_block = PythonBlock(dedent(input_code).lstrip())
    db = ImportDB('__mandatory_imports__ = ["from __future__ import annotations"]')
    output = fix_unused_and_missing_imports(
        input_block, db=db, tidy_local_imports=True,
    )
    result = str(output)
    expected = dedent(expected_code).lstrip()
    assert result == expected


@pytest.mark.parametrize(
    ("code", "tidy_local", "expect_present", "expect_absent"),
    [
        pytest.param(
            """\
def foo():
    import os
    import sys
    return os.getenv('FOO')
""",
            False,
            ["import sys", "import os"],
            [],
            id="default_keeps_unused_local",
        ),
        pytest.param(
            """\
def foo():
    import os
    import sys
    return os.getenv('FOO')
""",
            True,
            ["import os"],
            ["import sys"],
            id="opt_in_removes_unused_local",
        ),
    ],
)
def test_tidy_local_imports_flag(
    subtests, code, tidy_local, expect_present, expect_absent
):
    """Test that tidy_local_imports default (False) keeps local imports untouched,
    and opt-in (True) removes unused ones."""
    input_block = PythonBlock(dedent(code).lstrip())
    db = ImportDB("")
    output = fix_unused_and_missing_imports(
        input_block, db=db, tidy_local_imports=tidy_local
    )
    result = str(output)
    for s in expect_present:
        with subtests.test(msg="present", i=s):
            assert s in result, f"expected {s!r} to be present"
    for s in expect_absent:
        with subtests.test(msg="absent", i=s):
            assert s not in result, f"expected {s!r} to be absent"


@pytest.mark.parametrize("width", (79, 60, 40))
def test_tidy_local_imports_respect_width(width):
    """Local imports tidied with ``tidy_local_imports`` should be wrapped
    according to the configured ``--width`` (max_line_length), just like
    top-level imports."""
    code = (
        "def foo():\n"
        "    from aaa.bbb.ccc.ddd import (eee, fff, ggg, hhh, iii, jjj, kkk,\n"
        "        lll, mmm, nnn, ooo, ppp, qqq, rrr)\n"
        "    print(eee, fff, ggg, hhh)\n"
        "    print(iii, jjj, kkk, lll)\n"
        "    print(nnn, ooo, ppp, qqq, rrr)\n"
    )
    input_block = PythonBlock(code)
    db = ImportDB("")
    output = fix_unused_and_missing_imports(
        input_block, db=db, tidy_local_imports=True,
        params=FormatParams(max_line_length=width),
    )
    result = str(output)
    # The unused ``mmm`` is removed...
    assert "mmm" not in result
    # ...and every line honours the configured width.
    for line in result.split("\n"):
        assert len(line) <= width, f"line exceeds width {width}: {line!r}"


@pytest.mark.parametrize(
    ("code", "tidy_local", "expect_present", "expect_absent"),
    [
        pytest.param(
            """\
import os  # tidy-imports: ignore-import
import sys
print(sys.version)
""",
            False,
            ["import os", "import sys"],
            [],
            id="top_level_pragma_keeps_unused",
        ),
        pytest.param(
            """\
def foo():
    import os  # tidy-imports: ignore-import
    import sys
    return sys.version
""",
            True,
            ["import os", "import sys"],
            [],
            id="local_pragma_keeps_unused",
        ),
        pytest.param(
            """\
import os  # tidy-imports: ignore-import
import json
print(os.getcwd())
""",
            False,
            ["import os"],
            ["import json"],
            id="pragma_only_protects_annotated_line",
        ),
        pytest.param(
            """\
from os import path  # tidy-imports: ignore-import
x = 1
""",
            False,
            ["from os import path"],
            [],
            id="pragma_from_import",
        ),
        pytest.param(
            """\
class MyClass:
    def method(self):
        import os  # tidy-imports: ignore-import
        return 42
""",
            True,
            ["import os"],
            [],
            id="pragma_local_class_method",
        ),
        pytest.param(
            """\
from foo.bar import baz  # tidy-imports: ignore-import
from aaaaa.bbbbb.ccccc.ddddd.eee import ggggg  # tidy-imports: ignore-import
""",
            False,
            ["from foo.bar", "baz", "aaaaa.bbbbb.ccccc.ddddd.eee", "ggggg"],
            [],
            id="pragma_long_from_import_wraps",
        ),
        pytest.param(
            """\
def foo():
    from aaaaa.bbbbb.ccccc.ddddd.eee import ggggg  # tidy-imports: ignore-import
    return 42
""",
            True,
            ["aaaaa.bbbbb.ccccc.ddddd.eee", "ggggg"],
            [],
            id="pragma_long_local_from_import",
        ),
        pytest.param(
            """\
from foo.bar import baz  # tidy-imports: ignore-import
from foo.bar import abc  # tidy-imports: ignore-import
""",
            False,
            ["abc", "baz", "tidy-imports: ignore-import"],
            [],
            id="pragma_two_lines_same_module",
        ),
        pytest.param(
            """\
from foo.bar import (abc, baz)  # tidy-imports: ignore-import
""",
            False,
            ["abc", "baz", "tidy-imports: ignore-import"],
            [],
            id="pragma_multi_name_statement",
        ),
        pytest.param(
            """\
from foo import (
    kept,    # tidy-imports: ignore-import
    dropped,
)
""",
            False,
            ["kept", "dropped"],
            [],
            id="pragma_paren_group_statement_level",
        ),
        pytest.param(
            """\
import os, \\
    sys  # tidy-imports: ignore-import
""",
            False,
            ["import os", "import sys"],
            [],
            id="pragma_backslash_import_last_line",
        ),
    ],
)
def test_ignore_import_pragma(
    subtests, code, tidy_local, expect_present, expect_absent
):
    """Test that '# tidy-imports: ignore-import' prevents removal."""
    input_block = PythonBlock(dedent(code).lstrip())
    db = ImportDB("")
    output = fix_unused_and_missing_imports(
        input_block, db=db, tidy_local_imports=tidy_local
    )
    result = str(output)
    for s in expect_present:
        with subtests.test(msg="present", i=s):
            assert s in result, f"expected {s!r} to be present"
    for s in expect_absent:
        with subtests.test(msg="absent", i=s):
            assert s not in result, f"expected {s!r} to be absent"


@pytest.mark.parametrize("remove_unused", [True, False])
def test_ignore_import_pragma_same_module_merged(remove_unused):
    """Marked imports from one module with identical pragmas are merged into a
    single statement that keeps the pragma; unmarked imports from that module
    are merged separately and never pick the pragma up."""
    code = dedent(
        """\
        from foo.bar import baz  # tidy-imports: ignore-import
        from foo.bar import abc  # tidy-imports: ignore-import
        from foo.bar import x
        from foo.bar import y
        """
    )
    output = fix_unused_and_missing_imports(
        PythonBlock(code), db=ImportDB(""), remove_unused=remove_unused
    )
    lines = [" ".join(line.split()) for line in str(output).splitlines()]
    pragma = "# tidy-imports: ignore-import"
    assert f"from foo.bar import abc, baz {pragma}" in lines
    if remove_unused:
        assert not any(" x" in line or " y" in line for line in lines)
    else:
        assert "from foo.bar import x, y" in lines


@pytest.mark.parametrize("module", ["application.infrastructure.hooks"])
def test_ignore_import_pragma_kept_when_merged_line_wraps(module):
    """Marked imports merged into one statement that wraps onto several lines
    are all kept, not only the names on the line carrying the pragma."""
    pragma = "# tidy-imports: ignore-import"
    code = dedent(
        f"""\
        from {module} import setup_logging  {pragma}
        from {module} import setup_metrics  {pragma}
        from {module} import setup_tracing  {pragma}
        """
    )
    output = fix_unused_and_missing_imports(
        PythonBlock(code), db=ImportDB(""), remove_unused=True
    )
    result = str(output)
    for name in ("setup_logging", "setup_metrics", "setup_tracing"):
        assert name in result, result
    assert "\n" in result.rstrip("\n")  # really did wrap


@pytest.mark.parametrize(
    "code",
    [
        pytest.param(
            """\
from foo import (a,
                 b,  # tidy-imports: ignore-import
                 c,)
""",
            id="pragma_middle_line",
        ),
        pytest.param(
            """\
from foo import (a,  # some note
                 b,  # tidy-imports: ignore-import
                 c,)
""",
            id="pragma_middle_line_with_other_comment",
        ),
        pytest.param(
            """\
from foo import (a,
                 b,
                 c,)  # tidy-imports: ignore-import
""",
            id="pragma_last_line",
        ),
    ],
)
def test_ignore_import_pragma_applies_to_whole_statement(code):
    """A pragma on any physical line of a statement keeps all its names, even
    when other comments are present on the statement."""
    output = fix_unused_and_missing_imports(
        PythonBlock(code), db=ImportDB(""), remove_unused=True
    )
    result = " ".join(str(output).split())
    assert "import a, b, c # tidy-imports: ignore-import" in result, result


@pytest.mark.parametrize(
    ("code", "expect_warned", "expect_unwarned"),
    [
        pytest.param(
            """\
# tidy-imports: ignore-undefined[c,get_config]
c.NotebookApp.port = 8888
get_config()
other_thing()
""",
            ["other_thing"],
            ["c", "get_config"],
            id="names_listed_explicitly",
        ),
        pytest.param(
            """\
print(c)
c.port = foo(bar)  # tidy-imports: ignore-undefined
print(c, foo)
d.foo = 1
""",
            ["d"],
            ["c", "foo", "bar"],
            id="bare_pragma_infers_names_for_whole_file",
        ),
    ],
)
def test_ignore_undefined_pragma(
    subtests, capsys, code, expect_warned, expect_unwarned
):
    fix_unused_and_missing_imports(PythonBlock(dedent(code).lstrip()), db=ImportDB(""))
    out, err = capsys.readouterr()
    assert not err
    for name in expect_warned:
        with subtests.test(msg="warned", i=name):
            assert "undefined name %r" % name in out
    for name in expect_unwarned:
        with subtests.test(msg="unwarned", i=name):
            assert "undefined name %r" % name not in out


def test_ignore_undefined_pragma_suppresses_add(capsys):
    """An ignored name is not auto-imported either."""
    input_block = PythonBlock("# tidy-imports: ignore-undefined[np]\nnp.zeros(3)\n")
    db = ImportDB("import numpy as np")
    output = fix_unused_and_missing_imports(input_block, db=db, add_mandatory=False)
    assert "import numpy" not in str(output)
    out, err = capsys.readouterr()
    assert not err
    assert "undefined name" not in out
