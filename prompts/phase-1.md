Read .github/copilot-instructions.md, PLAN.md section 12 (Phase 1), and every file in docs/contracts/
(rules.md, layout.md and cli.md changed since Phase 0).

Step 0 (own commit): fix the ruff setup. Do not exclude tests from ruff. Set line-length = 100 in
[tool.ruff], run `ruff format .` and `ruff check --fix .`. Changes to files in tests/ must be
formatting only. `pytest -q` must give the same result as before.

Step 1: implement Phase 1 so the new tests pass: tests/test_phase1_slugs.py,
tests/test_phase1_storage.py, tests/test_phase1_project.py, tests/test_phase1_cli.py.

Public API the tests require:
- groundglass.slugs: slugify(title) -> str; unique_slug(title, existing) -> str
- groundglass.storage: ConflictError; load_document(path) -> Document with .path, .data,
  .mtime_ns, .reload(), .save()
- groundglass.models: strict pydantic models for the config, galleries, photos, and the three
  pages (unknown keys are errors)
- groundglass.config: Issue(level, file, field, message) with str() = "file: field: message";
  ProjectError(.issues); ProjectNotFoundError; Project(root, config, galleries, pages);
  find_project_root(start); check_project(root) -> list[Issue] (never raises, includes warnings);
  load_project(root) -> Project (raises ProjectError if there are errors)
- groundglass.cli: implement `init` and `check` as described in docs/contracts/cli.md.
  The other commands stay stubs.

Rules
- Do not change the tests. If a test looks wrong, stop and explain before touching it.
- Keep the Phase 0 tests and tests/contract_checker.py; they act as an independent check.
- Only allowlisted dependencies (pydantic, ruamel.yaml, python-slugify, typer).
- Error messages must contain the wording the tests expect and name file and field.

Implementation hints
- ruamel.yaml: yaml.indent(mapping=2, sequence=4, offset=2); allow_unicode; a representer so None
  is written as `null`; load and dump with newline="\n". An unmodified file must round-trip
  byte-identically.
- Atomic save: temp file in the same directory, then os.replace (tests monkeypatch os.replace);
  remove the temp file on failure; refresh mtime_ns after saving.
- Convert pydantic errors to Issues: type "extra_forbidden" becomes message "unknown key" with the
  key as the field; strip "Value error, " prefixes; drop discriminator tags from error locations;
  format locations like menu[1].slug.
- check_project: YAML syntax errors report the line number; skip cross-reference checks for items
  that failed model validation; unpublished galleries are not checked for missing originals.

Done when: pytest is all green, `ruff check .` and `ruff format --check .` are green, and you have
listed what you changed and any open questions. Then stop.
