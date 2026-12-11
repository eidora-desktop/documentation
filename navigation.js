// Native disclosures keep the guide navigable without JavaScript.
const menu = document.querySelector('.docs-menu');
if (menu) {
  const narrow = window.matchMedia('(max-width: 760px)');
  const nav = menu.querySelector('nav');
  const current = nav.querySelector('[aria-current="page"]');
  const revealCurrent = () => {
    if (!menu.open || !current || !current.getClientRects().length) return;
    const bounds = nav.getBoundingClientRect();
    const link = current.getBoundingClientRect();
    if (link.top < bounds.top || link.bottom > bounds.bottom) {
      // Show the group heading when it fits, without scrolling the article.
      const group = current.closest('.workspace-nav') || current;
      nav.scrollTop += Math.max(group.getBoundingClientRect().top - bounds.top,
                                link.bottom - bounds.bottom + 6);
    }
  };
  const adapt = () => { menu.open = !narrow.matches; };
  adapt();
  revealCurrent();
  menu.addEventListener('toggle', revealCurrent);
  narrow.addEventListener('change', adapt);
}

// Old section bookmarks also work as ordinary links without JavaScript.
const movedSections = document.querySelector('.moved-sections');
if (movedSections) {
  const followBookmark = () => {
    const target = document.getElementById(location.hash.slice(1));
    if (target && movedSections.contains(target)) location.replace(target.href);
  };
  followBookmark();
  window.addEventListener('hashchange', followBookmark);
}
