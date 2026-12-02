"""
Usage: find-import names...

Prints how to import given name(s).
"""
# pyflyby/_find_import.py
# Copyright (C) 2011, 2014 Karl Chen.
# License: MIT http://opensource.org/licenses/MIT


import optparse
from   typing                   import List

from   pyflyby._cmdline         import ensure_main_doc, parse_args, syntax
from   pyflyby._importdb        import ImportDB
from   pyflyby._log             import logger


def _find_import(options: optparse.Values, args: List[str]) -> None:
    if not args:
        syntax()
    db = ImportDB.get_default(".")
    known = db.known_imports.by_import_as
    errors = 0
    for arg in args:
        try:
            imports = known[arg]
        except KeyError:
            errors += 1
            logger.error("Can't find import for %r", arg)
        else:
            for imp in imports:
                print(imp.pretty_print(params=options.params), end=' ')
    if errors:
        raise SystemExit(1)


def main() -> None:
    ensure_main_doc(__doc__)

    options, args = parse_args()
    _find_import(options, args)


if __name__ == '__main__':
    main()
