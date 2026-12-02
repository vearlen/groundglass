# Instructions for GitHub Copilot: groundglass

groundglass is a local-first CMS for photographers.

## Source of truth

- Read `PLAN.md` before changing scope.
- Treat `docs/contracts/` as the source of truth for formats and behavior.
- If a plan, contract, and implementation disagree, stop and ask rather than guessing.
- Keep `docs/design/` as visual reference only; do not copy personal content into code or fixtures.

## Working rules

- Work one phase at a time, using only the acceptance criteria in `PLAN.md` section 12.
- Run tests and both Ruff checks at the end of each phase.
- Python 3.11+, type hints everywhere, Pydantic v2 for external data, and small modules.
- No dependencies beyond `PLAN.md` section 3 without approval.
- Never overwrite changed user content without the mtime guard.
- Never publish files from `originals/`.
- Keep the public site free of third-party network requests.
