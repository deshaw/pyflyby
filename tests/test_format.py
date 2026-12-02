# pyflyby/test_format.py

# License for THIS FILE ONLY: CC0 Public Domain Dedication
# http://creativecommons.org/publicdomain/zero/1.0/



from   textwrap                 import dedent

import pytest

from   pyflyby._format          import FormatParams, fill, pyfill


def test_fill_1():
    result = fill(["'hello world'", "'hello two'"],
                  prefix=("print ", "      "), suffix=(" \\", ""),
                  max_line_length=25)
    expected = "print 'hello world', \\\n      'hello two'\n"
    assert result == expected


def test_pyfill_1():
    result = pyfill('print ', ["foo.bar", "baz", "quux", "quuuuux"])
    expected = 'print foo.bar, baz, quux, quuuuux\n'
    assert result == expected


def test_pyfill_2():
    result = pyfill('print ', ["foo.bar", "baz", "quux", "quuuuux"],
                    FormatParams(max_line_length=15))
    expected = dedent("""
        print (foo.bar,
               baz,
               quux,
               quuuuux)
    """).lstrip()
    assert result == expected


def test_pyfill_3():
    result = pyfill('print ', ["foo.bar", "baz", "quux", "quuuuux"],
                    FormatParams(max_line_length=14, hanging_indent='always'))
    expected = dedent("""
        print (
            foo.bar,
            baz, quux,
            quuuuux)
    """).lstrip()
    assert result == expected


def test_pyfill_4():
    result = pyfill('print ', ["foo.bar", "baz", "quux", "quuuuux"],
                    FormatParams(max_line_length=14, hanging_indent='always'))
    expected = dedent("""
        print (
            foo.bar,
            baz, quux,
            quuuuux)
    """).lstrip()
    assert result == expected


def test_pyfill_5():
    result = pyfill('print ', ["foo.bar", "baz", "quux", "quuuuux"],
                    FormatParams(max_line_length=14, hanging_indent='auto'))
    expected = dedent("""
        print (
            foo.bar,
            baz, quux,
            quuuuux)
    """).lstrip()
    assert result == expected


def test_pyfill_hanging_indent_never_1():
    prefix = 'from   foo                      import '
    #          <---------------39 chars-------------->
    tokens = ['x23456789a123456789b123456789c123456789','z1','z2']
    params = FormatParams(max_line_length=79, hanging_indent='never')
    result = pyfill(prefix, tokens, params)
    expected = dedent("""
        from   foo                      import (x23456789a123456789b123456789c123456789,
                                                z1, z2)
    """).lstrip()
    assert result == expected


def test_pyfill_hanging_indent_always_1():
    prefix = 'from   foo                      import '
    #          <---------------39 chars-------------->
    tokens = ['x23456789a123456789b123456789c123456789','z1','z2']
    params = FormatParams(max_line_length=79, hanging_indent='always')
    result = pyfill(prefix, tokens, params)
    expected = dedent("""
        from   foo                      import (
            x23456789a123456789b123456789c123456789, z1, z2)
    """).lstrip()
    assert result == expected


def test_pyfill_hanging_indent_auto_yes_1():
    prefix = 'from   foo                      import '
    #          <---------------39 chars-------------->
    tokens = ['x23456789a123456789b123456789c123456789','z1','z2']
    params = FormatParams(max_line_length=79, hanging_indent='auto')
    result = pyfill(prefix, tokens, params)
    expected = dedent("""
        from   foo                      import (
            x23456789a123456789b123456789c123456789, z1, z2)
    """).lstrip()
    assert result == expected


def test_pyfill_hanging_indent_auto_no_1():
    prefix = 'from   foo                      import '
    #          <---------------38 chars-------------->
    tokens = ['x23456789a123456789b123456789c12345678','z1','z2']
    params = FormatParams(max_line_length=79, hanging_indent='auto')
    result = pyfill(prefix, tokens, params)
    expected = dedent("""
        from   foo                      import (x23456789a123456789b123456789c12345678,
                                                z1, z2)
    """).lstrip()
    assert result == expected


@pytest.mark.parametrize("hanging_indent", ['never', 'always', 'auto'])
@pytest.mark.parametrize("token, expected", [
    # Issue #135: own indented line, not parens on an over-long one.
    ('random_teststu as random_my_testtu_foox',
     'from fooxxxx.barxxxxxx.bazxxx import (\n'
     '    random_teststu as random_my_testtu_foox)\n'),
    # Not even an indented line fits, so no parens at all.
    ('x' * 100,
     'from fooxxxx.barxxxxxx.bazxxx import ' + 'x' * 100 + '\n'),
])
def test_pyfill_single_token_1(token, expected, hanging_indent):
    if hanging_indent == 'always':
        # 'always' keeps the parens even when they don't help.
        expected = ('from fooxxxx.barxxxxxx.bazxxx import (\n'
                    '    ' + token + ')\n')
    params = FormatParams(max_line_length=60, hanging_indent=hanging_indent)
    assert pyfill('from fooxxxx.barxxxxxx.bazxxx import ', [token],
                  params) == expected


def test_pyfill_no_wrap_paren_1():
    params = FormatParams(max_line_length=20, wrap_paren=False)
    assert pyfill('import ', ['foo as bar']) == 'import foo as bar\n'
    assert pyfill('import ', ['x' * 30], params) == 'import ' + 'x' * 30 + '\n'


@pytest.mark.parametrize("kwarg", ["sep", "suffix"])
def test_fill_str_pair_deprecated(kwarg):
    with pytest.warns(DeprecationWarning, match=kwarg):
        result = fill(["a", "b"], **{kwarg: ","})  # type: ignore [arg-type]
    assert result == fill(["a", "b"], **{kwarg: (",", ",")})
