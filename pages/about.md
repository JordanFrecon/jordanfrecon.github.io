---
layout: page
title: About
permalink: /about/
weight: 7
---

{% assign current_appointment = site.data.timeline | where: 'id', site.data.profile.current_appointment | first %}
{% assign current_role = current_appointment.title | split: ',' | first %}
{% assign teaching_institution = current_appointment.details | where: 'label', 'Teaching institution' | first %}
{% assign research_team = current_appointment.details | where: 'label', 'Team' | first %}
{% assign research_laboratory = current_appointment.details | where: 'label', 'Laboratory' | first %}
{% assign external_appointment = site.data.timeline | where: 'id', 'iit-external-2021' | first %}
{% assign external_role = external_appointment.title | split: ',' | first | downcase %}
{% assign external_laboratory = external_appointment.details | where: 'label', 'Laboratory' | first %}
{% assign external_team = external_appointment.details | where: 'label', 'Team' | first %}
{% assign iit_postdoc = site.data.timeline | where: 'id', 'iit-postdoc-2017' | first %}
{% assign litis_postdoc = site.data.timeline | where: 'id', 'litis-2020' | first %}
{% assign litis_institution = litis_postdoc.details | where: 'label', 'Institution' | first %}
{% assign phd = site.data.timeline | where: 'id', 'phd-ens-lyon-2013' | first %}

# **About me**

Hi I am **{{ site.author.name }}** :wave:,<br><br>
I am currently an {{ current_role | downcase }} in {{ site.data.profile.field | downcase }}. I teach at {{ teaching_institution.parts | first }} ({{ teaching_institution.parts | slice: 1, 2 | join: ', ' }}) and I conduct my research within the <a href="{{ research_team.url }}">{{ research_team.value }} project-team</a> ({{ research_laboratory.short_name | default: research_laboratory.value }}).<br><br>
Previously, I was a postdoctoral researcher at the LITIS group ({{ litis_institution.value }}) working with <a href="http://asi.insa-rouen.fr/enseignants/~scanu/" target="_blank">Stéphane Canu</a> and <a href="https://gasso.pages.insa-rouen.fr/home/">Gilles Gasso</a>. In {{ external_appointment.from }}, I benefited from an {{ external_role }} position at the {{ external_laboratory.value }} in the {{ external_team.value | remove: ' (CSML)' }} group directed by <a href="https://www.iit.it/it/people/massimiliano-pontil" target="_blank">Massimiliano Pontil</a> where I used to work as a postdoctoral researcher from {{ iit_postdoc.from }} to {{ iit_postdoc.to }}. I defended my {{ phd.degree }} at the Ecole Normale Supérieure de Lyon (ENS de Lyon) on October 11th 2016, under the supervision of <a href="http://perso.ens-lyon.fr/patrice.abry/" target="_blank">Patrice Abry</a> and <a href="http://perso.ens-lyon.fr/nelly.pustelnik/" target="_blank">Nelly Pustelnik</a>.

<p class="about-cv-download">
  <a class="about-cv-button no-underline" href="{{ site.data.profile.cv_pdf | relative_url }}" target="_blank" rel="noopener noreferrer" aria-label="View full CV (PDF, opens in a new tab)"><svg class="about-cv-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M8 13h8M8 17h5"/></svg><span>Full CV <span class="about-cv-format">(PDF)</span></span></a>
  <a class="about-cv-button no-underline" href="{{ site.data.profile.short_cv_pdf | relative_url }}" target="_blank" rel="noopener noreferrer" aria-label="View short CV (PDF, two pages maximum, opens in a new tab)"><svg class="about-cv-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M8 13h8M8 17h5"/></svg><span>Short CV <span class="about-cv-format">(PDF · 2 pages max.)</span></span></a>
</p>

<div class="row">
{% include about/timeline.html %}
</div>
