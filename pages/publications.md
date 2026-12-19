---
layout: page
title: Publications
permalink: /publications/
weight: 5
---

{% include publications/sort.html publications=site.publications %}
{% assign publications = sorted_publications %}
{% assign publication_years = publications | group_by: "year" %}
{% assign publication_types = "preprint,conference,journal,workshop,thesis,unpublished" | split: "," %}

<div class="publications-page" data-publication-catalog>
  <header class="publications-header">
    <h1 class="publications-title">Publications</h1>
    <p class="publications-intro">Research in machine learning, optimization and signal processing.</p>
    {% include publications/authors-note.html publications=publications %}
  </header>

  <div class="publications-controls">
    <label class="publication-search-label" for="publication-search">Search publications</label>
    <input class="publication-search" id="publication-search" type="search" placeholder="Search by title, author, venue or year…" autocomplete="off" aria-controls="publication-results">
    <div class="publication-filters" role="group" aria-label="Filter by publication type">
      <button class="publication-filter" type="button" data-publication-type="all" aria-pressed="true" aria-controls="publication-results">All</button>
      {% for type in publication_types %}
        {% assign type_present = false %}
        {% for publication in publications %}
          {% include publications/resolve-venue.html publication=publication %}
          {% if publication_type == type %}{% assign type_present = true %}{% break %}{% endif %}
        {% endfor %}
        {% if type_present %}
          <button class="publication-filter" type="button" data-publication-type="{{ type }}" aria-pressed="false" aria-controls="publication-results">{% case type %}{% when "preprint" %}Preprints{% when "conference" %}Conferences{% when "journal" %}Journals{% when "workshop" %}Workshops{% when "thesis" %}Thesis{% when "unpublished" %}Upcoming{% endcase %}</button>
        {% endif %}
      {% endfor %}
    </div>
  </div>

  <div class="publications-status">
    <p data-publication-count role="status" aria-live="polite" aria-atomic="true">{{ publications.size }} publications</p>
    <button class="publication-reset" type="button" data-publication-reset hidden>Reset filters</button>
  </div>

  <div id="publication-results">
    {% for group in publication_years %}
      <section class="publication-year" data-publication-year aria-labelledby="publication-year-{{ group.name }}">
        <h2 class="publication-year-heading" id="publication-year-{{ group.name }}">{{ group.name }}</h2>
        <ol class="publication-rows">
          {% for publication in group.items %}
            {% include publications/catalog-item.html publication=publication %}
          {% endfor %}
        </ol>
      </section>
    {% endfor %}
    <p class="publications-empty" data-publication-empty hidden>No publications match your search. Try another term or reset the filters.</p>
  </div>
</div>

<script src="{{ '/assets/js/publications.js' | relative_url }}" defer></script>
