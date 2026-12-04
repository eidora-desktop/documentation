// Pagefind's generated bundle is loaded only after someone searches.
(() => {
  const trigger = document.querySelector('.search-trigger');
  if (!trigger || !window.HTMLDialogElement) return;

  const bundle = new URL('pagefind/pagefind.js', document.currentScript.src).href;
  const dialog = document.createElement('dialog');
  dialog.className = 'search-dialog';
  dialog.setAttribute('aria-labelledby', 'search-title');
  dialog.innerHTML = `
    <div class="search-heading">
      <h2 id="search-title">Search docs</h2>
      <button class="search-close" type="button" aria-label="Close search">Close <span aria-hidden="true">×</span></button>
    </div>
    <form class="search-form" role="search">
      <label for="search-query">Search the documentation</label>
      <input id="search-query" type="search" placeholder="Try metadata, lasso, or export" autocomplete="off" spellcheck="false" autofocus>
    </form>
    <p class="search-status" role="status" aria-live="polite" aria-atomic="true">Type to find a page or task.</p>
    <ol class="search-results" aria-label="Search results"></ol>
    <button class="search-more" type="button" hidden>Show more results</button>`;
  document.body.append(dialog);

  const input = dialog.querySelector('input');
  const status = dialog.querySelector('.search-status');
  const results = dialog.querySelector('.search-results');
  const more = dialog.querySelector('.search-more');
  let engine;
  let timer;
  let generation = 0;
  let matches = [];
  let shown = 0;
  let returnFocus = trigger;
  const batchSize = 5;

  function resultLink(result, title) {
    const link = document.createElement('a');
    link.href = result.url;
    link.textContent = title;
    return link;
  }

  function renderPage(page) {
    const item = document.createElement('li');
    const heading = document.createElement('h3');
    heading.append(resultLink(page, page.meta.title));
    item.append(heading);
    const sections = document.createElement('ul');
    for (const section of page.sub_results) {
      const entry = document.createElement('li');
      if (section.url !== page.url) entry.append(resultLink(section, section.title));
      const excerpt = document.createElement('p');
      // Pagefind HTML-escapes excerpts before inserting its <mark> highlights.
      excerpt.innerHTML = section.excerpt;
      entry.append(excerpt);
      sections.append(entry);
    }
    item.append(sections);
    return item;
  }

  function unavailable() {
    results.replaceChildren();
    more.hidden = true;
    status.textContent = 'Search is unavailable. Try again, or close search and browse Contents.';
  }

  async function showBatch(request, focusNew = false) {
    more.disabled = true;
    try {
      const batch = await Promise.all(matches.slice(shown, shown + batchSize).map(result => result.data()));
      if (request !== generation) return;
      const firstNew = results.children.length;
      results.append(...batch.map(renderPage));
      shown += batch.length;
      status.textContent = matches.length
        ? `${matches.length} ${matches.length === 1 ? 'page' : 'pages'} found. Showing ${shown}.`
        : 'No results. Try a different word or a shorter phrase.';
      more.hidden = shown >= matches.length;
      if (focusNew) results.children[firstNew]?.querySelector('a').focus();
    } catch {
      if (request === generation) unavailable();
    } finally {
      if (request === generation) more.disabled = false;
    }
  }

  async function search(query, request) {
    try {
      engine ??= import(bundle);
      const pagefind = await engine;
      const response = await pagefind.search(query);
      if (request !== generation) return;
      matches = response.results;
      await showBatch(request);
    } catch {
      engine = undefined;
      if (request === generation) unavailable();
    }
  }

  function scheduleSearch(immediate = false) {
    clearTimeout(timer);
    const request = ++generation;
    const query = input.value.trim();
    matches = [];
    shown = 0;
    results.replaceChildren();
    more.hidden = true;
    status.textContent = query ? 'Searching…' : 'Type to find a page or task.';
    if (query) timer = setTimeout(() => search(query, request), immediate ? 0 : 180);
  }

  trigger.hidden = false;
  trigger.addEventListener('click', () => {
    returnFocus = trigger;
    dialog.showModal();
    input.focus();
    input.select();
    scheduleSearch(true);
  });
  input.addEventListener('input', event => { if (!event.isComposing) scheduleSearch(); });
  input.addEventListener('compositionend', () => scheduleSearch());
  dialog.querySelector('form').addEventListener('submit', event => {
    event.preventDefault();
    scheduleSearch(true);
  });
  more.addEventListener('click', () => showBatch(generation, true));
  dialog.addEventListener('keydown', event => {
    if (event.key !== 'Tab' || event.ctrlKey || event.metaKey || event.altKey) return;
    const controls = [...dialog.querySelectorAll('button:not([hidden]):not([disabled]), input, a[href]')];
    const first = controls[0];
    const last = controls.at(-1);
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  });
  dialog.querySelector('.search-close').addEventListener('click', () => dialog.close());
  dialog.addEventListener('close', () => {
    clearTimeout(timer);
    generation++;
    returnFocus.focus({ preventScroll: true });
    if (returnFocus !== trigger) returnFocus.scrollIntoView({ block: 'start' });
  });
  results.addEventListener('click', event => {
    const link = event.target.closest('a');
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    const target = new URL(link.href);
    if (target.pathname === location.pathname && target.hash) {
      // A same-page result must dismiss the modal and move keyboard focus to the task.
      event.preventDefault();
      const section = document.getElementById(decodeURIComponent(target.hash.slice(1)));
      if (section) {
        section.setAttribute('tabindex', '-1');
        returnFocus = section;
      }
      dialog.close();
      location.hash = target.hash;
    }
  });
})();
