savefile
========

Make copies of input files with ``-bak_{username}_{timestamp}`` at the end of
the file stem (e.g. before suffix), in the same directory.

Usage
-----

```text
Usage: savefile [OPTIONS] [PATHS]...

  Make a backup copy of the path(s) provided as argument.

  Every path is copied on the same directory, with the user name and timestamp
  between the file stem and suffix.

  If a path is provided multiple times, it will only be processed one time.

  Attention: path ending with . (including . and ..) are not supported.

Options:
  --version  Show the version and exit.
  --help     Show this message and exit.
```

Installation
------------

Simply install the wheel.

We recommend installing it using `uv`. For example:

```zsh
uv tool install savefile-...-py3-none-any.whl
```

It you don't have python and uv installed, distributions are also providing
standalone binaries. Chose the one that fits your system, download it, and
eventually rename it as `savefile`.

> [!IMPORTANT]
> On windows, the standalone executable *cannot* be copied on a network drive.

> [!NOTE]
> Those binaries are showing python version in their name. It is the
> embedded version; the choice has no operational impact and it indepentend
> of potentially installed python interpreters on the hosting computer.

Python and OS compatibility
---------------------------

It is developed to be supported by python 3.14, while newer python version
shall be compatible.

The code is linted and tested on MacOS, Linux and Windows. Anyway, file mode
based tests are skipped on Windows.

Risks
-----

The following risks have been identified and are considered to be acceptable.
Hence, they won't be mitigated:

- Concurence when tool is invoked multiple times within the same second on the
  same file: existence of backup path is checked before starting, but race
  conditions are not checked (e.g. when the first script has not yet
  created his target path). See also description of #13 in section 1.1.0 of
  ``CHANGELOG.md``

License
-------

Released under the BSD 3-clauses license. See ``LICENSE.md``.

Author
------

Michaël Hooreman
