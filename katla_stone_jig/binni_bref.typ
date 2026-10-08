// Bréf til Binna (Steinkompaní) með málum hliðarplatna og hnappainnleggja
// fyrir Kötlu. Tölurnar koma úr katla_stone_jig.py (check()).
//   typst compile binni_bref.typ   (eftir katla_stone_jig.py, sem býr til sniðmátin)

#set page(paper: "a4", margin: (x: 18mm, y: 15mm))
#set text(font: ("Helvetica", "Arial"), size: 9.5pt, lang: "is")
#set par(spacing: 0.7em)
#show heading: set text(size: 11pt)
#show heading: set block(above: 1.0em, below: 0.5em)

#text(size: 15pt, weight: "bold")[Hraunhliðar á Kötlu: mál og prófun]
#v(-0.4em)
Til: Binni, Steinkompaní #h(1fr) Frá: Ólafur, Genki Instruments · 8. október 2026

= Það sem ég kem með
- 1 Katla, til að máta á
- 2 þrívíddarprentaðar hliðarplötur í réttri stærð (vinstri og hægri)
- Hnappa með prentuðum eftirlíkingum af steininnleggjunum
- Prófunarbox og mæliklossa til að athuga hvern stein

= Hliðarplötur (2 á hverja Kötlu, spegilmyndir)
#table(
  columns: (1fr, auto),
  stroke: 0.4pt + luma(170),
  inset: (x: 5pt, y: 3.5pt),
  [Þykkt], [*14,0 mm* (±0,5)],
  [Steinninn nær út fyrir álkassann], [*2 mm á öllum hliðum*],
  [Ytri mál (hvöss horn): botn · bak · halli · toppur], [139,9 · 135,1 · 187,0 · 53,6 mm],
  [Horn halla við botn], [60°],
  [Göt], [3 × Ø4,5 mm, úrsnörun Ø9,2 mm 90° (M4×20 DIN 7991)],
  [Aftara neðra gat], [29,0 frá baki · 22,0 frá botni],
  [Fremra neðra gat], [22,0 frá botni · 29,4 frá halla],
  [Efra gat], [29,4 frá halla · 29,1 frá toppi],
  [Bil milli neðri gata · fremra neðra að efra gati], [64,25 · 115,5 mm],
  [Fasar], [45°, 1,5 mm á brúnum ytri flatar og á 4 hornbrúnum],
)
Fjarlægðir að götum eru mældar frá miðju gats hornrétt á brún steinsins. Sniðmát í réttri stærð (1:1) er á bls. 2. Það sýnir vinstri hlið; hægri hliðin er spegilmynd, svo sniðmátinu er einfaldlega snúið við.

*Breytt frá fyrri teikningu (Figma):* neðri götin eru 22 mm frá botni, ekki 27; 115,5 mm milli fremra neðra og efra gats, ekki 110; steinninn er 2 mm út fyrir kassann, ekki 1.

= Steininnlegg í hnappa
Skífur 3,3 mm þykkar. Hringirnir eru í réttri stærð (1:1): leggðu skífuna ofan á hringinn til að bera saman.
#v(0.3em)
#grid(
  columns: (auto, auto),
  column-gutter: 18mm,
  row-gutter: 2mm,
  align: center + bottom,
  circle(radius: 7mm, stroke: 0.4pt), circle(radius: 12mm, stroke: 0.4pt),
  [ON/OFF · Ø14,0 × 3,3 mm], [FILTER · Ø24,0 × 3,3 mm],
)

= Svona er prófað
+ *Prófunarbox:* vinstri steinn með ytri hlið *upp*, hægri með ytri hlið *niður*. Réttur steinn fellur niður yfir skrúfurnar þrjár og liggur sléttur við brún boxins.
+ *0,8 mm tunga* á mæliklossanum: ef hún rennur inn á milli steins og veggs einhvers staðar er sú brún of stutt og steinninn stenst ekki.
+ *Þykkt:* raufin „GO 14,5“ fer yfir steininn, raufin „NO 13,5“ á ekki að fara yfir.
+ *Hnappainnlegg:* skífan passar í sinn vasa á mæliklossanum (Ø14 / Ø24, 3,3 mm djúpur) og liggur slétt.

#pagebreak()
#set page(margin: 0mm)
#image("katla_stone_template_left.svg", width: 210mm)
