# Rules contract

E = validation ERROR (blocks build/publish). W = WARNING (publish allowed; blocks only with `publish.strict: true` or `check --strict`).

## Fields and formats

| Field | Rule | Level |
|---|---|---|
| `schema_version` | integer; must equal a version the tool supports | E |
| any YAML | unknown keys are rejected | E |
| `slug` (gallery) | `^[a-z0-9]+(-[a-z0-9]+)*$`, 1-64 chars, unique across galleries | E |
| `slug` reserved words | `about`, `links`, `contact`, `img`, `assets`, `admin`, `api`, `static`, `preview` are not allowed | E |
| slug generation | from the title; accented Latin letters become plain ASCII (e.g. "Zürich Café" becomes `zurich-cafe`); other scripts are not supported and fall back to whatever the library produces or `untitled`; lowercase, hyphen-separated, cut at a word boundary to 64 characters; an empty result becomes `untitled`; on collision or reserved word append `-2`, `-3` (the counter stays within 64 characters) | n/a |
| `title` (site, gallery) | non-empty string | E |
| `home_gallery` | must reference an existing, published gallery | E |
| `menu` entries | each gallery slug at most once; each page type at most once; referenced gallery/page must exist | E |
| `menu` `link.url` | `http` or `https` only (no `javascript:`, no relative URLs) | E |
| `menu` `link.label` | non-empty | E |
| published gallery not in `menu` (and not the home gallery) | reachable by URL but unlisted | W |
| `theme.font` | one of: `roboto`, `inter`, `source-sans-3`, `lora`, `eb-garamond` (self-hosted, open licenses) | E |
| `theme.colors.*` | `#rrggbb` hex | E |
| `slideshow.autoplay_seconds` | integer 1-30 | E |
| `image.sizes` | ascending list of integers, each 200-4000; the last equals `image.max_edge` or is below it | E |
| `image.max_edge` | integer 800-4000 (default 2500) | E |
| `image.quality` | integer 60-95 (default 82) | E |
| `deploy.base_url` | starts and ends with `/` | E |
| `deploy.repo`, `deploy.cname` | optional (null) for every command except `publish`, which needs `repo` | n/a |
| `favicon` | path under `assets/`; png, ico, or svg | E |
| `logo` | path under `assets/`; png, svg, or jpg | E |
| gallery `view` | `slideshow` or `grid` | E |
| gallery `cover` | must reference a photo id in the same gallery; default is the first photo | E |
| photo `id` | 12 lowercase hex characters; unique within a gallery | E |
| photo `file` | path relative to `originals_dir`; must exist for published galleries; must stay inside `originals_dir` (no `..`, no absolute paths) | E |
| photo `file` type | `.jpg` or `.jpeg`, verified by content, not only by extension | E |
| photo `width`, `height` | positive integers set at import | E |
| photo `alt` | empty alt text on a published photo | W |
| gallery with no photos | published but empty | W |
| home gallery unpublished | | E |
| links `network` | one of: `instagram`, `flickr`, `facebook`, `youtube`, `vimeo`, `behance`, `linkedin`, `mastodon`, `x`, `500px` | E |
| links `items[].url` | `http` or `https` only | E |
| contact `email` | simple email format | E |
| markdown fields | raw HTML is not rendered | n/a |
| `dist/` size | above 800 MB | W |

## Behavior rules

- Photo order is the order of the `photos` list. Menu order is the order of the `menu` list. There is no separate `order` field.
- New galleries are appended to `menu` automatically.
- Alt text fallback when `alt` is empty: the photo `title`, otherwise "<gallery title>, photo N".
- Deleting a photo: two confirmations; removes the list entry and moves the stored file to the system trash. If the photo was the cover, the cover falls back to the first photo.
- Import never modifies or moves the user's source files; it only copies.
- Unpublished galleries are not rendered into `dist/` (they are rendered in preview with a visible "unpublished" marker).
- The CMS never overwrites a file changed on disk after it was read (mtime guard).
- Processed JPEGs: sRGB, all metadata stripped (GPS always), orientation applied, no upscaling, longest edge capped at `image.max_edge`.
