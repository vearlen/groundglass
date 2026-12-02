# Contracts

These files freeze the formats and behaviors that everything else depends on. They are cheap to change now and expensive to change after code exists.

Files
- `layout.md`: folder layouts, `dist/` layout, routes, image and cache naming.
- `cli.md`: commands, options, outputs, exit codes.
- `rules.md`: field rules, enums, limits, errors versus warnings.
- `examples/site/`: a complete example site project. It must validate without errors (originals and the images under `assets/` are not included; tests generate tiny placeholder files for every referenced path).

Rules
1. The contracts are the source of truth. If PLAN_v2.md, the code, and a contract disagree, stop and ask the owner.
2. Changing a contract means changing, in one commit: the contract file, the examples, and the tests.
3. A change that makes existing user content invalid increases `schema_version` and needs a migration.
4. Examples contain no personal data, photos, or paths. Everything in `examples/` is fictional.
5. Phase 1 test: every file in `examples/site/` loads and validates against the pydantic models. Negative tests cover each rule in `rules.md` that is marked ERROR.
