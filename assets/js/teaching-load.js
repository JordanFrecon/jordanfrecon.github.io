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

  const languageButtons = [...root.querySelectorAll('[data-course-language]')];
  const courseTitles = [...root.querySelectorAll('[data-course-title-language]')];
  const showLanguage = language => {
    courseTitles.forEach(title => { title.hidden = title.dataset.courseTitleLanguage !== language; });
    languageButtons.forEach(button => {
      button.setAttribute('aria-pressed', String(button.dataset.courseLanguage === language));
    });
  };
  let savedLanguage = 'en';
  try { if (window.localStorage.getItem('teaching-load-language') === 'fr') savedLanguage = 'fr'; } catch { /* Use English by default. */ }
  showLanguage(savedLanguage);
  languageButtons.forEach(button => button.addEventListener('click', () => {
    const language = button.dataset.courseLanguage;
    showLanguage(language);
    try { window.localStorage.setItem('teaching-load-language', language); } catch { /* The switch still works. */ }
  }));

  select.addEventListener('change', () => {
    if (!hasYear(select.value)) return;
    showYear(select.value);
    try { window.history.replaceState(null, '', `#${select.value}`); } catch { /* Year selection still works. */ }
  });
  window.addEventListener('hashchange', () => {
    if (hasYear(yearFromHash())) showYear(yearFromHash());
  });
})();
