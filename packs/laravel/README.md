# Laravel pack

Adds `laravel-feature` and `safe-migration`. Read this while adapting. It is not
copied into the project.

## Read before running any test

`phpunit.xml` decides which database tests use. `RefreshDatabase` rebuilds that
database from scratch. If `phpunit.xml` names a database someone uses, one new test
with that trait destroys its data. Check `DB_CONNECTION`, `DB_DATABASE`, `.env.testing`
and `tests/TestCase.php`. A cached config (`bootstrap/cache/config.php`) overrides
`phpunit.xml`.

- **Tests use a disposable database:** make `TestCase` refuse to start on any other one.
- **They do not:** record `safe-tests` as `blocked`, write the hazard in
  `docs/ai/gotchas.md`, and tell the user first.

## Starting points for harness.toml

Paths are for an application at the repository root. For one in a subfolder such as
`web/`, set `cwd = "web"` on the check and put `web/` in front of the patterns in
`source` and `files`. Leave the `[[guard]]` patterns as they are: they match what is
typed on the command line.

```toml
source = ["app/**/*.php", "routes/**/*.php", "database/**/*.php"]

[[check]]
name = "php style"
files = ["**/*.php", "!**/*.blade.php"]
run = "php vendor/bin/pint --test {files}"
fix = "php vendor/bin/pint {files}"
needs = "vendor/bin/pint"
setup = "composer install"

[[guard]]
name = "whole test suite"
block = ["artisan test", "composer test", "composer run test", "phpunit", "pest"]
unless = ["--filter", "--group", "--list-tests", "--help", "-h", "**/*.php", "**/tests/*/*"]
message = "this runs the whole suite. Name the test files or use --filter."
```

Pint checks style only. Look for tests or static analysis that should also be a
check. Add the guard only if the whole suite is slow or unsafe here.
