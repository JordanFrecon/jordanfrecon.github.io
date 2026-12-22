const STORAGE_KEY = "theme";
const THEME_ATTR  = "data-theme";
const QUERY_KEY   = "(prefers-color-scheme: dark)";
const PALETTE_STORAGE_KEY = "palette";

const themes = {
  LIGHT: "light",
  DARK: "dark",
};

initTheme();
initPalette();
document.addEventListener("DOMContentLoaded", syncAppearanceControls);

function readAppearancePreference(key) {
  try { return localStorage.getItem(key); } catch { return null; }
}

function saveAppearancePreference(key, value) {
  try { localStorage.setItem(key, value); } catch { /* The controls still work without storage. */ }
}

function initTheme() {
  const savedTheme = readAppearancePreference(STORAGE_KEY);

  if (savedTheme === themes.LIGHT || savedTheme === themes.DARK) {
    // Storage theme
    setTheme(savedTheme);
  } else if (window.matchMedia && window.matchMedia(QUERY_KEY).matches) {
    // system theme
    setTheme(themes.DARK);
  } else {
    // Default theme
    setTheme(themes.LIGHT);
  }

  // Watch for system theme changes
  window.matchMedia?.(QUERY_KEY).addEventListener("change", (e) => {
    const preference = readAppearancePreference(STORAGE_KEY);
    if (preference === themes.LIGHT || preference === themes.DARK) return;
    const newTheme = e.matches ? themes.DARK : themes.LIGHT;
    setTheme(newTheme);
  });
}

function toggleTheme() {
  const theme = getTheme();
  const newTheme = theme === themes.DARK ? themes.LIGHT : themes.DARK;
  setTheme(newTheme);
  saveAppearancePreference(STORAGE_KEY, newTheme);
}

function getTheme() {
  return document.documentElement.getAttribute(THEME_ATTR);
}

function setTheme(value) {
  document.documentElement.setAttribute(THEME_ATTR, value);
  syncAppearanceControls();
}

function initPalette() {
  setPalette(readAppearancePreference(PALETTE_STORAGE_KEY) === "green" ? "green" : "blue");
}

function getPalette() {
  return document.documentElement.getAttribute("data-palette") === "green" ? "green" : "blue";
}

function setPalette(value) {
  document.documentElement.setAttribute("data-palette", value);
  syncAppearanceControls();
}

function togglePalette() {
  const palette = getPalette() === "green" ? "blue" : "green";
  setPalette(palette);
  saveAppearancePreference(PALETTE_STORAGE_KEY, palette);
}

function syncAppearanceControls() {
  const labels = [
    ["theme-toggler", `Switch to ${getTheme() === themes.DARK ? "light" : "dark"} mode`],
    ["palette-toggler", `Switch to ${getPalette() === "green" ? "blue" : "green"} palette`],
  ];
  labels.forEach(([id, label]) => {
    const control = document.getElementById(id);
    if (control) {
      control.setAttribute("aria-label", label);
      control.title = label;
    }
  });
}
