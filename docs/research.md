# Research section

The former Projects section is now Research:

- Collection: `_research/`, configured as `site.research`.
- Index: `pages/research.html` at `/research/`.
- Templates: `_includes/research/index.html`, `_includes/research/research-card.html` and `_layouts/research.html`.
- Styles: `_sass/_research.scss`, using `research-*` classes and `data-research-key`.
- Images: `images/research/`.
- Publications: `research` holds one research-theme keyword or an array of keywords. The keyword values are unchanged, preserving cross-listings.
- People: `research_themes` holds the keywords used by the linked theme bubbles.

The theme filenames and keyword values stay stable. Existing `/projects/` URLs are kept as `redirect_from` aliases using `jekyll-redirect-from`, including the previous topic `.html` URLs and trailing-slash variants. GitHub Pages serves the previous extensionless topic links through the corresponding `.html` files, as before. Redirect pages are excluded from the navigation.

Research-thumbnail generation notes are in `docs/research-thumbnails.md`; documentation remains excluded from the published site and navigation.
