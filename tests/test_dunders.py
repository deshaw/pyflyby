"""
Tests for the comparison, repr and operator methods of pyflyby's value types.
"""

import pytest

from   pyflyby._flags           import CompilerFlags
from   pyflyby._idents          import (DottedIdentifier, brace_identifiers,
                                        is_identifier)
from   pyflyby._importclns      import ImportMap
from   pyflyby._importdb        import ImportDB
from   pyflyby._importstmt      import Import, ImportStatement


@pytest.mark.parametrize("low, high", [
    (Import("import aa"), Import("import bb")),
    (ImportStatement("import aa"), ImportStatement("import bb")),
    (DottedIdentifier("aa"), DottedIdentifier("bb")),
])
def test_ordering_and_equality(low, high):
    assert low < high
    assert not low < low
    assert low != high
    assert not low != low
    assert low != object()
    assert not low == object()
    assert hash(low) == hash(type(low)(low))
    with pytest.raises(TypeError):
        low < object()


def test_ImportMap_comparison():
    empty = ImportMap({})
    one = ImportMap({"aa": "bb"})
    assert one == ImportMap({"aa": "bb"})
    assert one != empty
    assert one != object()
    assert repr(one) == "ImportMap({'aa': 'bb'})"
    assert hash(one) == hash(ImportMap({"aa": "bb"}))
    assert list(one) == list(one.keys()) == list(one.iterkeys()) == ["aa"]
    assert list(one.values()) == ["bb"]
    assert list(one.iteritems()) == [("aa", "bb")]
    with pytest.raises(TypeError):
        one < object()
    with pytest.raises(TypeError):
        ImportMap(1)


def test_ImportDB_repr_and_comparison():
    code = """
        import aa
        __mandatory_imports__ = ['import bb']
        __canonical_imports__ = {'cc': 'dd'}
        __forget_imports__ = ['import ee']
    """
    db = ImportDB(code)
    assert db == ImportDB(code)
    assert not db != ImportDB(code)
    assert db != ImportDB("import aa")
    assert db != object()
    assert hash(db) == hash(ImportDB(code))
    printed = db.pretty_print()
    for expected in ["import aa", "'import bb',", "'cc': 'dd',", "'import ee',"]:
        assert expected in printed
    assert repr(db).startswith("ImportDB('''\n")


def test_Import_replace_no_match():
    imp = Import("import aa")
    assert imp.replace("bb", "cc") is imp


def test_CompilerFlags_operators():
    flags = CompilerFlags("division")
    value = int(flags)
    assert "division" | flags == flags
    assert flags | 0 is flags
    assert value & flags == flags
    assert flags ^ flags == 0
    assert value ^ flags == 0
    assert repr(flags) == "CompilerFlags(%s)" % hex(value)
    assert str(flags) == hex(value)
    assert flags.__interactive_display__().endswith(
        "# from __future__ import division")


def test_identifier_helpers():
    ident = DottedIdentifier(("aa", "bb"))
    assert ident[0] == DottedIdentifier("aa")
    assert list(ident) == [DottedIdentifier("aa"), DottedIdentifier("bb")]
    assert list(brace_identifiers(b"{aa}")) == ["aa"]
    with pytest.raises(TypeError):
        DottedIdentifier(1)
    with pytest.raises(TypeError):
        is_identifier(1)
