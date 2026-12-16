Change log
==========

1.5.1
-----

- **#39**: Added unit test for argument deduplication
- **#40**: Implemented CI/CD using github actions
- **#41**: Dependencies upgraded
- **#42**: Static code review after linter upgrade
- **#43**: Experience-based identification on minimal python version: 3.14
- **#44**: Testing with `test./a.txt` failed on Windows; fixed the test case
- **#46**: Creation of release files and CI report within a ZIP archive by CI
- **#47**: Script to build standalone binaries moved to scripts directory,
           which contains every script needed by CI
- **#48**: Fixed warning during CI because of outdated dependency

1.5.0
-----

- **#35**: Added test to ensure that already existing targets are not modified.
- **#36**: Fixed some inconsistencies in the documentation.

1.4.0
-----

- **#31**: Rejection of argument "." (was crashing)
- **#32**: Removed color of report (increased readability)
- **#33**: Documentation about forbidden files ending with "."

1.3.0
-----

- Existing files checks now raises consistent exception, and are not diving
  into symlinks (marked as "code review" in commit messages).
- Exit code more consistent, using a public enum, considering also click exit code.
  It has as side effect that processing failure has moved from status 10 to 3.
- **#6**: Improved unit tests coverage.
- **#27**: Accepted risks now documented in the `README.md`.
- **#28**: If a copy fails and the target has been created by the copy, it is
  deleted.
- **#29**: Changelog now up-to-date.

1.2.0
-----

- **#24**: Started unit testing.
- **#25**: Static code analysis activated for unit testing.
- **#26**: Package is now marked as typed.

1.1.1
-----

- <del>**#23**: Renamed the generated standalone binary</del>
  (planned but cancelled for consistency).

1.1.0
-----

- Creation of executable binary with embedded python and dependencies.
  This is provided, out of `uv` by a dedicated script at project root.
- **#8**: Empty directories are now copied.
- **#10**: Report shown at the end of exection.
- **#13**: Limited mechanism to prevent duplicate names on the same timestamp;
  this is anyway still sensitive to race conditions, which are documented as a
  risk in the README.
- **#14**: Not diving anymore into the symbolic links
- **#15**: Applicable files metadata now preserved in the copy
- **#17**: Timestamp now computed when starting processing one argument
- **#18**: Refactoring for usage of python 3.14's `pathlib.Path.copy`
- **#19**: Documentation update
- **#20**: Logger in a dedicated package for isolated configuration
- **#21**: Arguments order kept during processing

1.0.0
-----

- Upgraded UV version.
- **#11**: distributable binary avail (tested on macos)

0.2.0
-----

- **#1**: Fix of a recursion error in directories copy
- **#2**: Copy timestamp suffix is now correct
- **#3**: Deduplicated files now sorted correctly
- **#4**: Populated readme
- **#5**: Exit status is now 10 when a file processing error was encountered

0.1.0
-----

Initial release
