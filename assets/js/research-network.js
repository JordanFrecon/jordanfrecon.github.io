(function () {
  "use strict";
  const root = document.querySelector("[data-research-network]");
  if (!root || !window.ResearchNetworkModel) return;
  const data = JSON.parse(root.querySelector("[data-network-data]").textContent);
  const model = ResearchNetworkModel.buildModel(data);
  const list = root.querySelector("[data-network-list]");
  const status = root.querySelector("[data-network-status]");
  const filters = [...root.querySelectorAll("[data-network-filter]")];
  const themes = new Map(data.themes.map(t => [t.id, t]));
  const grants = new Map(data.grants.map(g => [g.id, g]));
  let state, selectedId = null, map = null, mapUnavailable = false;

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text != null) node.textContent = text;
    return node;
  }
  function link(label, url, className = "") {
    const node = element("a", className, label);
    if (/^(https?:\/\/|\/)/i.test(url || "")) node.href = url;
    return node;
  }
  function plural(count, word) { return `${count} ${word}${count === 1 ? "" : "s"}`; }
  function locationPin() {
    const namespace = "http://www.w3.org/2000/svg";
    const icon = document.createElementNS(namespace, "svg");
    const attributes = {viewBox: "0 0 24 24", width: "16", height: "16", fill: "none", stroke: "currentColor", "stroke-width": "1.75", "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": "true", focusable: "false"};
    Object.entries(attributes).forEach(([key, value]) => icon.setAttribute(key, value));
    const outline = document.createElementNS(namespace, "path");
    outline.setAttribute("d", "M20 10c0 6-8 12-8 12S4 16 4 10a8 8 0 1 1 16 0Z");
    const centre = document.createElementNS(namespace, "circle");
    centre.setAttribute("cx", "12"); centre.setAttribute("cy", "10"); centre.setAttribute("r", "2.5");
    icon.append(outline, centre);
    return icon;
  }
  function groupHeading(group) { return group.institution ? group.institution.name : "Affiliation to confirm"; }
  function groupLocation(group) { return group.institution ? `${group.institution.city}, ${group.institution.country}` : "These collaborators remain in the list without an unverified map location."; }
  function publicationDetails(person) {
    const details = element("details", "network-person-papers");
    details.append(element("summary", "", plural(person.publications.length, "joint publication")));
    const papers = element("ol");
    person.publications.forEach(p => {
      const item = element("li");
      item.append(link(p.title, p.url), document.createTextNode(` (${p.year}${p.year > state.year ? "; forthcoming" : ""})`));
      papers.append(item);
    });
    details.append(papers);
    return details;
  }
  function renderList() {
    list.replaceChildren();
    state.institutions.forEach(group => {
      const section = element("section", "network-institution");
      section.id = `network-institution-${group.id}`;
      section.dataset.networkInstitution = group.id;
      section.tabIndex = -1;
      section.setAttribute("aria-labelledby", `${section.id}-title`);
      const header = element("div", "network-institution-header");
      const title = element("h3", "network-institution-name");
      title.id = `${section.id}-title`;
      if (group.institution) title.append(link(groupHeading(group), group.institution.website, "no-underline"));
      else title.textContent = groupHeading(group);
      header.append(title);
      if (!mapUnavailable && state.mapped.includes(group)) {
        const locate = element("button", "publication-action network-locate");
        locate.append(locationPin());
        locate.type = "button";
        locate.title = "Locate on map";
        locate.setAttribute("aria-label", `Locate ${groupHeading(group)} on the map`);
        locate.setAttribute("aria-pressed", String(group.id === selectedId));
        locate.addEventListener("click", () => {
          selectInstitution(group.id, false);
          if (map) { map.reveal(group.id); root.querySelector(".network-map").scrollIntoView({block: "center"}); map.focusMarker(group.id); }
        });
        header.append(locate);
      }
      section.append(header, element("p", "network-location", groupLocation(group)));
      const peopleList = element("ul", "network-collaborators");
      group.people.forEach(person => {
        const row = element("li", "network-collaborator");
        row.dataset.collaboratorId = person.id;
        row.append(person.website ? link(person.name, person.website, "network-person-name") : element("span", "network-person-name", person.name));
        if (person.historicalAffiliation) row.append(element("span", "network-unverified", " · Historical affiliation"));
        if (person.publications.length) row.append(publicationDetails(person));
        else row.append(element("span", "network-no-papers", "Joint work in progress"));
        peopleList.append(row);
      });
      section.append(peopleList);
      if (group.themes.size) {
        const bubbles = element("ul", "people-themes");
        bubbles.setAttribute("aria-label", "Shared research themes");
        group.themes.forEach(id => {
          const theme = themes.get(id);
          if (!theme) return;
          const item = element("li");
          item.append(link(theme.name, theme.url, "people-theme badge badge-pill text-primary border border-primary no-underline"));
          bubbles.append(item);
        });
        if (bubbles.children.length) section.append(bubbles);
      }
      if (group.grants.size) {
        const associated = element("p", "network-grants", "Associated funded projects: ");
        group.grants.forEach(id => {
          const grant = grants.get(id);
          if (!grant) return;
          const duplicateName = data.grants.filter(g => g.name === grant.name).length > 1;
          associated.append(link(`${grant.name}${duplicateName ? ` (${grant.start})` : ""}`, grant.url));
        });
        if (associated.children.length) section.append(associated);
      }
      list.append(section);
    });
    if (!state.peopleCount) list.append(element("p", "network-unverified", "No collaborations are listed for this period yet."));
  }
  function selectInstitution(id, scroll) {
    selectedId = id;
    list.querySelectorAll("[data-network-institution]").forEach(section => {
      const selected = section.dataset.networkInstitution === id;
      section.classList.toggle("is-selected", selected);
      section.querySelector(".network-locate")?.setAttribute("aria-pressed", String(selected));
    });
    if (map) map.select(id);
    if (scroll) {
      const section = document.getElementById(`network-institution-${id}`);
      section?.scrollIntoView({block: "start"});
      section?.focus({preventScroll: true});
    }
  }
  function changeFilter(filter) {
    state = ResearchNetworkModel.selectNetwork(model, filter);
    selectedId = null;
    filters.forEach(button => button.setAttribute("aria-pressed", String(button.dataset.networkFilter === filter)));
    let period = filter === "active" ? "Active collaborations" : filter === "all" ? "All time" : `${state.startYear}–${state.year}`;
    let description = `${period} · ${plural(state.peopleCount, "collaborator")} · ${plural(state.mapped.length, "mapped institution")} · ${plural(state.publicationCount, "joint publication")}`;
    if (state.forthcomingCount) description += ` (including ${state.forthcomingCount} forthcoming)`;
    if (state.unlocatedCount) description += ` · ${state.unlocatedCount} awaiting affiliation confirmation`;
    status.textContent = description;
    renderList();
    if (map) map.update(state);
    root.querySelector("[data-network-weight-note]").textContent = filter === "active" ? "· Connections indicate ongoing collaboration." : "· Line width reflects unique joint publications.";
  }
  filters.forEach(button => button.addEventListener("click", () => changeFilter(button.dataset.networkFilter)));
  root.querySelector(".network-filters").hidden = false;
  changeFilter("active");

  // The text list and filters remain usable if the map or its local asset fails.
  const message = root.querySelector("[data-network-map-message]");
  message.hidden = false;
  message.textContent = "Loading collaboration map…";
  Promise.resolve().then(() => {
    if (!window.d3?.geoNaturalEarth1) throw new Error("Geographic library unavailable");
    return fetch(root.dataset.worldUrl).then(response => { if (!response.ok) throw new Error("Map asset unavailable"); return response.json(); });
  }).then(world => {
    root.querySelector(".network-map").hidden = false;
    map = new CollaborationMap(root, world, model.institutions.get(model.settings.home_institution), id => selectInstitution(id, true));
    message.hidden = true;
    map.update(state);
  }).catch(() => {
    mapUnavailable = true;
    root.querySelector(".network-map").hidden = true;
    message.textContent = "The map is unavailable. All collaborators and publication links are still accessible below.";
    renderList();
  });

  function CollaborationMap(container, world, home, onSelect) {
    const svg = container.querySelector(".network-map-svg");
    const figure = container.querySelector(".network-map");
    const tooltip = container.querySelector(".network-tooltip");
    const namespace = "http://www.w3.org/2000/svg";
    let width, height;
    const projection = d3.geoNaturalEarth1().rotate([-20, 0]);
    const path = d3.geoPath(projection);
    let homePoint;
    const viewport = svgNode("g");
    const countries = svgNode("g", {"aria-hidden": "true"});
    measure();
    const lines = svgNode("g", {"aria-hidden": "true"});
    const markers = svgNode("g");
    viewport.append(countries, lines, markers);
    svg.append(viewport);
    let transform = {k: 1, x: 0, y: 0}, nodes = new Map(), selected = null, network, panEnabled = false, drag = null;

    function svgNode(tag, attributes = {}) {
      const node = document.createElementNS(namespace, tag);
      Object.entries(attributes).forEach(([key, value]) => node.setAttribute(key, value));
      return node;
    }
    function measure() {
      width = Math.max(260, svg.clientWidth);
      height = Math.max(300, Math.min(440, width * .5));
      svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
      projection.fitExtent([[10, 10], [width - 10, height - 10]], world);
      homePoint = projection([home.longitude, home.latitude]);
      countries.replaceChildren();
      world.features.forEach(feature => countries.append(svgNode("path", {d: path(feature), class: "network-land"})));
    }
    function applyTransform() {
      viewport.setAttribute("transform", `translate(${transform.x},${transform.y}) scale(${transform.k})`);
      const placed = [];
      // City-level markers can be very close in Europe. Keep every institution reachable,
      // with a short neutral leader back to its geographic position when displaced.
      const ordered = [...nodes.values()].sort((a, b) => Number(b.institution.id === home.id) - Number(a.institution.id === home.id));
      ordered.forEach(entry => {
        const anchor = entry.point.map((v, i) => v * transform.k + (i ? transform.y : transform.x));
        let screen = anchor;
        const spacing = width < 575 ? 42 : 28;
        const clear = p => placed.every(q => Math.hypot(p[0] - q[0], p[1] - q[1]) >= spacing);
        for (let radius = spacing + 2; !clear(screen) && radius <= 140; radius += 18) {
          for (let step = 0; step < 12; step++) {
            const angle = -Math.PI / 2 + step * Math.PI / 6;
            const candidate = [anchor[0] + Math.cos(angle) * radius, anchor[1] + Math.sin(angle) * radius];
            if (clear(candidate) && candidate[0] > 15 && candidate[0] < width - 15 && candidate[1] > 15 && candidate[1] < height - 15) { screen = candidate; break; }
          }
        }
        placed.push(screen);
        const point = [(screen[0] - transform.x) / transform.k, (screen[1] - transform.y) / transform.k];
        entry.marker.setAttribute("transform", `translate(${point[0]},${point[1]}) scale(${1 / transform.k})`);
        entry.leader.setAttribute("d", `M${entry.point[0]},${entry.point[1]} L${point[0]},${point[1]}`);
        entry.leader.style.display = Math.hypot(screen[0] - anchor[0], screen[1] - anchor[1]) < 2 ? "none" : "";
        if (entry.line) {
          const dx = point[0] - homePoint[0], dy = point[1] - homePoint[1];
          const bend = Math.min(70 / transform.k, Math.max(10 / transform.k, Math.hypot(dx, dy) * .2));
          entry.line.setAttribute("d", `M${homePoint[0]},${homePoint[1]} Q${(homePoint[0] + point[0]) / 2},${(homePoint[1] + point[1]) / 2 - bend} ${point[0]},${point[1]}`);
        }
      });
      hideTooltip();
    }
    function hideTooltip() {
      tooltip.hidden = true;
      nodes.forEach(({marker}) => marker.removeAttribute("aria-describedby"));
    }
    function fit() {
      const points = [homePoint, ...[...nodes.values()].map(n => n.point)];
      const xs = points.map(p => p[0]), ys = points.map(p => p[1]);
      const minX = Math.min(...xs), maxX = Math.max(...xs), minY = Math.min(...ys), maxY = Math.max(...ys);
      const k = Math.min(7, .78 * width / Math.max(70, maxX - minX), .72 * height / Math.max(55, maxY - minY));
      transform = {k, x: width / 2 - k * (minX + maxX) / 2, y: height / 2 - k * (minY + maxY) / 2};
      applyTransform();
    }
    function zoom(factor) {
      const k = Math.max(1, Math.min(16, transform.k * factor));
      const ratio = k / transform.k;
      transform = {k, x: width / 2 - (width / 2 - transform.x) * ratio, y: height / 2 - (height / 2 - transform.y) * ratio};
      applyTransform();
    }
    function showTooltip(id) {
      const entry = nodes.get(id);
      const group = network.institutions.find(g => g.id === id);
      tooltip.replaceChildren(element("strong", "", entry.institution.name), element("span", "", `${entry.institution.city}, ${entry.institution.country}`));
      tooltip.append(element("span", "", group ? group.people.map(p => p.name).join(", ") : "Home institution"));
      tooltip.hidden = false;
      entry.marker.setAttribute("aria-describedby", "network-tooltip");
      const bounds = figure.getBoundingClientRect(), markerBounds = entry.marker.getBoundingClientRect();
      tooltip.style.left = `${Math.max(12, Math.min(bounds.width - tooltip.offsetWidth - 12, markerBounds.x - bounds.x + markerBounds.width / 2 - tooltip.offsetWidth / 2))}px`;
      const below = markerBounds.bottom - bounds.top + 10;
      tooltip.style.top = `${Math.max(8, below + tooltip.offsetHeight < bounds.height ? below : markerBounds.top - bounds.top - tooltip.offsetHeight - 10)}px`;
    }
    function update(next) {
      network = next;
      selected = null;
      hideTooltip();
      markers.replaceChildren(); lines.replaceChildren(); nodes = new Map();
      const institutions = new Map(next.mapped.map(group => [group.id, group.institution]));
      institutions.set(home.id, home);
      institutions.forEach(institution => {
        const point = projection([institution.longitude, institution.latitude]);
        const group = next.mapped.find(g => g.id === institution.id);
        let line;
        if (institution.id !== home.id) {
          const dx = point[0] - homePoint[0], dy = point[1] - homePoint[1];
          const bend = Math.min(70, Math.max(10, Math.hypot(dx, dy) * .2));
          line = svgNode("path", {class: "network-connection", d: `M${homePoint[0]},${homePoint[1]} Q${(homePoint[0] + point[0]) / 2},${(homePoint[1] + point[1]) / 2 - bend} ${point[0]},${point[1]}`, "stroke-width": next.filter === "active" ? 1.6 : Math.min(3.8, 1 + .65 * Math.sqrt(group.publications.size))});
          lines.append(line);
        }
        const marker = svgNode("g", {class: "network-marker", tabindex: "0", role: "button", "data-map-institution": institution.id, "aria-pressed": "false", "aria-label": `${institution.name}, ${institution.city}, ${institution.country}. ${group ? "Show collaborators." : "Home institution reference."}`});
        marker.append(svgNode("circle", {r: 17, class: "network-marker-hit"}), svgNode("circle", {r: 10, class: "network-marker-ring"}));
        if (institution.id === home.id) {
          marker.append(svgNode("path", {d: "M0,-7 L7,0 L0,7 L-7,0Z", class: "network-marker-dot"}));
        } else marker.append(svgNode("circle", {r: 5, class: "network-marker-dot"}));
        const activate = () => { if (group) onSelect(institution.id); else showTooltip(institution.id); };
        marker.addEventListener("click", activate);
        marker.addEventListener("keydown", event => {
          if (["Enter", " "].includes(event.key)) { event.preventDefault(); activate(); }
          if (event.key === "Escape") { event.stopPropagation(); hideTooltip(); }
        });
        marker.addEventListener("pointerenter", () => showTooltip(institution.id));
        marker.addEventListener("pointerleave", hideTooltip);
        marker.addEventListener("focus", () => showTooltip(institution.id));
        marker.addEventListener("blur", hideTooltip);
        const leader = svgNode("path", {class: "network-marker-leader", "aria-hidden": "true"});
        lines.append(leader);
        markers.append(marker);
        nodes.set(institution.id, {marker, line, leader, point, institution});
      });
      fit();
    }
    function select(id) {
      selected = id;
      nodes.forEach((entry, key) => {
        entry.marker.classList.toggle("is-selected", key === selected);
        entry.marker.setAttribute("aria-pressed", String(key === selected));
        entry.line?.classList.toggle("is-selected", key === selected);
      });
      hideTooltip();
    }
    function reveal(id) {
      const point = nodes.get(id)?.point;
      if (!point) return;
      const [x, y] = point.map((v, i) => v * transform.k + (i ? transform.y : transform.x));
      if (x < 30 || x > width - 30 || y < 30 || y > height - 30) {
        transform.x = width / 2 - point[0] * transform.k;
        transform.y = height / 2 - point[1] * transform.k;
        applyTransform();
      }
    }
    const panButton = container.querySelector('[data-map-action="pan"]');
    container.querySelectorAll("[data-map-action]").forEach(button => button.addEventListener("click", () => {
      switch (button.dataset.mapAction) {
        case "in": zoom(1.35); break;
        case "out": zoom(1 / 1.35); break;
        case "reset": fit(); break;
        case "pan":
          panEnabled = !panEnabled;
          panButton.setAttribute("aria-pressed", String(panEnabled));
          svg.classList.toggle("is-panning", panEnabled);
          break;
      }
    }));
    svg.addEventListener("keydown", event => {
      if (event.target !== svg) return;
      if (["+", "="].includes(event.key)) zoom(1.35);
      else if (event.key === "-") zoom(1 / 1.35);
      else if (["0", "Home"].includes(event.key)) fit();
      else if (event.key === "Escape") hideTooltip();
      else if (event.key.startsWith("Arrow")) {
        transform.x += event.key === "ArrowLeft" ? 35 : event.key === "ArrowRight" ? -35 : 0;
        transform.y += event.key === "ArrowUp" ? 35 : event.key === "ArrowDown" ? -35 : 0;
        applyTransform();
      } else return;
      event.preventDefault();
    });
    svg.addEventListener("pointerdown", event => {
      if (!panEnabled || event.button !== 0 || event.target.closest(".network-marker")) return;
      const bounds = svg.getBoundingClientRect();
      drag = {x: event.clientX, y: event.clientY, tx: transform.x, ty: transform.y, ratio: Math.max(width / bounds.width, height / bounds.height)};
      svg.setPointerCapture(event.pointerId);
      svg.classList.add("is-dragging");
    });
    svg.addEventListener("pointermove", event => {
      if (!drag) return;
      transform.x = drag.tx + (event.clientX - drag.x) * drag.ratio;
      transform.y = drag.ty + (event.clientY - drag.y) * drag.ratio;
      applyTransform();
    });
    function endDrag() { drag = null; svg.classList.remove("is-dragging"); }
    svg.addEventListener("pointerup", endDrag);
    svg.addEventListener("pointercancel", endDrag);
    window.addEventListener("resize", () => {
      hideTooltip();
      if (Math.abs(svg.clientWidth - width) > 1) { const previous = selected; measure(); update(network); if (previous) select(previous); }
    });
    this.update = update;
    this.select = select;
    this.reveal = reveal;
    this.focusMarker = id => nodes.get(id)?.marker.focus({preventScroll: true});
  }
})();
