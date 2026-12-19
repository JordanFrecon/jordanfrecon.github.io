---
layout: page
title: Grants
permalink: /grants/
weight: 3
---

<h1>Grants</h1>

<p class="grants-intro">
  Since my appointment as a tenured faculty member, I have led
  (<span class="grant-tag grant--lead">PI</span>) or co-led
  (<span class="grant-tag grant--co">Co-PI</span>) several research grants.
  I am very grateful to all my colleagues who have invited me to contribute my expertise
  to their projects (<span class="grant-tag grant--part">Partner</span>).
</p>

{% assign current_year = site.time | date: "%Y" | plus: 0 %}
{% assign grants = site.grants | sort: "start" | reverse %}
{% assign pi_grants = grants | where: "role", "PI" %}
{% assign co_pi_grants = grants | where: "role", "Co-PI" %}
{% assign partner_grants = grants | where: "role", "Partner" %}
{% assign present_grants = pi_grants | concat: co_pi_grants | concat: partner_grants %}
{% assign grant_groups = "Present,Past" | split: "," %}
{% for group in grant_groups %}
<section class="grants-section" aria-labelledby="grants-{{ group | downcase }}">
<h2 class="grants-section-title" id="grants-{{ group | downcase }}">{{ group }}</h2>
<div class="grants-grid">
{% assign group_grants = grants %}
{% if group == "Present" %}{% assign group_grants = present_grants %}{% endif %}
{% for g in group_grants %}

  {% assign end_year = g.end | plus: 0 %}
  {% assign is_past = false %}
  {% if g.end and end_year <= current_year %}
    {% assign is_past = true %}
  {% endif %}
  {% if group == "Present" and is_past %}{% continue %}{% endif %}
  {% if group == "Past" and is_past == false %}{% continue %}{% endif %}

  {%- assign role_lc = g.role | downcase | strip -%}
  {%- if role_lc == "pi" or role_lc contains "lead" -%}
    {%- assign grant_class = "grant--lead" -%}
  {%- elsif role_lc contains "co" -%}
    {%- assign grant_class = "grant--co" -%}
  {%- else -%}
    {%- assign grant_class = "grant--part" -%}
  {%- endif -%}

  <a class="grant-card no-underline {{ grant_class }}{% if g.logo %} grant-card--with-logo{% endif %}" href="{{ g.url | relative_url }}">
    {% if g.logo %}
      <div class="grant-logo">
        <img src="{{ g.logo | relative_url }}" alt="{{ g.logo_alt | default: '' | escape }}" loading="lazy">
      </div>
    {% endif %}
    <div class="grant-body">
      <div class="grant-content">
        <h3 class="grant-title">{{ g.title }}</h3>

        {% if g.subtitle %}<p class="grant-subtitle">{{ g.subtitle }}</p>{% endif %}

        <div class="grant-details">
          <div class="grant-tags">
            {% if g.funder %}<span class="grant-funder">{{ g.funder }}</span>{% endif %}
            {% if g.role %}<span class="grant-tag">{{ g.role }}</span>{% endif %}
          </div>

          {% if g.leader %}
            <div class="grant-meta">
              <span class="meta-label">Leader</span>
              <span class="meta-value">{{ g.leader }}</span>
            </div>
          {% endif %}

          {% if g.co_leaders and g.co_leaders.size > 0 %}
            <div class="grant-meta">
              <span class="meta-label">
                {% if g.co_leaders.size == 1 %}Co-leader{% else %}Co-leaders{% endif %}
              </span>
              <span class="meta-value">{{ g.co_leaders | join: ", " }}</span>
            </div>
          {% endif %}
        </div>

        {% if g.description %}<p class="grant-desc">{{ g.description | escape }}</p>{% endif %}
      </div>
    </div>
    <div class="grant-footer">
      <span>{{ g.start }}{% if g.end %}–{{ g.end }}{% endif %}</span>
      {% if g.amount %}<span class="grant-amount">{{ g.amount }}</span>{% endif %}
    </div>
  </a>

{% endfor %}
</div>
</section>
{% endfor %}

