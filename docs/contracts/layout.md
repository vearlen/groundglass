# Layout contract

## Site project (the user's folder and git repo)

```
my-site/
  groundglass.yaml
  content/
    galleries/<slug>/gallery.yaml
    pages/about.yaml
    pages/links.yaml
    pages/contact.yaml
  assets/                  committed: favicon, logo, about picture
  originals/<folder>/*.jpg gitignored: local copies of uploaded photos
  .cache/                  gitignored
    images/<photo-id>-<width>.jpg     processed image cache
    preview/                          preview build
    serve.lock                        one `serve` per project
  dist/                    gitignored on main; pushed to the gh-pages branch
  .gitignore               created by `init`: originals/, .cache/, dist/
```

- `<slug>` directory name always equals the `slug` field in that `gallery.yaml`. Renaming a slug renames the directory (atomic move) and updates `groundglass.yaml` menu references in the same operation.
- `<folder>` (under `originals_dir`) is fixed at gallery creation and never renamed. It starts as the slug at creation time.
- Pages files are optional. A page referenced in `menu` without a file is a validation error.
- `originals/` is never published and never committed. The README tells users to back it up separately.

## Tool repository

```
src/groundglass/
  cli.py  config.py  models.py  storage.py  slugs.py
  images.py  build.py  publish.py
  cms/        app.py  routes/  templates/  static/
  themes/default/   templates/  static/ (css, js, fonts, icons)
tests/
docs/contracts/
examples/demo-site/
.github/copilot-instructions.md
pyproject.toml  LICENSE  README.md
```

## Output (`dist/`)

```
dist/
  index.html                      home gallery
  <gallery-slug>/index.html       one per published gallery (including the home gallery's own slug URL)
  about/index.html                only if the page is in the menu
  links/index.html
  contact/index.html
  img/<photo-id>-<width>.jpg      all processed photos, flat
  assets/                         theme css, js, fonts, icons, favicon, logo, about picture variants
  sitemap.xml
  robots.txt
  .nojekyll
  CNAME                           only if deploy.cname is set
```

Nothing from `originals/` is ever copied into `dist/`.

## Routes (public site)

| Route | Content |
|---|---|
| `/` | home gallery in its configured `view` |
| `/<slug>/` | gallery; photo deep link by plain numeric hash: `/<slug>/#3` |
| `/about/`, `/links/`, `/contact/` | fixed pages |

All links are base-URL aware (`deploy.base_url`), so the site works at `user.github.io/repo/`.

## Image naming

- Photo id: first 12 hex characters of the SHA-256 of the file content, computed once at import and stored in `gallery.yaml`. It is never recomputed.
- Output file: `<photo-id>-<width>.jpg`, where width is the output's longest edge in pixels.
- A photo imported into two galleries has the same id and is processed once; each gallery has its own file copy under its own `<folder>` and its own title, caption, alt.

## YAML handling

- UTF-8, LF line endings, two-space indentation. Sequence items are indented two spaces under their parent key (`  - item`), matching the examples.
- `null` is written as `null` (not as an empty value). Accented letters and typographic quotes are written as is, not escaped.
- Written with ruamel.yaml so comments, key order, quoting, and flow-style maps survive. Loading a file and saving it without changes must leave it byte-identical.
- Writes are atomic (temp file in the same directory, then rename) and guarded by an mtime check: if the file changed on disk after it was read, reload instead of overwriting.
