# groundglass - Build Plan v2

A local-first CMS for photographers. It runs on the user's machine, manages galleries and photos, and generates a static website that is published to GitHub Pages. Original images never leave the local machine; only resized JPEG versions are published.

Status: v2.1 replaces PLAN.md. It folds in the manual analysis (SPEC.md, PLAN_DELTA.md), the owner's answers to the open questions, the four desktop screenshots and three mobile screenshots of the reference site in `docs/design/`, and the owner's confirmations of the planner's assumptions (section 13).

Labels: [ASSUMPTION] = decided by the planner, owner has not confirmed. [GUESS] = estimated, verify. Items under "Assumptions to confirm" (section 13) may change.

## 1. Goals and non-goals

Goals
- Local web UI for galleries, photos, ordering, and a few fixed pages.
- Static site output; no server needed in production.
- One-command publish to GitHub Pages.
- No accounts, no paid services, no database.
- Open source (MIT); public theme separated from CMS code.

Non-goals (do not build)
- Accounts, passwords, payments, subscriptions, roles, multi-user.
- Plugins, custom content types, user-defined schemas, theme marketplace, custom CSS upload.
- Multi-language public site or CMS UI translations. English UI; content may be in any language (UTF-8).
- Blog, comments, video hosting/embeds, private galleries, downloads, print/purchase widgets.
- Analytics, tracking, cookie banners, SEO tooling, social feed integrations.
- Custom domain/DNS tooling (only an optional CNAME field).
- Share button and language switch (visible on the reference site, not needed).
- Section hierarchy (nested menus): post-MVP.

## 2. Decisions log (from SPEC answers)

| Topic | Decision |
|---|---|
| Home page | The home page is a normal gallery chosen in settings (`home_gallery`). Its view is set by the admin: slideshow or grid. Admin dashboard shows galleries as a grid of cards. |
| Navigation | Flat ordered menu: galleries, fixed pages (About, Links, Contact), optional external links. No hierarchy in MVP. |
| Layout | One fixed layout in MVP (see section 6). |
| Theme controls | Typography (font choice) and colors only. |
| Input images | JPEG only (`.jpg`, `.jpeg`). No size limit locally. |
| Output images | JPEG only. Longest edge max 2500 px, reduce only (never upscale). |
| Cover | A pointer to a photo in `gallery.yaml` (no separate file, no crop). Default: first photo. [ASSUMPTION: used for the dashboard card and the share image only, since the public layout shows no covers.] |
| Delete photo | Removes the photo from the gallery and deletes the stored file from disk, after two confirmations. Confirmed: the file is moved to the system trash. |
| Bulk edit | Post-MVP (keywords, captions, visibility). Schema fields exist from day one. |
| About | Fixed page: text plus one optional picture. `bio` and About are the same thing. |
| Favicon, logo | MVP. |
| Social/other links | MVP, as a fixed Links page. Confirmed: also shown as an icon row under the menu, as on the reference site. |
| External menu links | Confirmed: menu items that open another site in a new tab, shown with an arrow ("Wienerleben"). |
| Mobile layout | Confirmed from screenshots: sidebar becomes a top bar with a hamburger menu; the menu is a full-screen overlay sliding in from the left; gallery photos are stacked vertically. See section 6. |
| Project name | groundglass: GitHub repository, Python package, CLI command, config file `groundglass.yaml`, footer credit. |
| SEO fields | Not in MVP. Basic meta tags are generated from existing fields. |
| Save behavior | [ASSUMPTION, see section 13] Auto-save: every edit is written to YAML immediately (atomic write), with a "Saved" indicator. No Save/Cancel buttons. |
| Photo formats | JPEG only. No WebP/AVIF/HEIC in MVP. |

## 3. Stack

| Concern | Choice |
|---|---|
| Language | Python 3.11+ |
| CMS backend | FastAPI + Uvicorn, python-multipart for uploads |
| CMS frontend | Jinja2 templates + HTMX + vanilla JS + SortableJS. All JS vendored locally (no CDN, no build step, no Node). |
| Images | Pillow (JPEG, ICC conversion to sRGB via ImageCms) |
| Generator | Own small static generator in Python using Jinja2 |
| Markdown | markdown-it-py with raw HTML disabled |
| Data | YAML via ruamel.yaml; validation via pydantic v2 |
| Slugs | python-slugify (turns accented Latin letters into plain ASCII for URLs) |
| Delete | send2trash (move to system trash instead of unlinking) |
| CLI | Typer |
| Quality | pytest, httpx (API tests), ruff. Optional Playwright smoke test for the public site. |
| Deploy | System `git`; push built `dist/` to `gh-pages` branch |

New dependencies require approval.

## 4. Architecture

Two separate things:
1. The tool (this repo): Python package `groundglass`, CLI, CMS app, generator, default theme.
2. A site project (the user's own folder and git repo), created by `groundglass init my-site`.

```
my-site/
  groundglass.yaml
  content/
    galleries/<slug>/gallery.yaml
    pages/about.yaml  links.yaml  contact.yaml
  assets/                 # committed: favicon, logo, about picture
  originals/<folder>/     # gitignored: local copies of uploaded photos
  .cache/                 # gitignored: processed images, preview build
  dist/                   # gitignored on main; pushed to gh-pages
```

Tool repo:
```
src/groundglass/
  cli.py  config.py  models.py  storage.py  slugs.py
  images.py  build.py  publish.py
  cms/ app.py routes/ templates/ static/
  themes/default/ templates/ static/ (css, js, fonts, icons)
tests/  docs/contracts/  examples/demo-site/  LICENSE  README.md
```

Rules
- `originals/` is outside git. Originals are not backed up by this tool: the owner must back them up separately. State this in the README.
- Upload copies the file into `originals/<folder>/`. The user's source file elsewhere is never touched.
- The CMS server binds to 127.0.0.1 only, checks the Host header, and validates Origin plus a CSRF token on every mutating request (the app can delete files, and any web page can try to call localhost).
- Only one `groundglass serve` per project (lock file).

## 5. Data model

`groundglass.yaml`
```yaml
schema_version: 1
title: string                      # required
tagline: string                    # optional; used as default meta description
copyright: string                  # footer, left side
favicon: assets/favicon.png        # optional (png, ico, svg)
logo: assets/logo.png              # optional; shown in the sidebar instead of the title text [ASSUMPTION]
home_gallery: <gallery slug>       # required
menu:                              # ordered; this is the only place that defines menu order
  - {type: gallery, slug: two-by-two}
  - {type: gallery, slug: estonian-bus-stops}
  - {type: page, page: about}      # about | links | contact
  - {type: link, label: "Wienerleben", url: "https://example.org"}   # opens in new tab, shown with an arrow
theme:
  name: default
  font: roboto                     # one of a curated list of self-hosted open fonts
  colors: {background: "#474747", text: "#f5f5f5", accent: "#ffffff"}
slideshow:
  autoplay_seconds: 4
footer:
  show_credit: true                # "Made with groundglass" link
publish:
  strict: false                    # true: missing alt text blocks publishing
originals_dir: ./originals
image:
  sizes: [400, 800, 1600, 2500]    # longest edge; sizes above the original are skipped
  quality: 82
  max_edge: 2500
deploy:
  repo: <git remote URL>
  branch: gh-pages
  base_url: /repo-name/            # or "/" with a custom domain
  cname: optional
```
Notes
- A gallery in `menu` is listed in navigation. A published gallery not in `menu` is reachable by URL but unlisted. The home gallery is normally not in `menu` (as on the reference site).
- New galleries are appended to `menu` automatically.

`content/galleries/<slug>/gallery.yaml`
```yaml
slug: estonian-bus-stops           # URL; editable
folder: estonian-bus-stops         # directory under originals_dir; fixed at creation, never renamed
title: Estonian bus stops
description: |                     # markdown, optional
published: true
view: slideshow                    # slideshow | grid (initial view)
cover: <photo id>                  # optional; default first photo
photos:
  - id: a1b2c3d4e5f6               # assigned at import, stored, never recomputed
    file: estonian-bus-stops/IMG_0042.jpg   # relative to originals_dir
    width: 4000                    # stored at import
    height: 3000
    title: ""
    caption: ""
    alt: ""
    hidden: false                  # post-MVP UI
    keywords: []                   # post-MVP UI
```
Photo order is the list order.

Fixed pages
- `about.yaml`: `title`, `body` (markdown), `image` (path in `assets/`, optional), `image_alt`.
- `links.yaml`: `title`, `intro` (optional), `items: [{label, url, network?, in_sidebar: bool}]`. `network` is one of a small fixed set (instagram, flickr, facebook, youtube, vimeo, behance, linkedin, mastodon, x, 500px) and selects an icon. Items with `in_sidebar: true` and a network appear as the icon row under the menu.
- `contact.yaml`: `title`, `body` (markdown), `email` (rendered as a mailto link; no form, since the site is static).

Validation: pydantic, unknown keys rejected, `schema_version` checked, migration hook stubbed.

## 6. Public site (default theme), from the screenshots

Screenshots in `docs/design/` (keep out of the public repo; they contain personal photos):
Desktop: `mainpage.jpg` (home, slideshow), `mainpage_gallery.jpg` (home, grid), `gallery_slideshow.jpg`, `gallery_thumbnails.jpg`. Mobile (iPhone, 390 px wide at 3x): rename the three files to `mobile_home.png` (stacked photos), `mobile_gallery.png` (gallery "Team" with title and info icon), `mobile_menu.png` (menu overlay). Sizes and colors below are estimates by eye [GUESS]; measure from the screenshots.

Layout (desktop)
```
+------------------+----------------------------------------------+
| Site title/logo  | [Gallery title]   (grid view, non-home only) |
|                  | [Description panel] (grid view, if present)  |
| Gallery A        | [ justified thumbnail rows ................ ] |
| Gallery B (bold) | [ ................................ ]          |
| Link name ->     |                                              |
| [icon] [icon]    |                                              |
|                  |                                              |
| [grid] 1 of 21 < > |>  (slideshow controls, bottom-left)        |
| copyright text                 Made with groundglass (optional) |
+------------------+----------------------------------------------+
```

Global
- Fixed left sidebar (about 270 px): site title (two-line wrap allowed) or logo, vertical text menu, then the social icon row. Title links to home.
- Dark gray background (about #474747), light text. Active menu item is white and slightly bolder; inactive items are light gray. External links show a small arrow.
- Sans-serif font (the reference looks like Roboto). Default: Roboto, self-hosted as Latin and Latin-extended subsets only (no Cyrillic), which keeps font files small. No third-party font or script requests.
- Footer: left = `copyright`; right = "Made with groundglass" link, can be disabled in settings. No cookie banner (no tracking).

Gallery page, slideshow view
- One large photo fitted (contain) into the main area, top-aligned with about 25 px margins; no title or description shown.
- Controls bottom-left: grid icon (switch to thumbnails), counter "N of M", previous, play/pause (autoplay), next. An info icon ("i") appears only when the current photo has a title or caption; it toggles showing them.
- Keyboard: left/right arrows, Space (play/pause), Esc (back to grid), "i" toggles info. Touch: swipe. Preload the next image.
- Deep link to a photo: `/<slug>/#3` (plain numeric hash).

Gallery page, grid view
- Title as H1, then the description (markdown) in a lighter translucent panel (about rgba(255,255,255,0.25)), then thumbnails.
- Thumbnails: justified rows (equal height per row, widths follow aspect ratio, about 10 px gaps, target row height about 230 px); the last row is left-aligned and not stretched. Use stored width/height so there is no layout shift. A CSS-only flexbox technique (flex-grow proportional to aspect ratio) works [GUESS]; JavaScript is optional.
- Bottom-left: a play icon starts the slideshow. Clicking a thumbnail opens the slideshow at that photo [GUESS, standard behavior].
- No borders are added by the theme (the white frames in `gallery_thumbnails.jpg` are part of the photos).

Home page
- Renders `home_gallery` in its configured `view`. [ASSUMPTION] The home gallery does not show a title; it shows the description panel only if the description is non-empty (`mainpage_gallery.jpg` shows neither).

Other pages
- About: title, text, one optional picture. Links: title, intro, list of links. Contact: title, text, mailto link. Same sidebar and footer.
- Routes: `/`, `/<slug>/`, `/about/`, `/links/`, `/contact/`.

Mobile layout (from the three mobile screenshots; breakpoint about 800 px [GUESS])
- Header bar: site title (single line) on the left, hamburger icon on the right. The header scrolls with the page (sticky behavior unknown; default: not sticky). No sidebar.
- Home page: the home gallery's photos are stacked vertically, full width, edge to edge, with about 20 px vertical gaps [GUESS]. The `view` setting (slideshow/grid) is ignored on mobile. No slideshow controls, counter, or thumbnails.
- Gallery page: the gallery title is centered below the header in large text. If the gallery has a description, a circled "i" button is centered under the title and toggles the description panel (on mobile the "i" refers to the gallery description; on desktop in slideshow view it refers to the current photo). Then the photos, stacked full width.
- Photo captions on mobile are not visible in the screenshots. [ASSUMPTION] If a photo has a title or caption, show it as small text under the photo.
- Menu overlay: tapping the hamburger slides a full-screen panel in from the left. Lighter gray background than the page. Top row: close (X) button on the right, separated from the list by a thin white line. Menu items are uppercase, light text, generous spacing (about 32 px per row), the external link keeps its arrow, the social icon row follows the list. Selecting an item loads that page. Esc or the X closes it; focus moves into the panel and back; page scroll is locked while open; respect `prefers-reduced-motion` (no slide animation).
- The language label ("RUS") and share button visible on the reference site are not built.
- Images: `sizes="100vw"` so a 390 px phone at 3x picks the 1600 px file; lazy-load all but the first photo; width/height set to avoid layout shift. No horizontal scrolling.

Images in HTML
- `<img>` with `srcset`/`sizes`, explicit width/height, `loading="lazy"` (not for the first visible photo), meaningful alt (fallback when alt is empty: photo title, else "<gallery title>, photo N").

Technical
- Works without JavaScript for the grid view (thumbnails link to the large JPEG). The slideshow needs JavaScript (vanilla, under about 10 KB).
- Base-URL-aware links so it works at `user.github.io/repo/`.
- Generates `sitemap.xml`, `robots.txt`, `<title>` and meta description (gallery description, else tagline), canonical link, OpenGraph tags with the cover (or first photo) as image. `.nojekyll` added.
- Accessible: labelled buttons, visible focus, `prefers-reduced-motion` respected (no fade, no autoplay animation), sufficient contrast.
- Theme settings map to CSS variables (font, background, text, accent).

## 7. Image pipeline

- Input: `.jpg`/`.jpeg` only; verify by content (not only extension); reject anything else with a clear message.
- Apply EXIF orientation first. Convert other color profiles (AdobeRGB, ProPhoto, CMYK) to sRGB. Strip all metadata, GPS always.
- Output per photo: each size in `image.sizes` that is <= the original's longest edge, plus the original-size copy if it is smaller than the largest target; cap at `max_edge`; never upscale. Progressive JPEG, quality from config, Lanczos resampling.
- Filenames: `<photo-id>-<width>.jpg`.
- Cache key: file content hash + settings; unchanged photos are skipped.
- Parallelize with `concurrent.futures.ProcessPoolExecutor`.
- Originals are never copied to `dist/` (test).
- Size budget: warn when `dist/` exceeds about 800 MB. Estimate [GUESS]: about 2-2.5 MB per photo for four sizes, so roughly 300 photos reach 600-750 MB. GitHub Pages has a soft limit of about 1 GB. If needed, lower `max_edge` or drop the 1600 size.
- CMS thumbnails come from the cached 400 px size.

## 8. CMS UI (local)

`groundglass serve` starts the app on 127.0.0.1 and opens the browser. Auto-save everywhere: debounced field edits, immediate reorder, "Saved" indicator. YAML writes are atomic (temp file + rename) and guarded by an mtime check: if a file changed on disk since it was read, the CMS reloads it instead of overwriting.

Screens
1. Dashboard: grid of cards. The home gallery is pinned first with a "Home" badge. Then the menu items in order (galleries with cover thumbnail, title, photo count, published badge; fixed pages; external links). Drag to reorder (writes `menu`), plus a keyboard "move" control. Buttons: New gallery, Add page, Add external link, Settings, Preview, Build, Publish.
2. Gallery editor: drop zone and file picker (queue with name, size, progress; non-JPEG files rejected before upload), thumbnail grid with drag-to-reorder and keyboard move, inline title/caption/alt, set cover, delete, fields for title, slug (auto-transliterated, editable), description (markdown), published toggle, view (slideshow/grid), "set as home" action.
3. Delete flow: step 1 "Remove from gallery?" step 2 "Also delete the stored file <name> from disk? It will be moved to the system trash." Both must be confirmed.
4. Site settings: title, tagline, copyright, favicon, logo, home gallery, slideshow autoplay seconds, footer credit toggle, image settings, deploy settings.
5. Appearance: font (curated list) and the three colors, live-previewed.
6. Pages: About (text + picture), Links (list with network and sidebar flag), Contact (text + email).
7. Preview: builds into `.cache/preview` and serves it; rebuilds automatically after edits (debounced) and via a Refresh button; links are relative (base URL ignored).
8. Build/publish panel: streamed progress, validation errors and warnings, size status, resulting URL.

Warnings (publish allowed): missing alt text (default: warning, not blocking; `publish.strict: true` makes it blocking), no cover, unpublished home gallery, published gallery not in menu, empty About/Links/Contact referenced in menu, `dist/` size.
Errors (publish blocked): home gallery missing or unpublished, broken menu reference, missing original file for a published photo, duplicate slugs.

## 9. CLI

```
groundglass init <dir>                 scaffold a site project
groundglass serve                      run the CMS locally
groundglass build                      generate dist/
groundglass preview                    serve dist/ locally
groundglass publish                    check + build + push dist/ to gh-pages
groundglass check                      validate content and originals
groundglass import <gallery> <dir>     add all JPEGs from a folder to a gallery (copies files)
```

## 10. Publish flow

1. `groundglass check`.
2. Build to `dist/`.
3. Push `dist/` as the `gh-pages` branch using the system `git` (temporary worktree; force-push of the generated branch is acceptable). No tokens are stored by the tool; the user's git credentials are used.
4. Optional `CNAME`, always `.nojekyll`.
5. Print the URL and the size summary.

The build must run locally because originals are local only. Do not use GitHub Actions to build.

## 11. Scope and priorities

| Priority | Items |
|---|---|
| Must (MVP) | Site settings; galleries; JPEG upload; reorder; title/caption/alt; cover pointer; publish toggle; home gallery with slideshow or grid; menu ordering; About, Links, Contact pages; favicon, logo; font and color settings; image pipeline; static build; preview; publish; two-step delete |
| Should (MVP if time allows) | `groundglass import`; external-link menu items; social icon row; build-size warning; keyboard reorder |
| Could (v1.1) | Bulk edit (keywords, captions, hidden); per-photo hidden toggle UI; EXIF display option; slideshow transition choice; generated share image; Playwright smoke tests |
| Later | Section hierarchy; cover crop; photo replacement; additional themes; HEIC/PNG/WebP input; per-gallery presentation options |
| Out | See section 1 |

## 12. Phases and acceptance criteria

Phase 0 - Contracts and scaffold
- `docs/contracts/` (frozen before any code, see section 15): config and gallery examples, page examples, folder layout, CLI reference, validation rules.
- `pyproject.toml`, ruff, pytest, CI, `.gitignore`, `.github/copilot-instructions.md` (section 14), `docs/design/` with screenshots.
- Accept: `pytest` and `ruff` run green on an empty skeleton in CI; `docs/contracts/examples/` exists and is the fixture for Phase 1 tests.

Phase 1 - Data and storage
- Pydantic models (section 5), YAML read/write (atomic, mtime guard), slug transliteration, `groundglass init`, `groundglass check`, demo-site fixtures.
- Accept: init creates a valid project; invalid YAML and unknown keys give clear errors; an accented title such as "Zürich Café" yields the valid ASCII slug `zurich-cafe`; concurrent-change guard tested; round-trip keeps YAML formatting and comments.

Phase 2 - Image pipeline
- Accept: JPEG-only validation by content; orientation applied; sRGB conversion; no upscaling; sizes as specified; cache skips unchanged photos; no GPS or EXIF in outputs (test); originals absent from `dist/`.

Phase 3 - Generator and default theme
- Pages: home, gallery (slideshow and grid), About, Links, Contact, sitemap, robots, meta tags.
- Accept: demo site builds; layout matches the four screenshots (side-by-side review by the owner); slideshow keyboard and touch work; grid works without JS; at 390 px width the layout matches the mobile screenshots (hamburger menu overlay, stacked photos, title and info toggle, no horizontal scroll); works under a sub-path base URL; font and colors change via config; Lighthouse performance and accessibility >= 90 [GUESS target].

Phase 4 - CMS UI
- Dashboard, gallery editor, delete flow, settings, appearance, pages, preview, build panel.
- Accept: a full site (3 galleries, About, Links, favicon, logo) can be created without touching files; reorder persists to `menu` and photo list; auto-save indicator; delete requires two confirmations and moves the file to trash; CSRF/Origin/Host checks tested; server refuses non-localhost access.

Phase 5 - Publish
- Accept: `groundglass publish` puts the demo site live on GitHub Pages from one command; size warning appears above the threshold; missing git credentials give an actionable error.

Phase 6 - Open-source readiness
- README with screenshots of the CMS, install in one command, docs (config reference, theme authoring, backup advice for originals), CONTRIBUTING, changelog, free-licensed demo images with attribution, icon and font licenses checked, MIT license, `schema_version` migration hook.
- Accept: a fresh clone reaches a running demo in under 5 minutes.

Phase 7 (v1.1) - Could items from section 11.

## 13. Confirmed and open assumptions

Confirmed by the owner
1. Links model: one `links` list; the Links page shows all items; items flagged `in_sidebar` with a known network appear as the icon row under the menu.
2. External-link menu items are included.
3. Delete moves the file to the system trash.
4. Mobile layout as in section 6 (sidebar becomes a hamburger menu; photos stacked).
5. Project name: groundglass. Still to check by the owner: domain and GitHub handle availability (not verified; PyPI name was free on 2026-12-01).

Still assumed (change if wrong)
1. Cover is only a pointer, used for dashboard cards and the share image; no crop and no separate file.
2. Auto-save instead of Save/Cancel.
3. Missing alt text warns, but does not block publishing.
4. Home gallery shows no title on desktop; description panel only if non-empty.
5. English only (CMS and public site). Accented Latin letters (ä, ö, ü, é, ß and similar) are supported in titles and text. Cyrillic and other scripts are not a requirement: fonts are shipped as Latin subsets only, and slugs for other scripts are not guaranteed to be meaningful (they fall back to `untitled`-style names).
6. Mobile details not visible in the screenshots: header not sticky; photo captions shown under photos; about 20 px gaps; breakpoint about 800 px.

## 14. Rules for Copilot (also place in `.github/copilot-instructions.md`)

- `docs/contracts/` is the source of truth for data formats, folder layout, CLI behavior, and validation rules. If this plan, the code, and the contracts disagree, stop and ask. Changing a contract needs a change to the contract file, its examples, and its tests in the same commit.
- Work one phase at a time. At the end of each phase: run tests and lint, summarize changes, list open questions, stop.
- Keep the schema and scope fixed. Do not build items from non-goals or from "Later" and "Out".
- Python type hints everywhere; pydantic for all external data; small modules; no global state.
- No personal paths, photos, emails, or tokens in the repo. Config via `groundglass.yaml` and environment variables.
- Prefer the standard library and the dependencies listed in section 3; ask before adding any.
- No third-party requests from the CMS or the public site (fonts, scripts, analytics): vendor everything.
- Never overwrite user content without the mtime guard; never delete files except through the delete flow.
- Write tests for: slug transliteration, YAML round-trip and atomic write, mtime guard, image cache, EXIF/GPS stripping, no-upscale, JPEG validation, base-URL links, no originals in `dist/`, menu ordering, delete flow, CSRF/Origin/Host checks.
- Commits in imperative mood, one logical change each.

## 15. Contracts (frozen before code)

Order of work: (1) `docs/contracts/` as real files, (2) `.github/copilot-instructions.md` pointing to them, (3) Phase 0 scaffold and failing tests, (4) phases 1-6.

`docs/contracts/` contains:
- `README.md`: how contracts are used and changed.
- `layout.md`: site project layout, tool repo layout, `dist/` layout, routes, image naming, cache layout.
- `cli.md`: commands, options, outputs, exit codes.
- `rules.md`: field rules, enums, limits, validation errors versus warnings.
- `examples/site/`: a complete example site project (config, two galleries, three pages) that must validate.
