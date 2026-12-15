# EIDORA documentation

A plain HTML/CSS GitHub Pages user guide. The articles can be opened directly;
full-text search needs the generated Pagefind index and an HTTP server. GitHub
Actions generates the index before deployment. Read [AGENTS.md](AGENTS.md) for
composition, source verification, screenshot production, and privacy rules.

## Structure

- **Getting started:** Introduction, Installation, Quickstart.
- **User guide:** Projects, Media, Embeddings, Metadata, Discovery, Figures.
- **Help:** Glossary, Troubleshooting.

Each workspace has a short overview and one level of topic pages. Start each
topic with the main task, followed by settings, examples and limitations.
Troubleshooting groups topics by symptom. The Getting started pages and Glossary
are direct links. Quickstart uses the MET example. Media keeps `assets.html`.

The current group opens automatically on its overview and topics. Narrow layouts
use a native Contents toggle and a separate On this page list. Both work without
JavaScript. Keep former section IDs as links in the overview's `.moved-sections`
block when moving a task. Existing bookmarks redirect to the topic. Without
JavaScript the matching link appears at the top of the overview. Link directly
to the new destination from other guides and enlarged images.
Search uses Pagefind, served from the same site and loaded on demand.

In `navigation.json`, each page has a URL and label. An optional third entry
lists topic pairs in reading order. The generator inserts the workspace URL
as Overview and updates the sidebar and previous/next links. After edits, run

```sh
python3 scripts/update_navigation.py
```

Edit each page's HTML directly and keep both section lists in sync with its
headings. Run the navigation script after adding or renaming sections: it also
maintains the shared search button/script, index boundaries, and Pagefind section
titles while retaining existing anchor URLs. Redirect pages are excluded.

## Search and local preview

Use Node.js 24 and Python 3. The pinned development dependencies include Pagefind
for indexing and Playwright for browser checks. They do not change HTML authoring.

```sh
npm ci
npm run build
npm run preview
```

Open `http://127.0.0.1:4173`. Choose **Search docs** in the header, then type a
term such as `lasso` or `match source records`. Results contain page links,
matching section links, and highlighted excerpts. Escape or Close dismisses the
dialog. Rebuild after editing content; the preview server does not rebuild it.

The build checks the guide, copies public HTML/CSS/JavaScript and assets to
`_site/`, and generates `_site/pagefind/`. It excludes repository configuration,
source scripts, coverage records, tests, and dependencies from the deployment.
Only canonical guide articles have `data-pagefind-body`. Search excludes navigation,
version metadata, redirects, and image enlargement pages.
`data-pagefind-title` on existing sections supplies task links. Search assets and
result URLs work at a domain root or a repository subpath. Staging adds whitespace
between adjacent table cells and glossary terms/definitions so search does not
join their words together.

Generated output and dependencies are ignored by Git. Opening source HTML with
`file://` still allows reading and navigation, but search needs the HTTP preview.
If the index cannot load, the dialog reports that search is unavailable and
points readers back to Contents. Without JavaScript, the search control stays
hidden and navigation remains available.

Run the browser checks against a fresh build:

```sh
npx playwright install chromium
npm test
```

With an existing Chrome installation, use `PLAYWRIGHT_CHANNEL=chrome npm test`
instead of downloading Chromium. Checks cover actual search results, index scope,
section navigation, keyboard focus, query races, unavailable assets, mobile
layouts, JavaScript-disabled navigation, and repository subpaths. Browser output
goes to ignored `test-results/`; set `PLAYWRIGHT_OUTPUT_DIR` to put it elsewhere.

## GitHub Pages workflow

`.github/workflows/pages.yml` installs locked dependencies, builds the site and
search index, and runs browser checks. Pull requests build and test only. Pushes
to `main`, or manual workflow runs on `main`, also upload `_site/` and deploy it
through the `github-pages` environment. No generated index needs to be committed.

For deployment, set the repository's **Settings → Pages → Build
and deployment → Source** to **GitHub Actions**. Keep the existing custom domain;
the build preserves `CNAME`. Review any environment branch restrictions before
the first deployment. Publishing was authorized on 2026-12-04. Deployment runs and their results are
recorded in GitHub Actions.

## Content review and evidence

`docs/coverage.json` records covered tasks, source evidence, application revisions,
and outstanding validation. The published guide targets EIDORA 0.3.3. Existing capture commands below remain pinned to their recorded 0.3.2 source revision. The coverage record distinguishes
source checks for this batch from earlier reviews. Source review is not an end-to-end
application test. Native installation and the documented collection workflows
still need execution-based verification.

The guides explain the vector-backed Item lifecycle and distinguish Items from
unembedded metadata source records. Worked workflows cover linking metadata to
existing embeddings, attaching media afterward, comparing vector sets, exploring
a question, and composing comparison figures. All examples use `MET_Example`. The CSVs in
`assets/examples/` contain its 5,400 catalogue records (selected fields with
title whitespace normalized), the full prepared t-SNE coordinates and a four-row
excerpt of the original DINO vectors. The excerpt demonstrates how to recognize
a duplicate import and cancel the preview. The downloadable `10465.webp` is
the archive reproduction of William Merritt Chase’s *Carmencita*.

Application-rendered captures support the guide. Quickstart includes
the empty project chooser with Download MET Example and New Project marked.
The panel review adds
Media, Embeddings, Metadata, Discovery, and Figures overviews, plus focused Pins
settings and animation-timeline views. Existing details cover the project chooser,
metadata linking, canvas modes, preview/figure settings, Discovery colors and lasso,
vector reduction/import, group export, Advanced Filters, Slicer, and Item details.
Numbered overlays match
the nearby explanations. The four mode details reuse one toolbar PNG and highlight
a different icon. Enlargement pages preserve the overlays and provide the original.
The remaining instructions stand on their own without screenshot placeholders.

## Produce UI views and markers

```sh
/path/to/EIDORA/.venv/bin/python scripts/prepare_met_examples.py --source /path/to/EIDORA --met-archive /path/to/MET_Example-stable-v1.zip
/path/to/EIDORA/.venv/bin/python scripts/render_ui.py --source /path/to/EIDORA --revision v0.3.2 --met-archive /path/to/MET_Example-stable-v1.zip --views project-chooser project-chooser-empty storage-settings vector-export metadata-link canvas-tools preview-settings figure-settings
/path/to/EIDORA/.venv/bin/python scripts/render_ui.py --source /path/to/EIDORA --revision v0.3.2 --met-archive /path/to/MET_Example-stable-v1.zip --views vector-reduction group-export filter-simple filter-query slicer-controls item-details vector-import model-execution new-projection model-zoo
/path/to/EIDORA/.venv/bin/python scripts/render_ui.py --source /path/to/EIDORA --revision v0.3.2 --views media-overview embeddings-overview metadata-overview pins-settings canvas-previews figures-overview animation-timeline
/path/to/EIDORA/.venv/bin/python scripts/render_ui.py --source /path/to/EIDORA --revision v0.3.2 --met-archive /path/to/MET_Example-stable-v1.zip --views project-menu eidora-menu media-unlinked vector-actions vector-info metadata-source metadata-tab-menu metadata-record-menu neighbor-search new-figure comparison-layout
/path/to/EIDORA/.venv/bin/python scripts/render_ui.py --source /path/to/EIDORA --revision v0.3.2 --platform native --views discovery-colors discovery-lasso discovery-overview snapshots-panel
/path/to/EIDORA/.venv/bin/python scripts/render_ui.py --source /path/to/EIDORA --revision v0.3.2 --platform native --views discovery-met --met-archive /path/to/MET_Example-stable-v1.zip
python3 scripts/annotate_ui.py
python3 scripts/check_docs.py
```

The sample generator checks the archive size and hash before reading it. It
joins catalogue records to project Items by their stored links, then uses the
embedding input ordinals and checks every filename. The archive hash, selected
entry hashes and artwork credit are in `scripts/fixtures/met-example.json`.
The metadata match and vector previews use temporary copies of the MET indexes.
The vector export dialog validates the source filenames against the saved run
in the embeddings database. Its preview illustrates the layout with sample
coefficients. Storage uses the pinned collection’s extracted size and isolated
example paths. Rendering never registers a project, saves an export, changes
storage or applies links.

The renderer loads actual forms/controllers with isolated settings, temporary
fixture storage and a network guard. No links are published. Each capture records its dimensions, source hashes,
target widget geometry, and fixture state in `assets/images/capture-manifest.json`.
The annotation script uses that geometry and keeps overlays separate from UI pixels.
If capture dimensions change, update the HTML image dimensions and displayed size.

For a small control detail, define the source, logical crop and measured targets
in `scripts/control_details.py`. Place `<a data-control="name"></a>` next to
the instruction, inside the relevant section. Use a `control-shot` figure
with a caption for panels, or an inline link for a single toolbar button.
Run `python3 scripts/annotate_ui.py` to refresh the links, outlines and
enlargements. The script collects return links from all uses of the same detail.
Changing a highlight or crop does not require a new PNG.

`scripts/model_execution_fixture.py` renders the Run Embedding Model dialog with
5,400 MET image inputs and five geometry-based markers. Its pinned model-specification
excerpt is in `scripts/fixtures/run-image-model.json`; the manifest records both
the excerpt hash and its upstream provenance. The source specification is a draft:
this illustrates configuration controls, not package availability or a completed
embedding calculation. No model is installed or run.

`scripts/met_discovery_fixture.py` reads the public MET archive pinned by the
selected revision's `starter-collection.json`, verifying its byte size and SHA-256
before use. It reads the saved t-SNE coordinates, Item identities, cluster
memberships, and one linked artwork thumbnail through isolated adapters and
read-only database connections. All 5,400 Items must reach the native renderer.
The focused view keeps the real left panels and Canvas; the right sidebar and
Slicer are hidden through the parent layout. The real artwork tooltip is grabbed
separately and composited at its actual window position because a widget grab
omits native tooltip windows. No desktop capture is used. Archive-entry hashes,
tooltip settings and geometry, source hashes and native frame checks are recorded
in the capture manifest. No project is installed, registered, migrated or saved.

Use `--revision` to render a tracked application revision from a temporary git
archive, excluding unrelated worktree changes. The selected source revision is
`1b7049869d73e9291177d9efa382f016cfddd5a6` (v0.3.2). Native captures reuse the checkout's available binary and
record its hash separately. Omitting `--revision` uses the working source, so
review its recorded hashes before treating a new capture as release evidence.

`scripts/panel_fixtures.py` mounts the real Media, Embeddings, Metadata, and Pins
controllers with synthetic adapters. `scripts/figure_panel_fixtures.py` uses the
real Figures renderer for both the plot and three timeline thumbnails. The full
Discovery overview retains all panels and uses the native-renderer checks below.
No project is created, model run, snapshot persisted, or figure exported.

The Pins form clips the connector-width value at the shared font. Its fixture
sets that input's minimum width to its actual size hint and lets the parent layout
resolve the popover size. The source defect and 40-to-78 px adjustment are recorded
in coverage and the capture manifest; application source remains unchanged.
Timeline markers use separate 28 px top and bottom gutters so their leaders do
not cross frame thumbnails. The Pins detail displays at its 361 px logical width;
workspace overviews display at up to 880 px and have marked enlargement pages.

`scripts/workspace_fixtures.py` renders the real reduction and group-export dialogs
with the MET vector count and illustrative overlapping selections from the same map. Neither calculation
nor export is submitted. The 600×466 reduction view shows every parameter row;
the 800×720 export view respects the dialog's minimum width and shows both groups,
the explanation and the overlap for Item 4. The real export planner previews 25
of the 5,400 rows. Capture checks reject clipped controls.

`scripts/exploration_controls_fixture.py` uses the real Discovery parent layouts
and Filters/Slicer controllers with all 5,400 linked MET Items. It evaluates the guide's
Advanced query examples with EIDORA's evaluator and checks the active Slicer range.
The focused controls are 476×306 and 796×48 logical pixels. Slicer markers occupy
a separate 28 px gutter above the image, scaled with it in the guide and enlargement;
UI pixels remain unchanged. No canvas is included in these control details, so they
use offscreen Qt. Discovery canvas captures still require the native renderer.

`scripts/workflow_fixtures.py` supplies two workflow images. Vector import
uses the real probe, validation/staging, and matching services against the prepared
Items in temporary storage. It never commits the import. Item details uses the
real dialog and thumbnail callback with the MET Example image for object 10465.
The vector preview narrows its resizable sample column to keep the Item status
visible. The manifest records both widths. Preferences
are redirected to temporary storage. Annotation targets come from widget geometry.

The related workflows connect import to metadata/media linking, Item inspection
to saved neighbors and pins, and consistent snapshots to a finished comparison.
They remain in the existing sections. These fixtures verify preparation and rendering,
not end-to-end project publication, snapshot persistence, or figure export files.

Use a consistent light theme and 2x output. Size dialogs so labels remain legible;
the chooser instruction must stay on one line. Resolve tool-panel sizing through
the real parent layout. The toolbar image captures just its four mode buttons,
without the flexible spacer below them. Use example paths only. One shared image
set is sufficient unless a platform-specific difference affects the task.

Discovery captures require `--platform native` and a working graphics session.
On macOS this uses Cocoa with the real QQuickWidget/native renderer, not a desktop
capture. The offscreen platform intentionally disables that renderer. Do not patch
its platform guard or accept a painted fallback. The capture checks native upload
of all 5,400 MET points, completed renders, and colored framebuffer pixels. It
also verifies that the lasso frame changes and every corner remains inside the
canvas. Failure stops capture instead of producing a loading or empty view.

`scripts/discovery_fixture.py` supplies fixed data from
`assets/examples/discovery-example.csv`, redirects application palette/gradient
storage to a temporary directory, and loads the real Discovery parent and panel
controllers. The real splitters and widget visibility omit unrelated panes for focused
views. The Canvas/Appearance detail is 820×420 logical pixels with a 305 px
Appearance pane and aligned outer edges; its layer bar is omitted to keep the
view narrow. Two orientation badges replace detailed control outlines. Point
colors come from the application's style builder; polygons use the
native overlay. Source hashes, native binary hash, platform, frame checks, and
geometry are recorded in the manifest. No personal project is opened and no real
project/group is written. Native captures currently require a 2x display scale;
a mismatched pixel ratio fails explicitly rather than silently resizing the UI.

The expanded Discovery guide covers layer settings, camera/crop differences,
projection resource checks, color distribution scopes, palette families and custom
swatches, gradient families and stop editing, conditional colors, point/border/preview
styling, saved-area membership, and the distinction between snapshots and component presets. These
behaviors were checked in source; screenshot rendering does not establish an
end-to-end import or group-saving test. Keep recordings for interactions where
motion adds useful information. Routine model-input choices remain in text.

Each workspace introduces its panels and explains their functions.
The coverage record maps 39 panels, subpanels, and shared control surfaces to their
task sections, including Tooltip/Pins/Previews settings, figure component controls,
animation playback, and application settings/reports. Overview images orient the
reader once per workspace; task details explain the controls where they are used.
Navigation remains shallow, and verification limits remain explicit.

## Review locally

Check local links, anchors, current-page navigation, keyboard interaction, and
wide/narrow layouts after changes. Keep browser QA files outside this directory.
Review public prose and image fixtures for private paths. Keep work uncommitted
and unpublished until requested.
