# EIDORA user documentation

## Purpose and evidence

This is the static GitHub Pages user guide. Explain what people can do in EIDORA
and how to do it. Keep developer setup and internal architecture out of the guide.
Verify labels, prerequisites, behavior, and defaults against the application
source, actual forms/controllers, and relevant tests. Placeholder prose is not
evidence. Choose the documented revision before expanding coverage; a development
checkout is not necessarily the published release. Record verification limits.

## Organization and composition

- Use shared left navigation, a readable central article, and a right-hand table
  of contents on wide screens. Preserve mobile and keyboard accessibility.
- Keep navigation shallow: Getting started (Introduction, Installation, Quick
  start), User guide (Projects, Media, Embeddings, Metadata, Discovery, Figures),
  and Help (Glossary, Troubleshooting). Show links directly on desktop; put the
  navigation behind a Contents toggle on narrow screens. Do not add intermediate
  landing pages or nested navigation without a demonstrated reader need.
  Retain `assets.html` as the Media URL. Preserve former URLs with redirects.
- Keep related tasks together on their workspace page, with clear section
  headings and an on-page contents list. Explain concepts, formats, prerequisites,
  controls, and important settings where they are used. The glossary is optional
  lookup, not required reading. Avoid duplicating the sidebar as a task index.
- Give tasks action titles and one or two sentences describing purpose/result.
  Include necessary prerequisites, concise numbered steps, the expected result,
  and relevant next tasks or troubleshooting. These are patterns, not mandatory
  sections for every page. Do not prescribe word counts or step counts.
- Use exact UI labels in bold. Explain choices and their consequences. Document
  the options needed to complete each task; avoid exhaustive parameter dumps.
  Link only when another page supplies a useful next action or necessary detail.
- Use `|` as the text separator throughout the docs, including page titles,
  page metadata, footers, and examples.
- Use short paragraphs, sentence-case headings, and direct language. Avoid
  marketing, unnecessary jargon, repeated introductions, and decorative callouts.
- Overview pages orient readers; task pages help them complete an action. Do not
  repeat a workspace overview in every task.
- Record source checks and unexecuted workflows in `docs/coverage.json`. During
  content review, show a quiet draft notice; do not imply end-to-end testing from
  source inspection. Do not add fake search fields or nonexistent links.

## Select images deliberately

Current review stage: the user approved the revised capture method and completing
the docs. Produce the useful remaining views and restore numbered markers.
Reuse one canonical toolbar image with section-specific overlays. Resolve sizing
through the real parent layout; do not force isolated tool panels to their Designer
canvas dimensions. Keep markers separate, based on actual widget geometry, and
preserve them in enlargement views. For overview captures, prefer a few small
orientation badges; avoid outlining every control. Keep Canvas and Appearance
compact, with aligned outer edges and a narrow Appearance pane that respects
its natural minimum size. Cover every main feature in text even when it does not
need an image. Prefer stills; use recordings only when motion
adds necessary information. Local edits and captures are authorized; publication
and commits remain outside this task.

Explain the item lifecycle consistently: only importing vectors or successfully
calculating embeddings creates Items. Unembedded media and metadata records do
not appear in Discovery or the central Metadata Items table. Metadata source tabs
can still show imported records; do not imply that the entire Metadata workspace
is unavailable before embeddings exist. Distinguish project Items from the subset
represented by a particular vector set/projection.

Screenshots are optional, not a quota. Add an image only when it helps locate an
unfamiliar control, understand a meaningful configuration, interpret a visual
result, or distinguish states that are difficult to explain in words. Routine
clicks, simple confirmations, and obvious fields usually need only text.

Identify the reader's question each image answers. Omit it if nearby text answers
that question just as well. Reuse an existing image or link to its overview rather
than duplicating similar views. Never default to one image per step. Keep the
instructions usable without relying on the image.

## Produce UI images directly

1. Load EIDORA's actual `.ui` files through its UI loader and controllers where
   practical. Do not capture the user's desktop/live project, invent interfaces,
   or use image generation to recreate the app.
2. Supply deterministic fixture data through isolated services. Never discover
   personal projects, preferences, recent files, diagnostics, or media. Suppress
   external service/network calls. Do not create real projects or modify app data
   merely to make images.
3. Use only example names and paths, normally `/example/projects`. Windows
   examples may use `C:\Example\Projects`. No real account names, home paths,
   private datasets, or checkout paths may appear in images, captions, alt text,
   or exported manifests. Check visible text before rendering and visually
   inspect results; text checks alone cannot catch all sensitive content.
4. Start with `scripts/render_ui.py`: offscreen Qt, the app's light theme, Fusion
   widgets, Arial 12 pt, and 2x resolution. These are shared UI renders, not proof
   of native Mac or Windows appearance. Keep styling consistent. Use one shared
   image set; add platform-specific instructions/images only when actions,
   labels, native dialogs, shortcuts, or installation/update workflows differ.
5. Size each view for its content. Do not blindly use one window size. Keep
   essential labels and paths visible and controls unclipped. Short instructions
   should fit naturally. Do not shrink fonts to make content fit. The chooser's
   “Select a project to open” instruction must fit on one line.
6. Preserve control hierarchy, labels, state, and behavior. Small fixture geometry
   adjustments for legibility are allowed and must be recorded in the manifest.
   Do not silently redesign the app for an image. Report source UI defects
   separately rather than concealing them with fabricated screenshots.
7. Prefer a relevant dialog/panel over the whole workspace when sufficient.
   Include focused tool details when icon recognition or mode behavior matters;
   preserve the real toolbar orientation and explain controls in nearby text.
   Render at 2x logical size, preserve aspect ratio, and display near logical
   size: typically 550–650 CSS px for dialogs and up to 880 for overviews, adjusted
   to content. Check legibility in the page, not just the raw PNG. Allow image
   enlargement on narrow screens.
8. Save original PNGs under `assets/images/` with descriptive names. Keep optional
   annotations separate as SVG/HTML overlays. Use only a few purposeful numbered
   markers/outlines, without covering text. Generate their positions from widget
   geometry so they remain aligned after resizing.
9. Record application/Qt versions, relative source paths and hashes, rendering
   style, fixture sizing, and target geometry in the manifest, never absolute
   checkout paths. Regenerate affected images when their sources change and
   review prose as well. Provenance is not proof of an end-to-end workflow test.

For GPU/Qt Quick views such as Discovery, `.ui` loading alone is insufficient.
Use controlled example data and the real renderer, wait for a completed frame,
and inspect it. Do not substitute blank panels or invented plots. Use
`--platform native --views discovery-colors discovery-lasso` for these views;
offscreen Qt deliberately disables Discovery's Qt Quick backend. Use a separate
fixture window and grab only its own widgets/framebuffer. Never capture the user's
desktop or bypass the app's platform guard. Keep the actual parent/splitter sizing,
redirect palette/gradient storage as well as QSettings to temporary fixture storage,
and require the native backend, expected uploaded Item count, completed frames,
non-background colored pixels, and unclipped lasso handles. Record the native
binary hash alongside source hashes. A failed check must stop image production.

## Placement and styling

- Put images beside the relevant explanation in reading order. Give each useful
  alt text and a short caption explaining what to notice. Mention example paths
  when helpful. Do not repeat the whole instruction in the caption.
- Provide accessible links to enlarge original images. Annotation overlays are
  decorative to assistive technology; the text must carry their meaning.
- Preserve EIDORA branding, quiet green accents, a white reading surface,
  readable body type, restrained borders, and purposeful spacing.
- Do not force images, callouts, or identical sections onto every page. Screenshot
  descriptions are compact editorial notes, not large empty image frames.

## Workflow and checks

The site remains buildless HTML/CSS with a small responsive navigation script.
Edit `navigation.json` and run
`python3 scripts/update_navigation.py` to maintain sidebars consistently, with one
current-page navigation link per page, one h1, stable section IDs, and matching
table-of-contents links. Use relative assets. Add dependencies only for a concrete
need. Keep browser QA captures/logs outside the publishable site.

Track coverage and verification limits in `docs/coverage.json`. Add each planned
capability there before treating the guide as complete. A section landing page
does not imply that all of its task guides are written or workflow-tested.

Run the renderer using EIDORA's Python environment and an explicit source path:

```sh
/path/to/EIDORA/.venv/bin/python scripts/render_ui.py --source /path/to/EIDORA --views project-chooser metadata-link canvas-tools preview-settings figure-settings
python3 scripts/annotate_ui.py
python3 scripts/check_docs.py
```

Before presenting changes, check local links/assets/anchors, inspect desktop and
narrow layouts, visually check affected images at displayed size, scan for private
paths, and inspect the diff. Use bounded documentation checks, not the application
test suite for prose or styling. Keep changes local for review unless committing
or publishing is authorized. Do not add approval steps for ordinary local edits.
