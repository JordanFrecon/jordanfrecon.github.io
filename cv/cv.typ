// Content is generated from the same structured data as the About page.
#let cv = json(sys.inputs.at("data"))
#set document(title: cv.name + " - Curriculum Vitae", author: cv.name, date: none)
#set page(paper: "a4", margin: (x: 20mm, y: 18mm), numbering: none)
#set text(font: "Libertinus Serif", size: 10.5pt, lang: "en", fill: rgb("252525"))
#set par(justify: false, leading: .5em, spacing: .55em)
#set heading(numbering: none)
#show link: set text(fill: rgb("36564a"))

#text(size: 26pt, weight: "bold")[#cv.name]
#v(3pt)
#text(size: 12pt)[#cv.professional_title]
#v(6pt)
#for affiliation in cv.affiliations {
  text(size: 10pt, affiliation)
  linebreak()
}
#v(4pt)
#text(size: 9.5pt)[
  #for (index, contact) in cv.contacts.enumerate() {
    if index > 0 { [ #h(4pt)·#h(4pt) ] }
    link(contact.url, contact.label)
  }
]

#v(15pt)
#heading(level: 1, text(size: 14pt)[Education and professional experience])
#v(6pt)
#for entry in cv.entries {
  let dates = str(entry.from) + if entry.to == none { " - Present" } else if entry.to != entry.from { " - " + str(entry.to) } else { "" }
  block(breakable: false, above: 0pt, below: 12pt)[
    #grid(
      columns: (29mm, 1fr),
      column-gutter: 5mm,
      align: (left, left),
      text(size: 10pt, fill: rgb("686868"), dates),
      [
        #strong(entry.title)
        #for line in entry.lines {
          linebreak()
          text(size: 10pt, line)
        }
      ],
    )
  ]
}
