/* Shared, dependency-free network calculations; also used by the metadata checks. */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.ResearchNetworkModel = factory();
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  const array = value => value == null ? [] : Array.isArray(value) ? value : [value];
  const unique = values => [...new Set(values)];
  const normalize = name => String(name).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]/g, "");
  const splitAuthors = authors => Array.isArray(authors) ? authors : String(authors || "").split(/,\s*(?:and\s+)?|\s+and\s+/).map(s => s.trim()).filter(Boolean);

  function buildModel(data) {
    const students = new Map((data.students || []).map(s => [s.id, s]));
    const institutions = new Map(data.institutions.map(i => [i.id, i]));
    const people = new Map();
    const aliases = new Map();
    const issues = [];
    const selfNames = new Set(data.settings.self_author_names.map(normalize));
    data.collaborators.forEach(entry => {
      const student = students.get(entry.student_id) || {};
      const person = {
        ...student, ...entry,
        name: entry.name || student.name,
        author_names: unique([...array(student.author_names), ...array(entry.author_names)]),
        research_themes: unique([...array(student.research_themes), ...array(entry.research_themes)]),
        grants: array(entry.grants)
      };
      people.set(person.id, person);
      if (person.institution && !institutions.has(person.institution)) issues.push(`Unknown institution: ${person.id} → ${person.institution}`);
      array(person.affiliation_history).forEach(period => {
        if (period.institution && !institutions.has(period.institution)) issues.push(`Unknown historical institution: ${person.id} → ${period.institution}`);
      });
      [...person.author_names, person.name].forEach(name => {
        if (!name) return;
        const key = normalize(name);
        if (aliases.has(key) && aliases.get(key) !== person.id) throw new Error(`Ambiguous author alias: ${name}`);
        aliases.set(key, person.id);
      });
    });

    const publications = new Map();
    data.publications.forEach(entry => {
      // Listed future conference/journal records are included; drafts and submissions are not.
      if (["unpublished", "thesis"].includes(entry.type) || ["draft", "submitted", "in-preparation"].includes(entry.status)) return;
      const authors = splitAuthors(entry.authors);
      if (!authors.some(name => selfNames.has(normalize(name)))) return;
      const authorIds = unique(authors.filter(name => !selfNames.has(normalize(name))).map(name => {
        const key = normalize(name);
        if (aliases.has(key)) return aliases.get(key);
        const id = `unresolved-${key}`;
        if (!people.has(id)) {
          people.set(id, {id, name, active: false, author_names: [name], research_themes: [], grants: []});
          issues.push(`Unresolved co-author: ${name}`);
        }
        return id;
      }));
      const year = Number(entry.year);
      if (!Number.isInteger(year)) { issues.push(`Invalid publication year: ${entry.id}`); return; }
      if (authorIds.length) publications.set(entry.id, {...entry, year, authorIds, research: array(entry.research), grants: array(entry.grants)});
    });
    return {settings: data.settings, people, institutions, publications: [...publications.values()], issues};
  }

  function selectNetwork(model, filter, year = new Date().getFullYear()) {
    const excludedInstitutions = new Set(array(model.settings.excluded_institutions));
    const windowSize = filter === "5" ? 5 : filter === "10" ? 10 : null;
    const startYear = windowSize ? year - windowSize + 1 : null;
    const eligible = model.publications.filter(p => {
      if (startYear && p.year < startYear) return false;
      return p.year <= year || ["conference", "journal", "workshop"].includes(p.type) || ["accepted", "forthcoming"].includes(p.status);
    });
    const selectedPeople = new Map();
    if (filter === "active") {
      model.people.forEach(p => { if (p.active === true) selectedPeople.set(p.id, {...p, publications: []}); });
    }
    eligible.forEach(p => p.authorIds.forEach(id => {
      if (filter === "active" && !selectedPeople.has(id)) return;
      if (!selectedPeople.has(id)) selectedPeople.set(id, {...model.people.get(id), publications: []});
      selectedPeople.get(id).publications.push(p);
    }));

    const groups = new Map();
    const jointPublications = new Set();
    function addToInstitution(person, papers, institutionId) {
      if (excludedInstitutions.has(institutionId)) return;
      const institution = model.institutions.get(institutionId);
      const id = institution ? institution.id : "unverified";
      if (!groups.has(id)) groups.set(id, {id, institution, people: [], publications: new Map(), themes: new Set(), grants: new Set()});
      const group = groups.get(id);
      papers.sort((a, b) => b.year - a.year || a.title.localeCompare(b.title));
      group.people.push({...person, publications: papers, historicalAffiliation: institutionId !== person.institution});
      // Manual themes/funded collaborations supplement publication metadata (especially unpublished work).
      array(person.research_themes).forEach(t => group.themes.add(t));
      array(person.grants).forEach(g => group.grants.add(g));
      papers.forEach(p => {
        group.publications.set(p.id, p);
        jointPublications.add(p.id);
        p.research.forEach(t => group.themes.add(t));
        p.grants.forEach(g => group.grants.add(g));
      });
    }
    selectedPeople.forEach(person => {
      if (filter === "active") { addToInstitution(person, person.publications, person.institution); return; }
      const byAffiliation = new Map();
      person.publications.forEach(paper => {
        const history = array(person.affiliation_history).filter(period => period.institution && period.from <= paper.year && period.to >= paper.year).sort((a, b) => b.from - a.from)[0];
        const institutionId = history ? history.institution : person.institution;
        if (!byAffiliation.has(institutionId)) byAffiliation.set(institutionId, []);
        byAffiliation.get(institutionId).push(paper);
      });
      byAffiliation.forEach((papers, institutionId) => addToInstitution(person, papers, institutionId));
    });
    const institutions = [...groups.values()].sort((a, b) => {
      if (!a.institution) return 1;
      if (!b.institution) return -1;
      return a.institution.country.localeCompare(b.institution.country) || a.institution.city.localeCompare(b.institution.city) || a.institution.name.localeCompare(b.institution.name);
    });
    institutions.forEach(g => g.people.sort((a, b) => a.name.localeCompare(b.name)));
    const mapped = institutions.filter(g => g.institution && Number.isFinite(g.institution.latitude) && Number.isFinite(g.institution.longitude));
    const unlocated = new Set(institutions.filter(g => !mapped.includes(g)).flatMap(g => g.people.map(p => p.id)));
    const visiblePeople = new Set(institutions.flatMap(g => g.people.map(p => p.id)));
    return {filter, year, startYear, institutions, mapped, peopleCount: visiblePeople.size, publicationCount: jointPublications.size, unlocatedCount: unlocated.size, forthcomingCount: eligible.filter(p => p.year > year && jointPublications.has(p.id)).length};
  }
  return {buildModel, selectNetwork, normalize, splitAuthors};
});
