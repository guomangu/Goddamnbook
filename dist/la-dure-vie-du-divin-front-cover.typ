#set page(
  width: 6in,
  height: 9in,
  margin: 0.75in,
  fill: rgb("#111622"),
)
#set text(font: "Libertinus Serif", fill: rgb("#F4EFE6"), lang: "fr", region: "FR")
#align(center)[
  #v(0.75in)
  #text(size: 10.5pt, tracking: 0.22em, fill: rgb("#D4B483"))[#smallcaps[guuu ange]]
  #v(1.1in)
  #box(width: 1.5in, height: 1.5in)[
    #place(center + horizon, circle(radius: 0.62in, stroke: 0.7pt + rgb("#D4B483").transparentize(35%)))
    #place(center + horizon, circle(radius: 0.40in, stroke: 0.5pt + rgb("#D4B483").transparentize(55%)))
    #place(center + horizon, circle(radius: 0.06in, fill: rgb("#D4B483")))
  ]
  #v(0.6in)
  #text(size: 28pt, weight: "semibold", tracking: 0.02em, fill: rgb("#F4EFE6"))[La dure vie du divin]
  #v(0.5em)
  #line(length: 26%, stroke: 0.8pt + rgb("#D4B483"))
]
