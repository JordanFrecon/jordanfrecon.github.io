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
      {% include publications/list.html publications=selected_publications id_prefix="home-selected" show_thumbnails=true %}
      <p class="home-publications-link"><a href="{{ '/publications/' | relative_url }}">See all publications <span aria-hidden="true">→</span></a></p>
    </section>
  {% endif %}

  <section class="home-news news-feed" aria-labelledby="home-news-title">
    <h2 class="home-section-title" id="home-news-title">Latest News</h2>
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

  <div class="logos">
    <img src="{{ '/images/logos/inria.png' | relative_url }}" alt="Inria logo">
    <img src="{{ '/images/logos/labhc.png' | relative_url }}" alt="LabHC logo">
  </div>
</div>

