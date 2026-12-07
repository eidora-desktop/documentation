# Screenshot requests | EIDORA 0.3.1 reader review

Keep the original captures and numbered explanations. The additional views below are requests for Tillmann to render from the actual UI; this review leaves every original screenshot, overlay, caption, numbered explanation and page placement unchanged. It does not insert screenshots or placeholders into Quickstart or any other guide. Six standalone numbered control explanations are now in the guides using the existing `image-key` style. They are useful without an image. Insert each future figure immediately before the identified list and use the same marker order. The instructions remain usable while the images are pending. Reuse an existing canonical view if it answers the same question.

The guide covers EIDORA 0.3; the linked release is 0.3.1, verified in the upstream coverage record; verify the released interface, labels, and available controls before generating any new capture. Original capture provenance remains unchanged.

## Priority views

### S01 | Empty project chooser

**Guide heading:** Quickstart | Open the example collection

- **Placement:** `quick-start.html#example`; insert the figure immediately before `<ol class="image-key" id="example-chooser-controls">` (anchor `quick-start.html#example-chooser-controls`).
- **Reader's question:** Where do I start when I have no projects?
- **Capture:** Empty chooser in its first-launch state with **Download MET Example** visible. The existing populated chooser illustration remains in `projects.html#open`.
- **Numbered key (already in the guide, in this order):**
  1. Download MET Example prepares the example collection for this walkthrough.
  2. New Project starts an empty collection for your own material. See Create a project when you are ready.
- **Integration:** reuse the existing list; do not insert a duplicate explanation. Verify actual control labels and marker positions against 0.3.1 before capturing.
- **Purpose:** Identify the entry point for first-time readers. Quickstart still has no screenshots; keep the existing populated chooser in Projects unchanged.

### S02 | Explore the MET collection (conditional priority)

**Guide heading:** Quickstart | Explore the collection

- **Placement:** `quick-start.html#explore`; insert the figure immediately before `<ol class="image-key" id="example-discovery-controls">` (anchor `quick-start.html#example-discovery-controls`).
- **Reader's question:** What does the actual example look like once it opens, and where should I click to explore it?
- **Capture:** If a verified, publishable MET example capture can be produced with the real renderer and isolated example data, show a prepared calculated projection with the canvas and one selected Item. Otherwise link to the existing Discovery overview; do not present its 72 synthetic Items as MET data.
- **Numbered key (already in the guide, in this order):**
  1. Projections: select a prepared calculated projection rather than Random when you want to explore similarities.
  2. Pan mode: drag the map. Scroll over an area to zoom toward the pointer; use Fit canvas to items to return to the whole view.
  3. Item selection: hover over a point to see its tooltip, or click an item in this mode to open its details.
- **Integration:** reuse the existing list; do not insert a duplicate explanation. Verify actual control labels and marker positions against 0.3.1 before capturing.
- **Purpose:** Orient beginners in the same example they just opened. Add only if this answers a question not adequately covered by the existing linked overview.

### S03 | Save a snapshot (conditional priority)

**Guide heading:** Quickstart | Save and restore your view

- **Placement:** `quick-start.html#save`; insert the figure immediately before `<ol class="image-key" id="example-snapshot-controls">` (anchor `quick-start.html#example-snapshot-controls`).
- **Reader's question:** Where does my saved exploration appear, and how do I return to it?
- **Capture:** Focused Snapshots panel with a named example snapshot and its available menu/list controls. Only render if the existing Discovery overview is insufficient during proofreading.
- **Numbered key (already in the guide, in this order):**
  1. Options menu (...): choose Save Snapshot…, enter First exploration, and click Save.
  2. Saved snapshot: move the canvas elsewhere, then select your saved snapshot to restore the captured view and settings.
- **Integration:** reuse the existing list; do not insert a duplicate explanation. Verify actual control labels and marker positions against 0.3.1 before capturing.

### S04 | Model Zoo

**Guide heading:** Embeddings | Install a model → Choose a model for your collection

- **Placement:** `embeddings.html#models`; insert the figure immediately before `<ol class="image-key" id="model-zoo-controls">` (anchor `embeddings.html#model-zoo-controls`).
- **Reader's question:** Where can I find a compatible model, check its requirements, and install it?
- **Capture:** Model Zoo dialog with a representative released model selected, its description and available download information visible.
- **Numbered key (already in the guide, in this order):**
  1. Model list: select a model that supports your media type.
  2. Model information: read the description, supported inputs, and download size.
  3. Install model: start installation and wait for the download to finish.
- **Integration:** reuse the existing list; do not insert a duplicate explanation. Verify actual control labels and marker positions against 0.3.1 before capturing.
- **Purpose:** The existing Embeddings overview shows the entry point, not the selection dialog.

### S05 | Run Model

**Guide heading:** Embeddings | Calculate embeddings from media

- **Placement:** `embeddings.html#run`; insert the figure immediately before `<ol class="image-key" id="run-model-controls">` (anchor `embeddings.html#run-model-controls`).
- **Reader's question:** Which source, output and execution settings do I need to choose?
- **Capture:** Real run dialog with an installed image model and a fixture image source, output name and execution device selected. Show preparation controls if readable at the natural dialog size; otherwise use a separate focused detail only if needed.
- **Numbered key (already in the guide, in this order):**
  1. Input source: choose the media source you want to process.
  2. Output name: give the vector set a recognizable name, for example Botanical image embeddings.
  3. Execution device: choose an available device.
  4. Preparation settings: review the model’s parameters and open advanced settings only when you need to change them.
  5. Run Model: start the calculation. If you also want previews, first enable Create Preview Assets (with default settings).
- **Integration:** reuse the existing list; do not insert a duplicate explanation. Verify actual control labels and marker positions against 0.3.1 before capturing.
- **Purpose:** Connect choices to the resulting vector set. Capture the release's actual parameter groups; do not illustrate an unmerged Basic/Advanced proposal.

### S06 | New Projection

**Guide heading:** Discovery | Create or import a projection

- **Placement:** `discovery.html#projections`; insert the figure immediately before `<ol class="image-key" id="new-projection-controls">` (anchor `discovery.html#new-projection-controls`).
- **Reader's question:** How do I create a map from my calculated or imported vectors?
- **Capture:** New Projection dialog with a suitable fixture vector set, method, output name, parameters and readiness assessment.
- **Numbered key (already in the guide, in this order):**
  1. Vector data and optional Filter: choose the vectors and, if needed, a subset to include in the calculation.
  2. Method: choose how to arrange the selected vectors in two dimensions.
  3. Output name: enter a recognizable name for the projection.
  4. Parameters and memory estimate: review the method settings and estimated resource use before calculating.
  5. Create Projection: start the calculation.
- **Integration:** reuse the existing list; do not insert a duplicate explanation. Verify actual control labels and marker positions against 0.3.1 before capturing.
- **Purpose:** Explain the input/configuration stage that the existing Discovery overview does not show. Use a valid setting with an appropriate fixture size, not an invented analysis result.

## Optional views after manual verification

| Page / insertion point | Reader's question / requested state | Proposed key or decision |
| --- | --- | --- |
| `projects.html#create` after the creation steps | Where will the new project be created? | Project name, parent folder, destination, Create. The repository already contains `new-project.png`, but it is not in the current capture manifest. Verify its provenance or regenerate if needed; do not insert it as a new verified capture without this check. |
| `projects.html#methods` after the explanation of methods | Where can I find the settings and citations for a saved result? | Selected result, recorded method/parameters and available citation actions. Only add if the text does not suffice. |
| `assets.html#imported-vectors` beside the linking workflow | How do I recognize a source before and after Item associations? | Source/link status and link action, with a small deterministic fixture. Existing Media overview may be sufficient. |
| `embeddings.html#clusters` after the configuration steps | How do I choose a clustering method and interpret its settings? | Vector source, method, key settings, start action. Capture only if the existing overview and text are insufficient. |
| `embeddings.html#run` beside the multimodal explanation | Which linked inputs will be combined? | Select supported sources and inspect eligible Item count. Use a released combined package such as CLIP; do not imply a combined CLAP package is available until verified. |
| `discovery.html#neighbors`, next to the neighbor-search instructions | Where are the matches and how should I read them? | Selected Item, neighbor settings and returned scores/results. Use a real fixture and verify the actual section/labels. |
| `figures.html#comparison` | What does a finished comparison look like? | Optional finished figure, not another settings dialog. Respect the earlier removal of a redundant comparison image. |

## Platform-specific illustrations

Keep the official Windows/macOS installation instructions and copyable Linux commands. A Store screenshot or terminal screenshot is not needed for ordinary installation. Neelesh can verify Windows and Linux; Tillmann can verify macOS. Request a native-dialog capture only if the procedure differs in a way that is difficult to explain in text. Use one canonical shared UI capture for common controls. Never show personal paths, real projects or private data.

## Capture and integration convention

Follow `AGENTS.md`, `scripts/render_ui.py`, `scripts/annotate_ui.py` and `assets/images/capture-manifest.json`. Use the real UI/controllers and isolated fixture data; keep the original PNG and geometry-based numbered SVG separate. Record the source revision, relative source hashes, Qt version, render settings, fixture geometry and original image hash. Keep the numbered markers visible in the enlargement view. Use a short caption, descriptive alt text, and the matching existing `<ol class="image-key">` directly after the figure, with verified interface labels in bold. Optional views do not have prewritten keys unless the reader needs them; add a matching list only when a capture is justified. Proposed targets above describe reader needs, not measured widget positions or confirmed new labels.

Do not change existing original captures unless a source change or reader need warrants regeneration. After integrating a capture, visually review the image and key at desktop and narrow widths, confirm links and dimensions, run `python3 scripts/check_docs.py`, and update the coverage record. No broken image placeholders or unfinished screenshot panels in the public guide.
