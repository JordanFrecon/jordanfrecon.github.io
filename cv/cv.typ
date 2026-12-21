// Presentation only: all content is supplied by the shared website data.
#let cv = json(sys.inputs.at("data"))
#let accent = rgb("315E51")
#let ink = rgb("202523")
#let muted = rgb("717B76")
#let separator = rgb("E3EBE6")
#set document(title: cv.name + " - Curriculum Vitae", author: cv.name, date: none)
#set page(paper: "a4", margin: (x: 18mm, top: 17mm, bottom: 19mm),
  footer: context text(size: 7.5pt, fill: muted)[
    #grid(columns: (1fr, auto), cv.name, counter(page).display("1"))
  ])
#set text(font: "Poppins", size: 9.5pt, lang: "en", fill: ink)
#set par(justify: false, leading: .55em, spacing: .5em)
#show strong: set text(weight: "semibold")
#show link: set text(fill: accent)
#let dates(entry) = str(entry.from) + if entry.to == none { " - Present" } else if entry.to != entry.from { " - " + str(entry.to) } else { "" }
#let section(title) = block(sticky: true, above: 17pt, below: 12pt)[
  #text(size: 12pt, weight: "semibold", fill: accent, title)
  #v(5pt)
  #line(length: 100%, stroke: .6pt + separator)
]

#grid(columns: (1fr, 36mm), column-gutter: 5mm, align: top,
  [
    #text(size: 24pt, weight: "semibold")[#cv.name]
    #v(3pt)
    #text(size: 10.5pt)[#cv.professional_title]
  ],
  align(right)[
    #stack(dir: ttb, spacing: 3mm,
      ..cv.logos.map(logo => image(logo.path, width: 30mm, height: 7mm, fit: "contain", alt: logo.alt)),
    )
  ],
)
#v(6pt)
#text(size: 9pt, fill: muted)[#cv.affiliations.join(" · ")]
#v(5pt)
#text(size: 8.5pt)[
  #for (index, contact) in cv.contacts.enumerate() {
    if index > 0 { [ #h(3pt)·#h(3pt) ] }
    link(contact.url, contact.label)
  }
]

#section("Academic appointments & education")
#for entry in cv.entries {
  block(breakable: false, above: 0pt, below: 0pt,
    inset: (left: 5mm, bottom: 13pt), stroke: (left: .7pt + separator))[
    #place(top + left, dx: -6mm, dy: 3pt, circle(radius: 1mm, fill: accent, stroke: none))
    #grid(columns: (1fr, auto), column-gutter: 5mm, align: (left, right),
      strong(entry.title), text(size: 8.5pt, fill: accent, dates(entry)),
    )
    #block(above: 4pt, below: 0pt)[
      #for (index, line) in entry.lines.enumerate() {
        if index > 0 { linebreak() }
        text(size: 9pt, fill: if index == 0 { ink } else { muted }, line)
      }
    ]
  ]
}

#if cv.grants.len() > 0 {
  pagebreak(weak: true)
  section("Research funding and leadership")
  for (role, label) in (
    ("PI", "Principal investigator (PI)"),
    ("Co-PI", "Co-principal investigator (Co-PI)"),
    ("Partner", "Project partner"),
  ) {
    let grants = cv.grants.filter(grant => grant.role == role)
    if grants.len() > 0 {
      block(sticky: true, above: 5pt, below: 7pt)[
        #text(size: 9pt, weight: "semibold", fill: accent, label)
      ]
      for grant in grants {
        block(breakable: false, above: 0pt, below: 10pt)[
          #grid(columns: (1fr, auto), column-gutter: 5mm, align: (left, right),
            strong(grant.title), text(size: 8.5pt, fill: accent, dates(grant)),
          )
          #if grant.subtitle != "" {
            block(above: 3pt, below: 0pt)[#text(size: 8.5pt, fill: muted, grant.subtitle)]
          }
          #let metadata = (grant.funder, if grant.amount != "" { "Funding: " + grant.amount } else { "" }).filter(value => value != "")
          #if metadata.len() > 0 {
            block(above: 3pt, below: 0pt)[#text(size: 8.5pt, metadata.join(" · "))]
          }
        ]
      }
    }
  }
}

#if cv.publications.len() > 0 {
  pagebreak(weak: true)
  section("Publications")
  block(sticky: true, above: 0pt, below: 10pt)[
    #text(size: 8pt, fill: muted)[Underlined names indicate students or postdocs I have supervised or co-supervised.]
  ]
  let year = none
  for (index, paper) in cv.publications.enumerate() {
    if year != paper.year {
      year = paper.year
      block(sticky: true, above: 8pt, below: 7pt)[
        #text(size: 10pt, weight: "semibold", fill: accent, str(year))
      ]
    }
    block(breakable: false, above: 0pt, below: 11pt)[
      #grid(columns: (6mm, 1fr), column-gutter: 2mm,
        text(size: 8pt, fill: muted, "[" + str(index + 1) + "]"),
        [
          #let title = text(size: 9pt, weight: "semibold", fill: ink, paper.title)
          #if paper.url != "" { link(paper.url, title) } else { title }
          #block(above: 3pt, below: 0pt)[
            #text(size: 8.5pt)[
              #for (author_index, author) in paper.authors.enumerate() {
                if author_index > 0 { [, ] }
                let name = text(fill: ink, author.name)
                if author.self { strong(name) } else if author.supervised { underline(name) } else { name }
              }
            ]
          ]
          #block(above: 3pt, below: 0pt)[
            #text(size: 8pt, fill: muted)[
              #paper.venue
              #if paper.type == "workshop" and not lower(paper.venue).contains("workshop") { [ · Workshop] }
              #if paper.rank != "" {
                [ · ]
                link(paper.rank_url, text(weight: if paper.tier < 2 { "semibold" } else { "regular" }, "Rank " + paper.rank))
              }
            ]
          ]
        ],
      )
    ]
  }
}
