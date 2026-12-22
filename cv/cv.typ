// Presentation only: all content is supplied by the shared website data.
#let cv = json(sys.inputs.at("data"))
#let accent = rgb("315E51")
#let ink = rgb("202523")
#let muted = rgb("535E58")
#let separator = rgb("E3EBE6")
#set document(title: cv.name + " - Curriculum vitae", author: cv.name, date: none)
#set page(paper: "a4", margin: (x: 18mm, top: 19mm, bottom: 20mm),
  header: context {
    let page = here().page()
    let entries = query(<cv-entry>).filter(entry => entry.location().page() == page)
    if entries.len() > 0 {
      let title = entries.first().value
      let starts_here = query(<cv-section>).any(heading => heading.value == title and heading.location().page() == page)
      if not starts_here { text(size: 8pt, fill: muted, title + " (continued)") }
    }
  },
  footer: context text(size: 8pt, fill: muted)[
    #grid(columns: (1fr, auto), cv.name, counter(page).display("1"))
  ])
#set text(font: "Poppins", size: 10pt, lang: "en", fill: ink)
#set par(justify: false, leading: .6em, spacing: .5em)
#show strong: set text(weight: "semibold")
#show link: set text(fill: accent)
#let dates(entry) = str(entry.from) + if entry.to == none { " - Present" } else if entry.to != entry.from { " - " + str(entry.to) } else { "" }
#let section(title) = block(sticky: true, above: 18pt, below: 12pt)[
  #metadata(title) <cv-section>
  #text(size: 12pt, weight: "semibold", fill: accent, title)
  #v(5pt)
  #line(length: 100%, stroke: .6pt + separator)
]
#let subheading(title) = block(sticky: true, above: 8pt, below: 9pt)[
  #text(size: 9.5pt, weight: "semibold", fill: accent, title)
]
#let actions(links) = {
  if links.len() > 0 {
    block(above: 4pt, below: 0pt)[
      #text(size: 8.75pt)[
        #for (index, action) in links.enumerate() {
          if index > 0 { [ · ] }
          link(action.url, action.label)
        }
      ]
    ]
  }
}
#let entry-body(body, indented: false) = {
  if indented {
    grid(columns: (2mm, 1fr), column-gutter: 2mm,
      text(size: 7pt, fill: accent)[•], body,
    )
  } else { body }
}
#let row(entry, section-title, indented: false) = block(breakable: false, above: 0pt, below: if entry.at("compact", default: false) { 8pt } else { 12pt })[
  #metadata(section-title) <cv-entry>
  #entry-body(indented: indented)[
  #let title = text(size: 9.5pt, weight: "semibold", fill: ink, entry.title)
  #grid(columns: (1fr, auto), column-gutter: 5mm, align: (left, right),
    if entry.url != "" { link(entry.url, title) } else { title },
    text(size: 8.75pt, fill: accent, entry.period),
  )
  #for line in entry.lines {
    block(above: 4pt, below: 0pt)[#text(size: 9pt, fill: muted, line)]
  }
  #actions(entry.links)
  ]
]
#let material-icon = image(bytes("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'><path d='M9 2h5v5M14 2 7 9M6 3H3a1 1 0 0 0-1 1v9a1 1 0 0 0 1 1h9a1 1 0 0 0 1-1v-3' fill='none' stroke='#315E51' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'/></svg>"), width: 2.2mm, height: 2.2mm, alt: "Course materials")
#let material-links(urls) = {
  for url in urls { h(2pt); link(url, box(baseline: 15%, material-icon)) }
}
#let teaching-table(groups) = {
  let heading(label) = text(size: 8.5pt, weight: "semibold", fill: muted, label)
  let cells = ()
  for group in groups {
    cells.push(table.header(level: 2, repeat: true,
      table.cell(colspan: 4, inset: (top: 5pt, bottom: 3pt, x: 0pt))[
        #text(size: 9pt, weight: "semibold", group.title)
      ],
    ))
    for entry in group.rows {
      cells += (
        table.cell(breakable: false)[
          #metadata("Teaching") <cv-entry>
          #entry-body(indented: true)[
            #text(size: 9.25pt)[#entry.title#material-links(entry.material_urls)]
          ]
        ],
        table.cell(breakable: false)[#text(size: 8.5pt, fill: muted, entry.level.replace("BSc ", "BSc\u{a0}").replace("MSc ", "MSc\u{a0}"))],
        table.cell(breakable: false)[#text(size: 8.5pt, fill: muted, entry.hours)],
        table.cell(breakable: false)[#text(size: 8.5pt, fill: accent, entry.period)],
      )
    }
  }
  table(
    columns: (1fr, 21mm, 18mm, 34mm), column-gutter: 3mm,
    stroke: none, inset: (x: 0pt, top: 2.5pt, bottom: 4pt), align: (left, left, right, right),
    table.header(level: 1, repeat: true, [#h(4mm)#heading("Course")], heading("Level"), heading("h/year"), heading("Period")),
    ..cells,
  )
}
#let teaching-line(entry, emphasize: false) = block(breakable: false, above: 0pt, below: 6pt)[
  #metadata("Teaching") <cv-entry>
  #entry-body(indented: true)[
  #grid(columns: (1fr, 34mm), column-gutter: 3mm,
    text(size: 9pt, weight: if emphasize { "semibold" } else { "regular" })[#entry.title#if entry.at("level", default: "") != "" { [ #text(size: 8.5pt, fill: muted, "(" + entry.level + ")")] }],
    align(right, text(size: 8.5pt, fill: accent, entry.period)),
  )
  ]
]
#let earlier-teaching(entry) = block(breakable: false, above: 0pt, below: 7pt)[
  #metadata("Teaching") <cv-entry>
  #entry-body(indented: true)[
  #grid(columns: (1fr, auto), column-gutter: 4mm,
    text(size: 9.25pt, weight: "semibold", entry.title),
    text(size: 8.5pt, fill: accent, entry.period),
  )
  #block(above: 3pt, below: 0pt)[
    #text(size: 8.75pt, fill: muted, entry.lines.join(" ").replace("BSc ", "BSc\u{a0}").replace("MSc ", "MSc\u{a0}"))
  ]
  ]
]

#grid(columns: if cv.portrait != none { (26mm, 1fr, 36mm) } else { (1fr, 36mm) }, column-gutter: 5mm, align: horizon,
  ..if cv.portrait != none {
    (box(width: 26mm, height: 26mm, radius: 1mm, clip: true,
      image(cv.portrait.path, width: 26mm, height: 26mm, fit: "cover", alt: cv.portrait.alt)),)
  } else { () },
  [
    #text(size: 24pt, weight: "semibold")[#cv.name]
    #v(3pt)
    #text(size: 10.5pt)[#cv.professional_title]
  ],
  align(right)[
    #stack(dir: ttb, spacing: 3mm,
      ..cv.logos.map(logo => image(logo.path, width: 36mm, height: 9mm, fit: "contain", alt: logo.alt)),
    )
  ],
)
#v(6pt)
#text(size: 9.25pt, fill: muted)[#cv.affiliations.join(" · ")]
#v(5pt)
#text(size: 9pt)[
  #for (index, contact) in cv.contacts.enumerate() {
    if index > 0 { [ #h(3pt)·#h(3pt) ] }
    link(contact.url, contact.label)
  }
]
#if cv.previous_publication_name != "" {
  block(above: 6pt, below: 0pt)[
    #text(size: 8.5pt, fill: muted)[Earlier publications appeared under the name #cv.previous_publication_name.]
  ]
}

#for cv-section in cv.document {
  section(cv-section.title)
  if cv-section.kind == "timeline" {
    for entry in cv-section.entries {
      block(breakable: false, above: 0pt, below: 0pt,
        inset: (left: 5mm, bottom: 14pt), stroke: (left: .7pt + separator))[
        #metadata(cv-section.title) <cv-entry>
        #place(top + left, dx: -6mm, dy: 3pt, circle(radius: 1mm, fill: accent, stroke: none))
        #grid(columns: (1fr, auto), column-gutter: 5mm, align: (left, right),
          strong(entry.title), text(size: 9pt, fill: accent, dates(entry)),
        )
        #block(above: 4pt, below: 0pt)[
          #for (index, line) in entry.lines.enumerate() {
            if index > 0 { linebreak() }
            text(size: 9.25pt, fill: if index == 0 { ink } else { muted }, line)
          }
        ]
        #actions(entry.links)
      ]
    }
  } else if cv-section.kind == "text" {
    block(breakable: false)[
      #metadata(cv-section.title) <cv-entry>
      #text(size: 9.5pt, cv-section.text)
      #if cv.research_interests.len() > 0 {
        block(above: 9pt, below: 0pt)[
          #set par(leading: 2mm, linebreaks: "simple")
          #for (index, theme) in cv.research_interests.enumerate() {
            if index > 0 { h(2mm, weak: true) }
            let label = box(inset: (x: 2.5mm, y: 1.5mm),
              radius: 1mm, stroke: .5pt + accent.lighten(65%), fill: white)[
              #text(size: 8.5pt, fill: accent, theme.title)
            ]
            if theme.url != "" { link(theme.url, label) } else { label }
          }
        ]
      }
    ]
  } else if cv-section.kind == "grants" {
    for (role, label) in (("PI", "Principal investigator"), ("Co-PI", "Co-principal investigator"), ("Partner", "Project partner")) {
      let grants = cv.grants.filter(grant => grant.role == role)
      if grants.len() > 0 {
        subheading(label)
        for grant in grants {
          block(breakable: false, above: 0pt, below: 13pt)[
            #metadata(cv-section.title) <cv-entry>
            #entry-body(indented: true)[
            #grid(columns: (1fr, auto), column-gutter: 5mm, align: (left, right),
              text(size: if grant.featured { 10pt } else { 9.5pt }, weight: "semibold")[#grant.title#if grant.funder != "" { [ · #text(fill: if grant.featured { accent } else { ink }, grant.funder)] }],
              text(size: 9pt, fill: accent, dates(grant)),
            )
            #if grant.subtitle != "" {
              block(above: 4pt, below: 0pt)[#text(size: 9pt, fill: muted, grant.subtitle)]
            }
            #if grant.scientific_role != "" {
              block(above: 4pt, below: 0pt)[#text(size: 9pt)[#grant.scientific_role#if grant.scientific_context != "" { [ · #grant.scientific_context] }]]
            }
            #if grant.funding.len() > 0 {
              block(above: 4pt, below: 0pt)[#text(size: 9pt, grant.funding.join(" · "))]
            }
            ]
          ]
        }
      }
    }
  } else if cv-section.kind == "publications" {
    block(sticky: true, above: 0pt, below: 10pt)[
      #let summary = cv.publication_summary
      #set text(size: 8.5pt)
      #table(
        columns: (1fr, 1fr, 1fr, 1fr, 1fr, 1fr, 1fr, 1fr, 1fr),
        align: center + horizon, stroke: none, inset: (x: 2pt, y: 3pt),
        table.header(
          table.cell(colspan: 4)[*Journal articles*],
          table.cell(colspan: 5)[*Conference papers*],
          [Q1], [Q2], [Other], [Total],
          [A\*], [A], [B], [Other], [Total],
        ),
        table.vline(x: 4, stroke: .7pt + separator),
        ..(..("Q1", "Q2", "Other").map(rank => summary.journal_ranks.at(rank)),
          summary.journals,
          ..("A*", "A", "B", "Other").map(rank => summary.conference_ranks.at(rank)),
          summary.conferences,
        ).map(count => text(size: 10pt, weight: "semibold", fill: accent, str(count))),
      )
    ]
    block(sticky: true, above: 0pt, below: 10pt)[
      #text(size: 8.75pt, fill: muted)[Underlined names indicate students or postdocs I have supervised or co-supervised.]
    ]
    let index = 0
    for group in cv.publication_groups {
      subheading(group.title)
      for paper in group.papers {
        index += 1
        block(breakable: false, above: 0pt, below: 13pt)[
          #metadata(cv-section.title) <cv-entry>
          #grid(columns: (6mm, 1fr), column-gutter: 2mm,
            text(size: 8.5pt, fill: muted, "[" + str(index) + "]"),
            [
              #let title = text(size: 9.5pt, weight: "semibold", fill: ink, paper.title)
              #grid(columns: (1fr, auto), column-gutter: 4mm,
                if paper.url != "" { link(paper.url, title) } else { title },
                text(size: 8.75pt, fill: accent, str(paper.year)),
              )
              #block(above: 4pt, below: 0pt)[
                #text(size: 9pt)[
                  #for (author-index, author) in paper.authors.enumerate() {
                    if author-index > 0 { [, ] }
                    let name = text(fill: ink, author.name)
                    if author.self { strong(name) } else if author.supervised { underline(name) } else { name }
                  }
                ]
              ]
              #block(above: 4pt, below: 0pt)[
                #text(size: 8.75pt, fill: muted)[
                  #paper.venue
                  #if paper.type == "workshop" and not lower(paper.venue).contains("workshop") { [ · Workshop] }
                  #if paper.status_label != "" { [ · #text(fill: accent, paper.status_label)] }
                ]
              ]
            ],
          )
        ]
      }
    }
  } else if cv-section.kind == "teaching" {
    for part in cv-section.parts {
      block(sticky: true, above: 10pt, below: 8pt)[#text(size: 10pt, weight: "semibold", fill: accent, part)]
      let groups = cv-section.groups.filter(group => group.part == part)
      if part == "Courses taught" {
        block(sticky: true, above: 0pt, below: 5pt)[
          #text(size: 8pt, fill: muted)[
            Contact h/year; EqTD labelled separately. Ranges include provisional years.
            #if groups.any(group => group.rows.any(entry => entry.hours.contains("*"))) { [ \* Incomplete records.] }
            #box(baseline: 15%, material-icon) Course materials.
          ]
        ]
        if groups.len() > 0 { teaching-table(groups) }
      } else {
        let institution = none
        for group in groups {
          if group.format == "responsibilities" {
            if institution != group.institution {
              institution = group.institution
              block(sticky: true, above: 5pt, below: 5pt)[#text(size: 9pt, weight: "semibold", institution)]
            }
            block(sticky: true, above: 5pt, below: 5pt)[#text(size: 8.75pt, fill: muted, group.title)]
            for entry in group.rows { teaching-line(entry, emphasize: true) }
          } else if group.format == "supervision" {
            if group.title != "" { block(sticky: true, above: 5pt, below: 6pt)[#text(size: 9pt, weight: "semibold", group.title)] }
            for entry in group.rows { teaching-line(entry) }
          } else {
            for entry in group.rows { earlier-teaching(entry) }
          }
        }
      }
      if part == "Courses taught" and cv-section.additional_materials.len() > 0 {
        block(breakable: false, above: 7pt)[
          #metadata("Teaching") <cv-entry>
          #entry-body(indented: true)[
          #text(size: 8.75pt, fill: muted)[
            Additional authored materials (teaching period not documented):
            #for (index, material) in cv-section.additional_materials.enumerate() {
              if index > 0 { [; ] }
              material.title
              if material.url != "" { material-links((material.url,)) }
              if material.level != "" { [ (#material.level)] }
            }
          ]
          ]
        ]
      }
    }
  } else if cv-section.kind == "rows" {
    for group in cv-section.groups {
      if group.rows.len() > 0 {
        if group.title != "" { subheading(group.title) }
        for entry in group.rows { row(entry, cv-section.title, indented: true) }
      }
    }
  }
}
