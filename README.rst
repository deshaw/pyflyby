#########
 Pyflyby
#########

.. image:: https://badge.fury.io/py/pyflyby.svg
   :target: https://pypi.org/project/pyflyby/

Pyflyby is a set of Python programming productivity tools for Python.

For command-line interaction:
  * ``py``: command-line multitool

For IPython interaction:
  * ``autoimporter``: automatically imports symbols when needed.

For editing python source code:
  * ``tidy-imports``: adds missing 'import's, removes unused 'import's,
    and also reformats import blocks.
  * ``find-import``: prints to stdout how to import a particular symbol.
  * ``reformat-imports``: reformats ``import`` blocks
  * ``collect-imports``: prints out all the imports in a given set of files.
  * ``collect-exports``: prints out definitions in a given set of modules,
    in the form of import statements.
  * ``transform-imports``: renames imported modules/functions.

`Learn more about Pyflyby <https://www.deshaw.com/library/desco-quansight-improving-jupyter-efficiency>`_ in this blog post.

Installation
============

.. code:: bash

    $ pip install pyflyby

This creates an alias for your `ipython` named `py` which runs the `pyflyby` plug internally.
 `pyflyby` has a dependency on `ipython`, if it isn't already installed do install it with:

.. code:: bash

    $ pip install ipython


Quick start: Autoimporter + IPython
===================================

.. code:: bash

   $ py
   In [1]: re.search("[a-z]+", "....hello...").group(0)
   [PYFLYBY] import re
   Out[1]: 'hello'

   In [2]: scoreatpercentile(arange(5), 50)
   [PYFLYBY] from numpy import arange
   [PYFLYBY] from scipy.stats import scoreatpercentile
   Out[2]: 2.0

To load pyflyby into an existing IPython session as a 1-off:

.. code:: bash

   $ ipython
   In [1]: %load_ext pyflyby

To configure IPython/Jupyter Notebook to load pyflyby automatically:

.. code:: bash

   $ py pyflyby.install_in_ipython_config_file

or

.. code:: bash

   $ echo 'c.InteractiveShellApp.extensions.append("pyflyby")' \
     >> ~/.ipython/profile_default/ipython_config.py

   $ ipython
   In [1]: b64decode('aGVsbG8=')
   [PYFLYBY] from base64 import b64decode
   Out[1]: b'hello'

Auto importer lazy variables
----------------------------

It is possible to use the autoimporter to lazily define variables.

To use, put the following in your IPython startup files
(``~/.ipython/profile_default/startup/autoimp.py``), or in your IPython
configuration file:

.. code:: python


    from pyflyby import add_import

    add_import("foo", "foo = 1")

    add_import(
        "df, data as dd",
        '''
        import pandas as pd
        data = [1,2,3]
        df =  pd.DataFrame(data)
    ''')


You can add the keyword ``strict=False`` to not fail if not in IPython or of the
pyflyby extensions is not loaded.




Quick start: ``py`` command-line multi-tool
===========================================

.. code:: bash

  $ py b64decode aGVsbG8=
  [PYFLYBY] from base64 import b64decode
  [PYFLYBY] b64decode('aGVsbG8=', altchars=None)
  b'hello'

  $ py log2 sys.maxsize
  [PYFLYBY] from numpy import log2
  [PYFLYBY] import sys
  [PYFLYBY] log2(9223372036854775807)
  63.0

  $ py 'plot(cos(arange(30)))'
  [PYFLYBY] from numpy import arange
  [PYFLYBY] from numpy import cos
  [PYFLYBY] from matplotlib.pyplot import plot
  [PYFLYBY] plot(cos(arange(30)))
  <plot>

  $ py 38497631 / 13951446
  2.7594007818257693

  $ py foo.py

Quick start: ``tidy-imports``
=============================

To use ``tidy-imports``, just specify the filename(s) to tidy.

For example:

.. code::

   $ echo 're.search("[a-z]+", "....hello..."), scoreatpercentile(arange(5), 50)' > foo.py

   $ tidy-imports foo.py
   --- /tmp/foo.py
   +++ /tmp/foo.py
   @@ -1 +1,5 @@
   +from   numpy                    import arange
   +from   scipy.stats              import scoreatpercentile
   +import re
   +
    re.search("[a-z]+", "....hello..."), scoreatpercentile(arange(5), 50)

   Replace /tmp/foo.py? [y/N]

To exclude a file, use `--exclude <pattern>`.

Local imports
-------------

By default, ``tidy-imports`` only touches top-level import statements.
To also tidy imports inside function and class bodies (removing unused local
imports), use the ``--tidy-local-imports`` flag:

.. code:: bash

   $ tidy-imports --tidy-local-imports foo.py

You can make this the default for a project via ``pyproject.toml`` (see
`Per-Project configuration of tidy-imports`_).

Imports only needed for type checking
-------------------------------------

``tidy-imports`` understands string annotations, ``from __future__ import
annotations`` and ``if TYPE_CHECKING:`` blocks. With
``--type-checking-imports=report`` it lists top-level imports that are only
used in annotations that are never evaluated at runtime (string annotations,
annotations under ``from __future__ import annotations``, local variable
annotations, type comments, ``if TYPE_CHECKING:`` blocks), and warns about
imports under ``if TYPE_CHECKING:`` that are used at runtime.
``--type-checking-imports=move`` also moves them into an
``if TYPE_CHECKING:`` block:

.. code:: bash

   $ tidy-imports --type-checking-imports=move foo.py
   [PYFLYBY] foo.py: moved 'from decimal import Decimal' into 'if TYPE_CHECKING:'
   [PYFLYBY] foo.py: added 'from typing import TYPE_CHECKING'
   --- foo.py
   +++ foo.py
   @@ -1,6 +1,9 @@
    from __future__ import annotations
   -from decimal import Decimal
    import os
   +from   typing                   import TYPE_CHECKING

   +if TYPE_CHECKING:
   +    from   decimal                  import Decimal
   +
    def f(x: Decimal) -> str:
        return os.sep

Class-level annotations are treated as runtime uses, since libraries such as
pydantic and attrs evaluate them. Annotations of decorated functions are not:
under ``from __future__ import annotations``, a decorator that evaluates them
(``functools.singledispatch``, pydantic's ``validate_call``, FastAPI...) will
break once their imports are moved, so review the result of
``--type-checking-imports=move``. Like unused imports, ``__init__.py`` files
are left alone. The default is ``ignore``; set ``type_checking_imports`` in
``pyproject.toml`` to change it for a project.

Ignoring specific imports
-------------------------

To keep a particular import that would otherwise be removed as unused, add
the ``# tidy-imports: ignore-import`` comment pragma to that (logical) line:

.. code:: python

   import os  # tidy-imports: ignore-import

This works for both top-level and local imports, and for ``from`` style imports:

.. code:: python

   from mypackage import _setup_hooks  # tidy-imports: ignore-import

   def foo():
       import pdb  # tidy-imports: ignore-import
       ...

Marked imports from the same module are merged, and the merged statement keeps
the pragma even when it is wrapped onto several lines:

.. code:: python

   from mypackage import setup_logging  # tidy-imports: ignore-import
   from mypackage import setup_metrics  # tidy-imports: ignore-import
   from mypackage import setup_tracing  # tidy-imports: ignore-import
   from mypackage import unused_helper

becomes:

.. code:: python

   from   mypackage                import (setup_logging, setup_metrics,
                                           setup_tracing) # tidy-imports: ignore-import

All marked names will be moved into a  wrapped statement with a single
trailing pragma.

Unmarked imports from the same module are not merged with
them and are handled as usual: here the unused ``unused_helper`` is removed.

Pragmas on multi-line imports
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. note::

   Which names a pragma covers on an import that spans several lines is open for
   change, and may change in a future release. The behaviour described here is
   the current one.

A pragma can be written at the end of any physical line but will apply to the
full logical lines of imports.

**Per physical line**: the pragma covers only the names on its own line,
This is _not_ the current behavior.

.. code:: python

   from foo import (a,
                    b,  # tidy-imports: ignore-import   <- could be read as keeping only b
                    c,)

   from foo import (d,
                    e,
                    f)  # tidy-imports: ignore-import   <- could be read as keeping only f

**Per statement**: the pragma covers every name in the statement.  This is
the more typical intent when the pragma follows the closing parenthesis:

.. code:: python

   from foo import (g,
                    h,
                    i)  # tidy-imports: ignore-import   <- keeps g, h and i

The second and third examples have the same layout, so no rule can give
"only ``f``" and "all of ``g``, ``h``, ``i``" at the same time.

**Currently, the pragma applies to the whole statement**, whichever line it is
on: all of ``a``, ``b``, ``c``, all of ``d``, ``e``, ``f``, and all of ``g``,
``h``, ``i`` are kept.  More precisely:

Ignoring undefined names
------------------------

Some files use names that are injected by the runtime rather than imported,
such as ``c`` and ``get_config`` in IPython/Jupyter configuration files.
``tidy-imports`` reports those as ``undefined name 'c' and no known import for
it``.  To silence that, list the names in brackets after a
``# tidy-imports: ignore-undefined`` pragma; they are then ignored anywhere in
the file:

.. code:: python

   # tidy-imports: ignore-undefined[c,get_config]

   c.NotebookApp.port = 8888

Alternatively, put a bare pragma as a trailing comment on the line where the
name is used.  The names are then inferred from that line and treated as
defined for the whole file, so the pragma only needs to be written once, on
the first use:

.. code:: python

   c.NotebookApp.port = 8888  # tidy-imports: ignore-undefined
   c.NotebookApp.ip = "*"     # no pragma needed here

An ignored name is neither warned about nor auto-imported, even if a known
import exists for it.

Quick start: import libraries
=============================

Create a file named .pyflyby with lines such as

.. code:: python

   from mypackage.mymodule import MyClass, my_function
   import anotherpackage.anothermodule

You can put this file in your home directory or in the same directory as your
``*.py`` files.


Details: automatic imports
==========================

AUTOMATIC IMPORTS - never type "import" again!

This module allows your "known imports" to work automatically in your IPython
interactive session without having to type the 'import' statements (and also
without having to slow down your Python startup with imports you only use
occasionally).

Example::

  In [1]: re.search("[a-z]+", "....hello...").group(0)
  [PYFLYBY] import re
  Out[1]: 'hello'

  In [2]: scoreatpercentile(arange(5), 50)
  [PYFLYBY] from numpy import arange
  [PYFLYBY] from scipy.stats import scoreatpercentile
  Out[2]: 2.0

  In [3]: np.sin(arandom(5))
  [PYFLYBY] from numpy.random import random as arandom
  [PYFLYBY] import numpy as np
  Out[3]: [ 0.0282  0.0603  0.4653  0.8371  0.3347]

  In [4]: isinstance(42, Number)
  [PYFLYBY] from numbers import Number
  Out[4]: True


It just works
-------------

Tab completion works, even on modules that are not yet imported.  In the
following example, notice that numpy is imported when we need to know its
members, and only then::

  $ ipython
  In [1]: nump<TAB>
  In [1]: numpy
  In [1]: numpy.arang<TAB>
  [PYFLYBY] import numpy
  In [1]: numpy.arange


The IPython "?" magic help (pinfo/pinfo2) automatically imports symbols first
if necessary::

  $ ipython
  In [1]: arange?
  [PYFLYBY] from numpy import arange
  ... Docstring: arange([start,] stop[, step,], dtype=None) ...

Other IPython magic commands work as well::

  $ ipython
  In [1]: %timeit np.cos(pi)
  [PYFLYBY] import numpy as np
  [PYFLYBY] from numpy import pi
  100000 loops, best of 3: 2.51 us per loop

  $ echo 'print(arange(4))' > foo.py
  $ ipython
  In [1]: %run foo.py
  [PYFLYBY] from numpy import arange
  [0 1 2 3]

.. warning::

    Auto-import on ``Tab`` completion requires IPython 9.3 or newer.


Implementation details
----------------------

The automatic importing happens at parse time, before code is executed.  The
namespace never contains entries for names that are not yet imported.

This method of importing at parse time contrasts with previous implementations
of automatic importing that use proxy objects.  Those implementations using
proxy objects don't work as well, because it is impossible to make proxy
objects behave perfectly.  For example, ``instance(x, T)`` will return the wrong
answer if either x or T is a proxy object.


Details: import libraries
=========================

Pyflyby uses "import libraries" that tell how to import a given symbol.

An import library file is simply a python source file containing 'import' (or
'from ... import ...') lines.  These can be generated automatically with
``collect-imports`` and ``collect-exports``.

Known imports
-------------

Find-imports, ``tidy-imports``, and autoimport consult the database of known
imports to figure out where to get an import.  For example, if the
imports database contains::

    from numpy import arange, nan

then when you type the following in IPython::

    print(arange(10))

the autoimporter would automatically execute ``from numpy import arange``.

The database can be one file or multiple files.  This makes it easy to have
project-specific known_imports along with global and per-user defaults.

The ``PYFLYBY_PATH`` environment variable specifies which files to read.
This is a colon-separated list of filenames or directory names.  The default
is::

  PYFLYBY_PATH=/etc/pyflyby:~/.pyflyby:.../.pyflyby

If you set::

  PYFLYBY_PATH=/foo1/bar1:/foo2/bar2

then this replaces the default.

You can use a hyphen to include the default in the path.  If you set::

  PYFLYBY_PATH=/foo1/bar1:-:/foo2/bar2

then this reads ``/foo1/bar1``, then the default locations, then ``/foo2/bar2``.

In ``$PYFLYBY_PATH``, ``.../.pyflyby`` (with _three_ dots) means that all ancestor
directories are searched for a member named ".pyflyby".

For example, suppose the following files exist::

  /etc/pyflyby/stuff.py
  /u/quarl/.pyflyby/blah1.py
  /u/quarl/.pyflyby/more/blah2.py
  /proj/share/mypythonstuff/.pyflyby
  /proj/share/mypythonstuff/foo/bar/.pyflyby/baz.py
  /.pyflyby

Further, suppose:

  * ``/proj`` is on a separate file system from ``/``.
  * ``$HOME=/u/quarl``

Then ``tidy-imports /proj/share/mypythonstuff/foo/bar/quux/zot.py`` will by
default use the following::

  /etc/pyflyby/stuff.py
  /u/quarl/.pyflyby/blah1.py
  /u/quarl/.pyflyby/more/blah2.py
  /proj/share/mypythonstuff/foo/bar/.pyflyby/baz.py
  /proj/share/mypythonstuff/.pyflyby (a file)

.. note::

  * ``/.pyflyby`` is not included, because traversal stops at file system
    boundaries, and in this example, ``/proj`` is on a different file system than
    ``/``.
  * ``.pyflyby`` (in ``$HOME`` or near the target file) can be a file or a directory.
    If it is a directory, then it is recursively searched for ``*.py`` files.
  * The order usually doesn't matter, but if there are "forget" instructions
    (see below), then the order matters.  In the default ``$PYFLYBY_PATH``,
    .../.pyflyby is placed last so that per-directory configuration can
    override per-user configuration, which can override systemwide
    configuration.


Forgetting imports
------------------

Occasionally you may have reason to tell pyflyby to "forget" entries from the
database of known imports.

You can put the following in any file reachable from ``$PYFLYBY_PATH``::

  __forget_imports__ = ["from numpy import nan"]

This is useful if you want to use a set of imports maintained by someone else
except for a few particular imports.

Entries in ``$PYFLYBY_PATH`` are processed left-to-right in the order specified,
so put the files containing these at the end of your ``$PYFLYBY_PATH``.  By
default, ``tidy-imports`` and friends process ``/etc/pyflyby``, then ``~/.pyflyby``,
then the per-directory ``.pyflyby``.


Mandatory imports
-----------------

Within a certain project you may have a policy to always include certain
imports.  For example, maybe you always want to do ``from __future__ import
division`` in all files.

You can put the following in any file reachable from ``$PYFLYBY_PATH``::

  __mandatory_imports__ = ["from __future__ import division"]

To undo mandatory imports inherited from other ``.pyflyby`` files, use
``__forget_imports__`` (see above).


Canonicalize imports
--------------------

Sometimes you want every run of ``tidy-imports`` to automatically rename an import
to a new name.

You can put the following in any file reachable from ``$PYFLYBY_PATH``::

  __canonical_imports__ = {"oldmodule.oldfunction": "newmodule.newfunction"}

This is equivalent to running::

  tidy-imports --transform=oldmodule.oldfunction=newmodule.newfunction


Soapbox: avoid "star" imports
=============================

When programming in Python, a good software engineering practice is to avoid
using ``from foopackage import *`` in production code.

This style is a maintenance nightmare:

  * It becomes difficult to figure out where various symbols
    (functions/classes/etc) come from.

  * It's hard to tell what gets shadowed by what.

  * When the package changes in trivial ways, your code will be affected.
    Consider the following example: Suppose ``foopackage.py`` contains ``import
    sys``, and ``myprogram.py`` contains ``from foopackage import *; if
    some_condition: sys.exit(0)``.  If ``foopackage.py`` changes so that ``import
    sys`` is removed, ``myprogram.py`` is now broken because it's missing ``import
    sys``.

To fix such code, you can run ``tidy-imports --replace-star-imports`` to
automatically replace star imports with the specific needed imports.

By default pyflyby works out what ``foopackage`` exports by parsing its source
rather than running it, so it cannot see an ``__all__`` built at run time -- as
``numpy`` does.  For those, nothing is found and the star import is left alone.
Pass ``--exec-star-imports`` to import the module and read its real
``__all__``::

  tidy-imports --replace-star-imports --exec-star-imports myprogram.py

``--exec-star-imports`` is also useful on its own.  A star import normally
makes pyflyby give up on the rest of the file, since any undefined name might
have come from the star.  Knowing what the star supplies, it can fix the rest
and leave the star in place::

  $ cat myprogram.py
  from numpy import *
  print(mkstemp)
  print(sin)

  $ tidy-imports --exec-star-imports myprogram.py
  [PYFLYBY] myprogram.py: added 'from tempfile import mkstemp'

``sin`` is left alone because ``numpy`` exports it; ``mkstemp`` is imported
from where it actually lives.

The flag is off by default because it always executes the module, in pyflyby's
own process.  Note that the default is not a guarantee that nothing is
executed: locating ``foo.bar``'s source imports its parent package ``foo``, and
a module whose source can't be read -- an extension module, say -- is imported
outright to find out where it lives.  ``--exec-star-imports`` therefore widens
how much of your code runs, rather than being the only way it can run at all.

The same option exists for the auto-importer, where a star import otherwise
makes it give up on the rest of the code being run.  ``py`` does this by
default -- the code it is about to run would import the module anyway -- and
``py --no-exec-star-imports`` turns it off.

In IPython it is off by default; turn it on when enabling the auto-importer,
e.g. from ``ipython_config.py``::

  import pyflyby
  pyflyby.enable_auto_importer(exec_star_imports=True)

Per-Project configuration of tidy-imports
=========================================

You can configure Pyflyby on a per-repository basis by using the
``[tool.pyflyby]`` section of ``pyproject.toml`` files. Pyflyby will look in current
working directory and all it's parent until it find a ``pyproject.toml`` file from
which it will load the defaults.


Most of the long command line flags default values can be configured in this
section. Simply use the long form option name by replacing dashes ``-`` by
underscore ``_``. For long option that have the form ``--xxx`` and ``--no-xxx``, you
can assign a boolean to ``xxx``. For example::

.. code:: toml

    [tool.pyflyby]
    add_missing=true
    from_spaces=7
    remove_unused=false
    tidy_local_imports=true

To exclude files from ``tidy-imports``, add an exclusion pattern to
``tool.pyflyby.tidy-imports.exclude``:

.. code:: toml

    [tool.pyflyby.tidy-imports]
    exclude = [
        "foo.py",
        "baz/*.py"
    ]

Exclusions are assumed to be relative to the project root if a ``pyproject.toml`` exists, unless an
absolute path is specified. Consult the documentation for ``pathlib.Path.match`` for information about
valid exclusion patterns.

Emacs support
=============

* To get a ``M-x tidy-imports`` command in GNU Emacs, add to your ``~/.emacs``::

    (load "/<site-packages>/pyflyby/share/emacs/site-lisp/pyflyby.el")


- Pyflyby.el doesn't yet work with XEmacs; patches welcome.


saveframe: A utility for debugging / reproducing an issue
=========================================================

PyFlyBy provides a utility named **saveframe** which can be used to save
information for debugging / reproducing an issue.

**Usage**: If you have a piece of code or a script that is failing due an issue
originating from upstream code, and you cannot share your private code as a reproducer,
use this utility to save relevant information to a file. Share the generated file with
the upstream team, enabling them to reproduce and diagnose the issue independently.

**Information saved in the file**: This utility captures and saves *error stack frames*
to a file. It includes the values of local variables from each stack frame, as well
as metadata about each frame and the exception raised by your code.

This utility comes with 2 interfaces:

1. **A function**: For interactive usages such as IPython, Jupyter Notebook, or a
   debugger (pdb/ipdb), use **pyflyby.saveframe** function. To know how to use this
   function, checkout it's documentation:

.. code::

   In [1]: saveframe?

2. **A script**: For cli usages (like a failing script), use **pyflyby/bin/saveframe**
   script. To know how to use this script, checkout its documentation:

.. code::

   $ saveframe --help

Authorship
==========

This plugin was contributed back to the community by the `D. E. Shaw group
<https://www.deshaw.com/>`_.

.. image:: https://www.deshaw.com/assets/logos/blue_logo_417x125.png
   :target: https://www.deshaw.com
   :height: 75 px

Pyflyby is written by Karl Chen <quarl@8166.clguba.z.quarl.org>

We love contributions! Before you can contribute, please sign and submit this
`Contributor License Agreement (CLA) <https://www.deshaw.com/oss/cla>`_.
This CLA is in place to protect all users of this project.

License
=======

Pyflyby is released under a very permissive license, the MIT/X11 license; see
LICENSE.txt.


Release
=======

1. Check version number in `lib/python/pyflyby/_version.py`, maybe increase it.
2. Commit and tag if necessary, and push tags/commits.
3. Optional: Set SOURCE_DATE_EPOCH for reproducible build::

    export SOURCE_DATE_EPOCH=$(git show -s --format=%ct HEAD)

4. Build the SDIST::

    python -m build --sdist

5. Optional Repack the Sdist to make sure the ZIP only contain SOURCE_DATE_EPOCH
   date using IPython tools::

    python ~/dev/ipython/tools/retar.py dist/pyflyby-1.7.8.tar.gz
    shasum -a 256 dist/*

6. Optional, redo 4 & 5 to verify checksum is unchanged.
7. Upload using twine::

    twine upload dist/*

8. Check/update https://github.com/conda-forge/pyflyby-feedstock for new pyflyby
   release on conda-forge
