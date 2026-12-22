// Research-focused two-page variant; all content comes from shared website data.
#let cv = json(sys.inputs.at("data"))
#let short = cv.short_cv
#let accent = rgb("315E51")
#let ink = rgb("202523")
#let muted = rgb("535E58")
#let separator = rgb("E3EBE6")
#set document(title: cv.name + " - Short CV", author: cv.name, date: none)
#set page(paper: "a4", margin: (x: 17mm, top: 16mm, bottom: 17mm),
  header: context if here().page() > 1 { align(right, text(size: 8pt, fill: muted, cv.name + " · Short CV")) },
  footer: context text(size: 8pt, fill: muted)[
    #grid(columns: (1fr, auto, 1fr), cv.name,
      if cv.full_cv_url != "" { link(cv.full_cv_url, "Full CV") },
      align(right, counter(page).display("1 / 1", both: true)),
    )
  ],
)
#set text(font: "Poppins", size: 9.5pt, lang: "en", fill: ink)
#set par(justify: false, leading: .6em, spacing: .4em)
#show strong: set text(weight: "semibold")
#show link: set text(fill: accent)
#let dates(entry) = str(entry.from) + if entry.to == none { " - Present" } else if entry.to != entry.from { " - " + str(entry.to) } else { "" }
#let section(title) = block(sticky: true, above: 14pt, below: 9pt)[
  #text(size: 11.5pt, weight: "semibold", fill: accent, title)
  #v(3pt)
  #line(length: 100%, stroke: .6pt + separator)
]
#let item(body) = grid(columns: (2mm, 1fr), column-gutter: 2mm,
  text(size: 6.5pt, fill: accent)[•], body,
)
#let row(entry) = block(breakable: false, below: 8pt)[
  #item[
    #let title = text(size: 9.5pt, weight: "semibold", entry.title)
    #grid(columns: (1fr, auto), column-gutter: 4mm,
      if entry.url != "" { link(entry.url, title) } else { title },
      text(size: 9pt, fill: accent, entry.period),
    )
    #for detail in entry.lines {
      block(above: 2pt, below: 0pt)[#text(size: 9pt, fill: muted, detail)]
    }
  ]
]

#grid(columns: if cv.portrait != none { (21mm, 1fr, 32mm) } else { (1fr, 32mm) }, column-gutter: 4mm, align: horizon,
  ..if cv.portrait != none {
    (box(width: 21mm, height: 21mm, radius: 1mm, clip: true,
      image(cv.portrait.path, width: 21mm, height: 21mm, fit: "cover", alt: cv.portrait.alt)),)
  } else { () },
  [
    #text(size: 22pt, weight: "semibold", cv.name)
    #v(2pt)
    #text(size: 9.5pt, cv.professional_title)
  ],
  align(right, stack(dir: ttb, spacing: 2mm,
    ..cv.logos.map(logo => image(logo.path, width: 32mm, height: 8mm, fit: "contain", alt: logo.alt)),
  )),
)
#v(4pt)
#text(size: 9pt, fill: muted, cv.affiliations.join(" · "))
#v(3pt)
#text(size: 9pt)[
  #for (index, contact) in cv.contacts.enumerate() {
    if index > 0 { [ · ] }
    link(contact.url, contact.label)
  }
]

#section("Research interests")
#text(size: 9.5pt, cv.document.first().text)

#section("Education and professional experience")
#for entry in short.career {
  block(breakable: false, below: 8pt, inset: (left: 4mm), stroke: (left: .6pt + separator))[
    #grid(columns: (1fr, auto), column-gutter: 4mm,
      text(size: 9.5pt, weight: "semibold", entry.title),
      text(size: 9pt, fill: accent, dates(entry)),
    )
    #for detail in entry.lines { [#text(size: 9pt, fill: muted, detail)] }
  ]
}

#if short.grants.len() > 0 {
  section("Selected research funding and leadership")
  for grant in short.grants {
    block(breakable: false, below: 8pt)[
      #item[
        #grid(columns: (1fr, auto), column-gutter: 4mm,
          text(size: 9.5pt)[*#grant.title* · #grant.funder · #text(fill: accent, grant.role)],
          text(size: 9pt, fill: accent, dates(grant)),
        )
        #if grant.scientific_role != "" {
          block(above: 2pt)[#text(size: 9pt, fill: muted)[#grant.scientific_role#if grant.scientific_context != "" { [ · #grant.scientific_context] }]]
        }
      ]
    ]
  }
}

#section("Selected publications")
#let summary = cv.publication_summary
#block(sticky: true, below: 7pt)[
  #text(size: 9pt, fill: muted)[
    Overall: #summary.journals journal articles (Q1: #summary.journal_ranks.Q1, Q2: #summary.journal_ranks.Q2, other: #summary.journal_ranks.Other)
    · #summary.conferences conference papers (A\*: #summary.conference_ranks.at("A*"), A: #summary.conference_ranks.A, B: #summary.conference_ranks.B, other: #summary.conference_ranks.Other).
  ]
]
#for (index, paper) in short.publications.enumerate() {
  block(breakable: false, below: 8pt)[
    #grid(columns: (5mm, 1fr), column-gutter: 2mm,
      text(size: 8pt, fill: muted, "[" + str(index + 1) + "]"),
      [
        #let title = text(size: 9.5pt, weight: "semibold", paper.title)
        #grid(columns: (1fr, auto), column-gutter: 4mm,
          if paper.url != "" { link(paper.url, title) } else { title },
          text(size: 9pt, fill: accent, str(paper.year)),
        )
        #block(above: 2pt)[
          #text(size: 9pt)[
            #for (author-index, author) in paper.authors.enumerate() {
              if author-index > 0 { [, ] }
              if author.self { strong(author.name) } else if author.supervised { underline(author.name) } else { author.name }
            }
          ]
        ]
        #text(size: 9pt, fill: muted)[#paper.venue#if paper.status_label != "" { [ · #paper.status_label] }]
      ],
    )
  ]
}
#if short.publications.any(paper => paper.authors.any(author => author.supervised)) {
  text(size: 8pt, fill: muted)[Underlined names indicate supervised or co-supervised students/postdocs.]
}

#if short.supervision.len() > 0 {
  section("Research supervision")
  for entry in short.supervision { row(entry) }
}

#if short.lectures.len() > 0 {
  section("Selected invited lectures")
  for entry in short.lectures { row(entry) }
}

#if short.service.len() > 0 {
  section("Scientific service")
  for entry in short.service { row(entry) }
}

#if short.teaching.len() > 0 {
  section("Teaching and educational leadership")
  for entry in short.teaching { row(entry) }
}

#context assert(counter(page).final().first() <= 2,
  message: "Short CV exceeds two pages. Revise the short selection/layout; do not shrink or clip the document.")
