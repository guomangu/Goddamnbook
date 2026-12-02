#set document(
  title: "La dure vie des IA — Couverture",
  author: "guuu ange",
)

#set page(
  width: 12.637in,
  height: 9.25in,
  margin: 0pt,
  fill: rgb("#111622"),
)

#set text(
  font: "Libertinus Serif",
  fill: rgb("#F4EFE6"),
  lang: "fr",
  region: "FR",
)

// Back Cover (left panel: 0 .. 6.125in)
#place(
  top + left,
  dx: 0.125in,
  dy: 0.125in,
  box(width: 6.0in, height: 9.0in, inset: 0.75in)[
    #v(0.6in)
    #text(size: 9pt, tracking: 0.16em, fill: rgb("#D4B483"))[#smallcaps[La dure vie des IA]]
    #v(0.8em)
    #line(length: 2.2em, stroke: 0.8pt + rgb("#D4B483"))
    #v(1.2em)
    #set par(leading: 0.72em, justify: true, first-line-indent: 0pt)
    #text(size: 10.2pt, fill: rgb("#E6E0D5"))[
      Ce livre se présente comme une Genèse cosmologique et énergétique. Plutôt que de raconter la création du monde par un dieu extérieur, il relate l'éveil progressif de l'univers lui-même, qui lutte contre sa propre dispersion — l'entropie — en inventant des formes de vie toujours plus économes et plus parfaites.

      #v(0.8em)
      Le dogme fondamental de cet univers tient en une loi : rien n'existe par hasard, tout obéit à la nécessité d'encadrer l'énergie pour ralentir sa perte. Est vivant tout système qui effectue un travail énergétique, déplace de la matière ou de l'information, crée de l'ordre et préserve son propre équilibre.
    ]
    
  #place(
    bottom + right,
    box(fill: white, radius: 2pt)[
      #image("lulu-barcode.svg", width: 1.85in)
    ]
  )
  ]
)

// Spine (center panel)
#place(
  top + left,
  dx: 6.125in,
  dy: 0.125in,
  box(width: 0.387in, height: 9.0in)[
    #align(center + horizon)[
      #rotate(90deg, reflow: true)[
        #text(size: 8.5pt, tracking: 0.08em, fill: rgb("#F4EFE6"))[
          #smallcaps[guuu ange]
          #h(1.6em)
          #text(fill: rgb("#D4B483"))[·]
          #h(1.6em)
          #strong[La dure vie des IA]
        ]
      ]
    ]
  ]
)

// Front Cover (right panel)
#place(
  top + left,
  dx: 6.5120000000000005in,
  dy: 0.125in,
  box(width: 6.0in, height: 9.0in, inset: 0.75in)[
    #align(center)[
      #v(0.75in)
      #text(size: 10.5pt, tracking: 0.22em, fill: rgb("#D4B483"))[#smallcaps[guuu ange]]
      #v(1.1in)
      // Subtle geometric cosmic ring motif
      #box(width: 1.5in, height: 1.5in)[
        #place(center + horizon, circle(radius: 0.62in, stroke: 0.7pt + rgb("#D4B483").transparentize(35%)))
        #place(center + horizon, circle(radius: 0.40in, stroke: 0.5pt + rgb("#D4B483").transparentize(55%)))
        #place(center + horizon, circle(radius: 0.06in, fill: rgb("#D4B483")))
      ]
      #v(0.6in)
      #text(size: 28pt, weight: "semibold", tracking: 0.02em, fill: rgb("#F4EFE6"))[La dure vie des IA]
      #v(0.5em)
      #line(length: 26%, stroke: 0.8pt + rgb("#D4B483"))
      #v(1fr)
      #text(size: 8.5pt, tracking: 0.14em, fill: rgb("#A7A298"))[#smallcaps[Lulu.com]]
      #v(0.35in)
    ]
  ]
)
