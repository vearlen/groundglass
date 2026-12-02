# CLI contract

Command: `groundglass`. Python 3.11+. All commands accept `--project DIR` (default: current directory; if `groundglass.yaml` is not there, search parent directories) and `--version`, `--help`.

| Command | Purpose |
|---|---|
| `groundglass init <dir> [--demo]` | Create a site project in `<dir>` (must not exist or be empty; otherwise exit 2 and change nothing). Creates a commented `groundglass.yaml` with the defaults from `rules.md` (title "My Photography", `menu: []`), one published, empty gallery `home` set as `home_gallery`, empty `content/pages/` and `assets/`, and a `.gitignore` with `originals/`, `.cache/`, `dist/`. `--demo` (later) adds fictional demo galleries with free-licensed images. |
| `groundglass serve [--port 8765] [--no-browser]` | Run the CMS on 127.0.0.1 only. Refuses to start if another `serve` holds `.cache/serve.lock`. |
| `groundglass build [--out dist] [--clean] [--base-url URL]` | Validate, process images (cached), render the static site. |
| `groundglass preview [--port 8766]` | Serve `dist/` locally with relative links. |
| `groundglass publish [--dry-run] [--no-check]` | `check`, `build`, then push `dist/` to the configured branch. `--dry-run` stops before pushing and prints what would be pushed and the size. |
| `groundglass check [--strict] [--json]` | Validate content and originals. Prints errors and warnings. `--strict` treats warnings as errors. `--json` prints machine-readable output. |
| `groundglass import <gallery-slug> <dir>` | Copy all JPEG files from `<dir>` (not recursive) into the gallery's originals folder and add them to the gallery. Skips non-JPEG files and exact duplicates already in that gallery; reports both. |

## Output conventions

- Normal output to stdout; errors and warnings to stderr.
- Each message names the file and the field: `content/galleries/harbour/gallery.yaml: photos[2].file: file not found`. Format: `<file>: <field>: <message>`; the field is omitted when it does not apply. Files are paths relative to the project root, with `/` separators. Fields use dots and `[index]`, for example `menu[1].slug`, `theme.colors.background`.
- `check`: issues go to stderr as `ERROR: <issue>` or `WARNING: <issue>`; a summary line (`N errors, M warnings`) goes to stdout. With `--json`, stdout contains only a JSON list of `{"level", "file", "field", "message"}` objects.
- Unknown YAML keys are reported with the message `unknown key` and the key as the field.
- Progress lines for long steps (image processing): `[3/120] <file> -> 4 sizes`.
- `build` and `publish` end with a size summary of `dist/` and a warning above 800 MB.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Success (warnings allowed unless `--strict`) |
| 1 | Validation errors found (`check`, or `build`/`publish` that ran a check) |
| 2 | Usage or configuration error (bad arguments, no project found, unreadable config) |
| 3 | Build failure (image processing or rendering error) |
| 4 | Publish failure (git error, missing credentials, push rejected) |

## Publish behavior

- Uses the system `git` and the user's existing credentials. The tool never stores tokens.
- Builds `dist/` locally (originals are local only), then pushes it as the configured branch (default `gh-pages`) through a temporary worktree. Force-push of the generated branch is allowed.
- Never pushes anything from `originals/`.
