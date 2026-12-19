(() => {
  const root = document.querySelector('[data-teaching-load]');
  if (!root) return;
  const select = root.querySelector('#teaching-load-year');
  const sections = [...root.querySelectorAll('[data-load-year]')];
  if (!select || !sections.length) return;

  const hasYear = year => sections.some(section => section.dataset.loadYear === year);
  const showYear = year => {
    select.value = year;
    sections.forEach(section => { section.hidden = section.dataset.loadYear !== year; });
  };
  const yearFromHash = () => window.location.hash.slice(1);
  showYear(hasYear(yearFromHash()) ? yearFromHash() : select.value);
  root.querySelector('[data-load-controls]').hidden = false;

  select.addEventListener('change', () => {
    if (!hasYear(select.value)) return;
    showYear(select.value);
    try { window.history.replaceState(null, '', `#${select.value}`); } catch { /* Year selection still works. */ }
  });
  window.addEventListener('hashchange', () => {
    if (hasYear(yearFromHash())) showYear(yearFromHash());
  });
})();
