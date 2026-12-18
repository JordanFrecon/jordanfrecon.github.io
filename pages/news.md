---
layout: default
title: News
permalink: /news/
---


<section class="news-archive news-feed publications-page col-lg-10 mx-auto mt-5" aria-labelledby="news-title">
  <h1 class="publications-title" id="news-title">News</h1>
  {% assign news_list = site.news | sort: "date" | reverse %}
  {% include news/list.html news=news_list %}
</section>
