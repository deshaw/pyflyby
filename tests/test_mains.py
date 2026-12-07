"""
In-process tests for the ``main()`` functions of small command-line tools.
"""

import pytest
import sys

from   pyflyby                  import (_autoipython, _collect_exports,
                                        _transform_imports)


def test_transform_imports_main(monkeypatch, tmp_path):
    path = tmp_path / "x.py"
    path.write_text("from aa import bb\nbb\n")
    monkeypatch.setattr(sys, "argv", [
        "transform-imports", "--transform", "aa=cc", "--replace", str(path)])
    with pytest.raises(SystemExit) as exc:
        _transform_imports.main()
    assert exc.value.code == 0
    assert path.read_text() == "from   cc                       import bb\nbb\n"


def test_collect_exports_main(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["collect-exports", "fractions"])
    _collect_exports.main()
    assert "import Fraction" in capsys.readouterr().out


def test_collect_exports_main_bad_module(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv",
                        ["collect-exports", "nonexistent_module_61902"])
    with pytest.raises(SystemExit):
        _collect_exports.main()
    assert "nonexistent_module_61902" in capsys.readouterr().err


@pytest.fixture
def ipython_calls(monkeypatch):
    calls = []
    monkeypatch.setattr(_autoipython, "start_ipython_with_autoimporter",
                        lambda args: calls.append(("start", args)))
    monkeypatch.setattr(_autoipython, "install_in_ipython_config_file",
                        lambda: calls.append(("install",)))
    return calls


@pytest.mark.parametrize("args, expected", [
    (["--help"], [("start", ["--help"])]),
    (["--install"], [("install",)]),
    (["console"], [("start", ["console"])]),
])
def test_autoipython_main(ipython_calls, args, expected):
    _autoipython.main(args)
    assert ipython_calls == expected


def test_autoipython_main_install_extra_args(ipython_calls):
    with pytest.raises(ValueError):
        _autoipython.main(["--install", "extra"])
    assert ipython_calls == []
