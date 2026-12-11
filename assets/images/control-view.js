// Show all marks when they fit, otherwise start with the first action.
// Recalculate when the available width changes, including device rotation.
const viewer = document.querySelector('.control-scroll');
const { first, start, end } = viewer.dataset;
let lastWidth;
function centerControls() {
  if (lastWidth === viewer.clientWidth) return;
  lastWidth = viewer.clientWidth;
  const center = end - start + 8 <= lastWidth
    ? (Number(start) + Number(end)) / 2
    : Number(first);
  const inset = parseFloat(getComputedStyle(viewer).paddingLeft);
  viewer.scrollLeft = center + inset - lastWidth / 2;
}

centerControls();
window.addEventListener('resize', centerControls);
