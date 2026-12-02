"""
reformat-imports *.py
reformat-imports < foo.py

Reformats the top-level 'import' blocks within the python module/script.

"""
# pyflyby/_reformat_imports.py
# Copyright (C) 2011, 2014 Karl Chen.
# License: MIT http://opensource.org/licenses/MIT


from   pyflyby._cmdline         import (ensure_main_doc, parse_args,
                                        process_actions)
from   pyflyby._imports2s       import reformat_import_statements


def main() -> None:
    ensure_main_doc(__doc__)

    options, args = parse_args(modify_action_params=True)
    def modify(x):
        return reformat_import_statements(x, params=options.params)
    process_actions(args, options.actions, modify)


if __name__ == '__main__':
    main()
