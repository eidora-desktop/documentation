# EIDORA documentation

A buildless GitHub Pages user guide. Open `index.html` in a browser or serve this
directory locally. Read [AGENTS.md](AGENTS.md) for composition, source verification,
screenshot production, and privacy rules.

## Structure

- **Getting started:** Introduction, Installation, Quick start.
- **User guide:** Projects, Media, Embeddings, Metadata, Discovery, Figures.
- **Help:** Glossary, Troubleshooting.

The 11 pages contain expanded content drafts for review. Tasks, concepts, formats,
and important settings are explained together on the relevant page. The MET
example is part of Quick start; project opening and creation share one Projects
page. Former URLs redirect to their replacement pages. `assets.html` remains the
Media URL.

Desktop navigation shows every page directly. Narrow layouts use a native
Contents toggle, plus an optional on-page section list. A small dependency-free
script adapts the main menu to screen width. With JavaScript disabled, the links
remain available. There are no analytics, external fonts, or third-party browser
libraries.

The navigation definition is `navigation.json`. After changing it, run:

```sh
python3 scripts/update_navigation.py
```

Edit each page's HTML directly and keep both section lists in sync with its
headings. Redirect pages are excluded from navigation generation.

## Content review and evidence

`docs/coverage.json` records covered tasks, source evidence, application revisions,
and outstanding validation. The prose was checked against EIDORA 0.3.0 forms,
controllers, services, and release information. Source review is not an end-to-end
application test. Native installation and the documented collection workflows
still need execution-based verification.

The guides explain the vector-backed Item lifecycle and distinguish Items from
unembedded metadata source records. Worked workflows cover linking metadata to
existing embeddings, attaching media afterward, comparing vector sets, exploring
a question, and composing comparison figures. The small synthetic CSVs under
`assets/examples/` make the metadata-linking example reproducible.

Nine source UI captures support the guide: project chooser, metadata linking,
canvas modes, video-preview settings, figure settings, mapped Discovery colors,
saved lasso area, vector reduction, and group export. Numbered overlays match
the nearby explanations. The four mode details reuse one toolbar PNG and highlight
a different icon. Enlargement pages preserve the overlays and provide the original.
The remaining instructions stand on their own without screenshot placeholders.

## Produce UI views and markers

```sh
/path/to/EIDORA/.venv/bin/python scripts/render_ui.py --source /path/to/EIDORA --views project-chooser metadata-link canvas-tools preview-settings figure-settings
/path/to/EIDORA/.venv/bin/python scripts/render_ui.py --source /path/to/EIDORA --views vector-reduction group-export
/path/to/EIDORA/.venv/bin/python scripts/render_ui.py --source /path/to/EIDORA --platform native --views discovery-colors discovery-lasso
python3 scripts/annotate_ui.py
python3 scripts/check_docs.py
```

The renderer loads actual forms/controllers with read-only in-memory fixtures,
isolated settings, and a network guard. Matching uses the supplied example CSV
values; no links are published. Each capture records its dimensions, source hashes,
target widget geometry, and fixture state in `assets/images/capture-manifest.json`.
The annotation script uses that geometry and keeps overlays separate from UI pixels.
If capture dimensions change, update the HTML image dimensions and displayed size.

`scripts/workspace_fixtures.py` renders the real reduction and group-export dialogs
with synthetic vector counts and overlapping botanical groups. Neither calculation
nor export is submitted. The 600×466 reduction view shows every parameter row;
the 800×720 export view respects the dialog's minimum width and shows both groups,
the explanation, and all four example rows. Capture checks reject clipped content.

Use a consistent light theme and 2x output. Size dialogs so labels remain legible;
the chooser instruction must stay on one line. Resolve tool-panel sizing through
the real parent layout. The toolbar image captures just its four mode buttons,
without the flexible spacer below them. Use example paths only. One shared image
set is sufficient unless a platform-specific difference affects the task.

Discovery captures require `--platform native` and a working graphics session.
On macOS this uses Cocoa with the real QQuickWidget/native renderer, not a desktop
capture. The offscreen platform intentionally disables that renderer. Do not patch
its platform guard or accept a painted fallback. The capture checks native upload
of all 72 fixture points, completed renders, and colored framebuffer pixels. It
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

The other workspace guides cover media-link status and preview reuse, model
compatibility, standalone reduction versus clustering preparation, metadata table
controls and group output layouts, and figure overrides, legends, and animation
edits. These additions stay in existing sections; no new navigation levels or
repeated workspace overviews were added.

## Review locally

Check local links, anchors, current-page navigation, keyboard interaction, and
wide/narrow layouts after changes. Keep browser QA files outside this directory.
Review public prose and image fixtures for private paths. Keep work uncommitted
and unpublished until requested.
