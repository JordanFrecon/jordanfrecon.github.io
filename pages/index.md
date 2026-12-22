---
layout: default
permalink: /
---

{% include landing.html %}

<div class="home-updates publications-page col-lg-10 mx-auto">
  {% assign selected_publications = site.publications | where: "selected", true %}
  {% if selected_publications.size > 0 %}
    <section class="home-selected-publications" aria-labelledby="home-publications-title">
      <h2 class="home-section-title" id="home-publications-title">Selected publications</h2>
      {% include publications/selected.html publications=selected_publications %}
    </section>
  {% endif %}

  <section class="home-news news-feed" aria-labelledby="home-news-title">
    <h2 class="home-section-title" id="home-news-title">Latest news</h2>
    {% assign news_list = site.news | sort: "date" | reverse %}
    {% assign latest_news = news_list | slice: 0, 5 %}
    {% include news/list.html news=latest_news %}
    {% if news_list.size > 5 %}
      <p class="news-archive-link"><a href="{{ '/news/' | relative_url }}">See older news <span aria-hidden="true">→</span></a></p>
    {% endif %}
  </section>

  <section class="home-positions" aria-labelledby="home-positions-title">
    <h2 class="home-section-title" id="home-positions-title">Open positions</h2>
    <ul class="home-position-list">
      <li>
        <span class="home-position-type">Internship</span>
        <div><strong>Learning Hybrid black-box AI models</strong> <a href="{{ '/download/internship/2027-internship-InriaLabHC-HybridAI.pdf' | relative_url }}">View offer</a></div>
      </li>
      <li>
        <span class="home-position-type">Postdoc</span>
        <div><strong>Optimization and physics-informed machine learning</strong> <a href="mailto:{{ site.author.email }}">Contact me</a></div>
      </li>
      <li>
        <span class="home-position-type">Postdoc</span>
        <div><strong>MSCA Fellowships</strong> <a href="https://www.inria.fr/sites/default/files/2026-02/Inria_hosting_offers_2026-Artificial_intelligence.pdf">View offer 5</a></div>
      </li>
      <li>
        <span class="home-position-type">Inria CR/ISFP</span>
        <div><strong>Full time research position in our MALICE Inria project-team</strong> <a href="https://labhc-malice.github.io/">View offer</a></div>
      </li>
    </ul>
    <p class="home-applicant-note"><strong>Note to applicants:</strong> Please take the time to write a personal email explaining your interest in my research. Generic, AI-generated emails will not receive a response.</p>
  </section>

</div>

{% assign institutional_appointment = site.data.timeline | where: 'id', site.data.profile.current_appointment | first %}
<div class="home-institutions" aria-label="Institutional affiliations">
  {% for logo in institutional_appointment.logos %}
    <a class="home-institution{% if logo.dark %} home-institution--themed{% endif %}" href="{{ logo.url | escape }}" aria-label="{{ logo.alt | escape }}">
      <img class="home-logo-light" src="{{ logo.light | relative_url }}" alt="" width="{% if forloop.first %}160{% else %}200{% endif %}" height="{% if forloop.first %}56{% else %}46{% endif %}">
      {% if logo.dark %}<img class="home-logo-dark" src="{{ logo.dark | relative_url }}" alt="" width="{% if forloop.first %}160{% else %}200{% endif %}" height="{% if forloop.first %}56{% else %}46{% endif %}">{% endif %}
    </a>
  {% endfor %}
</div>
