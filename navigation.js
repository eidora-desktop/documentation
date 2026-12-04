// Native details remains usable without JavaScript; only its initial state adapts.
const menu = document.querySelector('.docs-menu');
if (menu) {
  const narrow = window.matchMedia('(max-width: 760px)');
  const adapt = () => { menu.open = !narrow.matches; };
  adapt();
  narrow.addEventListener('change', adapt);
}
