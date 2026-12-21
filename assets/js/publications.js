(() => {
  const normalize = (text) => text.normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "").toLowerCase();

  document.querySelectorAll("[data-publication-catalog], [data-publication-list]").forEach((catalog) => {
    if (catalog.dataset.publicationsInitialized) return;
    catalog.dataset.publicationsInitialized = "true";
    const loadCitation = async (panel) => {
      if (!panel.dataset.citationUrl || panel.dataset.citationLoaded) return;
      panel.dataset.citationLoaded = "loading";
      try {
        const response = await fetch(panel.dataset.citationUrl);
        if (!response.ok) throw new Error("Citation unavailable");
        panel.querySelector("code").textContent = await response.text();
        panel.dataset.citationLoaded = "true";
        const copy = panel.querySelector("[data-publication-copy]");
        if (copy) copy.disabled = false;
      } catch {
        panel.querySelector("code").textContent = "Could not load the citation. Use the download link below.";
        delete panel.dataset.citationLoaded;
      }
    };

    // Abstract and BibTeX panels also work in lists without search controls.
    catalog.addEventListener("click", async (event) => {
      const toggle = event.target.closest("[data-publication-toggle]");
      if (toggle) {
        const panel = document.getElementById(toggle.getAttribute("aria-controls"));
        if (!panel) return;
        panel.hidden = !panel.hidden;
        toggle.setAttribute("aria-expanded", String(!panel.hidden));
        if (!panel.hidden) loadCitation(panel);
      }
      const copy = event.target.closest("[data-publication-copy]");
      if (copy && !copy.disabled) {
        const panel = copy.closest("[data-citation-url]");
        if (!panel || panel.dataset.citationLoaded !== "true") return;
        const text = panel.querySelector("code").textContent;
        const status = panel.querySelector("[data-citation-status]");
        status.textContent = "";
        copy.disabled = true;
        try {
          try {
            if (!navigator.clipboard?.writeText) throw new Error("Clipboard unavailable");
            await navigator.clipboard.writeText(text);
          } catch {
            // Support browsers or contexts that restrict the Clipboard API.
            const field = document.createElement("textarea");
            field.value = text;
            field.style.cssText = "position:fixed;top:-9999px;opacity:0";
            document.body.appendChild(field);
            try {
              field.select();
              if (!document.execCommand("copy")) throw new Error("Copy unavailable");
            } finally {
              field.remove();
            }
          }
          status.textContent = "Copied to clipboard.";
        } catch {
          status.textContent = "Could not copy. Select the citation text to copy it.";
        } finally {
          copy.disabled = false;
          copy.focus({ preventScroll: true });
        }
      }
    });
    if (!catalog.matches("[data-publication-catalog]")) return;

    const search = catalog.querySelector(".publication-search");
    const filters = [...catalog.querySelectorAll("[data-publication-type]")];
    const rows = [...catalog.querySelectorAll("[data-publication-row]")];
    const years = [...catalog.querySelectorAll("[data-publication-year]")];
    const count = catalog.querySelector("[data-publication-count]");
    const empty = catalog.querySelector("[data-publication-empty]");
    const reset = catalog.querySelector("[data-publication-reset]");
    const index = new Map(rows.map((row) => [row, normalize(row.dataset.search)]));
    let activeType = "all";

    const update = () => {
      const terms = normalize(search.value).trim().split(/\s+/).filter(Boolean);
      let matches = 0;
      rows.forEach((row) => {
        const visible = (activeType === "all" || row.dataset.type === activeType)
          && terms.every((term) => index.get(row).includes(term));
        row.hidden = !visible;
        if (visible) matches += 1;
      });
      years.forEach((year) => {
        year.hidden = ![...year.querySelectorAll("[data-publication-row]")]
          .some((row) => !row.hidden);
      });
      filters.forEach((filter) => {
        filter.setAttribute("aria-pressed", String(filter.dataset.publicationType === activeType));
      });
      const filtered = terms.length > 0 || activeType !== "all";
      count.textContent = filtered
        ? `${matches} of ${rows.length} publications`
        : `${rows.length} publications`;
      empty.hidden = matches !== 0;
      reset.hidden = !filtered;
    };

    search.addEventListener("input", update);
    catalog.addEventListener("click", (event) => {
      const filter = event.target.closest("[data-publication-type]");
      if (filter) {
        activeType = filter.dataset.publicationType;
        update();
      }
      if (event.target.closest("[data-publication-reset]")) {
        search.value = "";
        activeType = "all";
        update();
        search.focus();
      }
    });
    update();
  });
})();
