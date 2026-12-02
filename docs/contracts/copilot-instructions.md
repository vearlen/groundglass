# Instructions for GitHub Copilot: groundglass

groundglass is a local-first CMS for photographers. The user edits galleries in a local web UI; the tool generates a static website and publishes it to GitHub Pages. Original photos never leave the machine; only resized JPEGs are published. Open source (MIT).

## Source of truth (read before coding)
- `PLAN.md`: scope, stack, data model, public-site spec, phases with acceptance criteria.
- `docs/contracts/`: formats, folder layout, CLI behavior, validation rules, example site. If PLAN.md, the code, and a contract disagree, stop and ask. Changing a contract means changing the contract file, its examples, and its tests in the same commit.
- `docs/design/*.jpg|png`: screenshots of the reference site for the public theme (visual reference only).

## Do not read or copy
- `manual/` and `docs/spec/source/` contain third-party copyrighted material. Do not open them unless the user asks. Never copy their text or screenshots into code, docs, tests, or commit messages.
- Do not put personal photos, names, emails, paths, or tokens anywhere in the repository. Examples and fixtures must be fictional or generated.

## How to work
- Work on one phase at a time, only the phase the user names. Phase acceptance criteria are in PLAN.md section 12; make the matching tests pass.
- Write or update tests first. Finish with: tests and `ruff` green, a short summary of changes, and a list of open questions. Then stop.
- Small commits, imperative mood, one logical change each.
- Do not build anything from PLAN.md "Non-goals", "Later", or "Out". If a requirement is unclear, ask instead of guessing.
- Ask before adding a dependency. Allowed ones are in PLAN.md section 3 (a test enforces this).

## Commands
```
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
ruff check .
ruff format --check .
```

## Code rules
- Python 3.11+, `src/groundglass/` layout, type hints everywhere, small modules, no global state.
- Validate all external data (YAML, uploads, HTTP input) with pydantic models. Unknown YAML keys are errors.
- YAML: ruamel.yaml (keep comments and key order), UTF-8, atomic writes (temp file then rename) with the mtime guard from `docs/contracts/layout.md`.
- Paths: resolve and verify that every file path stays inside its expected root (no `..`, no absolute paths from user input).
- Images: JPEG only, verified by content; apply EXIF orientation, convert to sRGB, strip all metadata (GPS always), never upscale, cache by content hash plus settings.
- Originals are never copied into `dist/` and never committed.
- No third-party requests from the CMS or the public site: vendor fonts, scripts, and icons locally. No analytics or tracking.
- Public site: works without JavaScript for the grid view; vanilla JS only; base-URL-aware links; accessible (labels, focus, reduced motion).

## Security rules for the local CMS
- Bind to 127.0.0.1 only. Check the Host header. Check Origin and a CSRF token on every request that changes data.
- Files are deleted only through the delete flow (two confirmations, moved to the system trash).
- Never overwrite a file that changed on disk after it was read.

## Style
- Plain, factual docs and commit messages. English. No emoji.
- Error messages name the file and field and say how to fix the problem.
