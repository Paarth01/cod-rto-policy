---
name: COD / RTO break-even manual
description: Where does cash on delivery cost more than it earns? A reference manual opened at a coloured divider.
colors:
  board-answer: "#F2BE1A"
  board-districts: "#DD6228"
  board-economics: "#33803A"
  board-ranking: "#12817F"
  board-test: "#2D46B9"
  board-checks: "#6C44B0"
  board-method: "#94502B"
  ink: "#16171a"
  milk: "#fbfbf7"
  smoke: "#141518"
  paper-ink: "#edece6"
  ink-2-answer: "#6a561a"
  vermilion: "#D9381E"
  errata-text: "#ffffff"
  tab-ink-light-board: "#16171a"
  tab-ink-dark-board: "#ffffff"
  series-low: "#1f6fcf"
  series-high: "#c4541a"
  dark-series-low: "#338ced"
  dark-series-high: "#e76624"
  slip-paper: "#f3f2ec"
  print-ink: "#000"
  edge: "rgb(0 0 0 / .22)"
  shadow-leaf-near: "rgb(0 0 0 / .12)"
  shadow-leaf-far: "rgb(0 0 0 / .38)"
  dark-shadow-leaf-near: "rgb(0 0 0 / .4)"
  dark-shadow-leaf-far: "rgb(0 0 0 / .7)"
  shadow-slip-near: "rgb(0 0 0 / .2)"
  shadow-slip-far: "rgb(0 0 0 / .35)"
  shadow-tip-far: "rgb(0 0 0 / .25)"
typography:
  display:
    fontFamily: "Univers Condensed, Univers LT Std 57 Condensed, Bahnschrift, DIN Condensed, Avenir Next Condensed, Roboto Condensed, Arial Narrow, sans-serif"
    fontSize: "clamp(38px, 5vw, 70px)"
    fontWeight: 700
    lineHeight: 0.92
    letterSpacing: "-0.01em"
    fontVariation: "'wdth' 75"
  figure:
    fontFamily: "Univers Condensed, Univers LT Std 57 Condensed, Bahnschrift, DIN Condensed, Avenir Next Condensed, Roboto Condensed, Arial Narrow, sans-serif"
    fontSize: "40px"
    fontWeight: 600
    lineHeight: 1
    letterSpacing: "-0.01em"
    fontVariation: "'wdth' 75"
  figure-small:
    fontFamily: "Univers Condensed, Univers LT Std 57 Condensed, Bahnschrift, DIN Condensed, Avenir Next Condensed, Roboto Condensed, Arial Narrow, sans-serif"
    fontSize: "24px"
    fontWeight: 600
    lineHeight: 1.1
    fontVariation: "'wdth' 75"
  title:
    fontFamily: "Univers Condensed, Univers LT Std 57 Condensed, Bahnschrift, DIN Condensed, Avenir Next Condensed, Roboto Condensed, Arial Narrow, sans-serif"
    fontSize: "15px"
    fontWeight: 700
    lineHeight: 1.15
    letterSpacing: "0.04em"
    fontVariation: "'wdth' 75"
  finding-title:
    fontFamily: "Univers Condensed, Univers LT Std 57 Condensed, Bahnschrift, DIN Condensed, Avenir Next Condensed, Roboto Condensed, Arial Narrow, sans-serif"
    fontSize: "16px"
    fontWeight: 700
    lineHeight: 1.15
    letterSpacing: "0.03em"
    fontVariation: "'wdth' 75"
  label:
    fontFamily: "Univers Condensed, Univers LT Std 57 Condensed, Bahnschrift, DIN Condensed, Avenir Next Condensed, Roboto Condensed, Arial Narrow, sans-serif"
    fontSize: "11px"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "0.05em"
    fontVariation: "'wdth' 75"
  lede:
    fontFamily: "Sabon, Sabon LT Std, Iowan Old Style, Palatino Linotype, Palatino, Book Antiqua, URW Palladio L, Georgia, serif"
    fontSize: "19px"
    fontWeight: 400
    lineHeight: "28px"
  prose:
    fontFamily: "Sabon, Sabon LT Std, Iowan Old Style, Palatino Linotype, Palatino, Book Antiqua, URW Palladio L, Georgia, serif"
    fontSize: "17px"
    fontWeight: 400
    lineHeight: "26px"
  prose-dense:
    fontFamily: "Sabon, Sabon LT Std, Iowan Old Style, Palatino Linotype, Palatino, Book Antiqua, URW Palladio L, Georgia, serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: "22px"
  body:
    fontFamily: "Univers, Univers LT Std, Bahnschrift, Helvetica Neue, Segoe UI, Arial, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.5
    fontFeature: "tnum"
  body-dense:
    fontFamily: "Univers, Univers LT Std, Bahnschrift, Helvetica Neue, Segoe UI, Arial, sans-serif"
    fontSize: "13px"
    fontWeight: 400
    lineHeight: 1.45
  readout:
    fontFamily: "Cascadia Mono, SF Mono, Consolas, Liberation Mono, ui-monospace, monospace"
    fontSize: "12px"
    fontWeight: 400
    lineHeight: 1.4
  readout-input:
    fontFamily: "Cascadia Mono, SF Mono, Consolas, Liberation Mono, ui-monospace, monospace"
    fontSize: "18px"
    fontWeight: 600
    lineHeight: 1.2
rounded:
  edge: "2px"
  slip: "1px"
  die-cut: "8px"
  tab-fore-edge: "8px"
  tab-fore-edge-horizontal: "6px"
  hole: "50%"
spacing:
  hairline-gap: "6px"
  control: "10px"
  window: "14px"
  block-top: "18px"
  block-bottom: "22px"
  gutter: "28px"
  margin-column: "150px"
components:
  button:
    backgroundColor: "transparent"
    textColor: "{colors.ink}"
    rounded: "{rounded.edge}"
    padding: "0 12px"
    height: "32px"
    typography: "{typography.label}"
  button-hover:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.milk}"
  tab:
    textColor: "{colors.tab-ink-light-board}"
    typography: "{typography.title}"
    width: "62px"
    padding: "16px 0 16px 18px"
  die-cut-input:
    textColor: "{colors.ink}"
    rounded: "{rounded.die-cut}"
    padding: "3px 8px"
    typography: "{typography.readout-input}"
  field-input:
    backgroundColor: "{colors.milk}"
    textColor: "{colors.ink}"
    rounded: "{rounded.edge}"
    padding: "0 8px"
    height: "32px"
  status-stamp:
    textColor: "{colors.ink}"
    rounded: "{rounded.edge}"
    padding: "4px 7px 4px 5px"
    typography: "{typography.label}"
  tag-candidate:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.milk}"
    rounded: "{rounded.edge}"
    padding: "3px 6px 3px 4px"
  errata-slip:
    backgroundColor: "{colors.vermilion}"
    textColor: "{colors.errata-text}"
    rounded: "{rounded.slip}"
    padding: "8px 12px"
  tooltip:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.slip-paper}"
    rounded: "{rounded.edge}"
    padding: "9px 11px"
---

# Design System: COD / RTO break-even manual

## Overview

**Creative North Star: "The Tabbed Reference Manual"**

The page is a reference manual lying open at a coloured divider. Seven divider boards, one full-strength hue per section (chrome yellow, oxide orange, grass, teal, ultramarine, violet, sienna), fill the viewport behind a single translucent leaf of milk acetate. The leaf's opacity is not a fixed token: `paint()` solves it per board at runtime so the reading field lands in a fixed luminance band, which is why every division can keep its board at full saturation and still read at body-text contrast. The board shows through wherever the leaf is pierced: the three punched holes in the binding margin, the die-cut windows of the assumptions template, the filled hole that marks a selection.

Type is split by job, as in a printed manual: condensed grotesk capitals (the Univers Condensed role) hang headings in a 150px margin column and letter tabs, stamps and labels; a book serif (the Sabon role) carries the answer and the argument; mono is the machine readout for computed numbers, inputs, sources and fingerprints. Rules are ink, 1px for divisions inside a block and 2px for the head of a table, figure strip or masthead. Charts are drawn in ink on the leaf; the break-even threshold is a perforation (a column of punched rings), not a coloured line.

The world refuses the KPI-card control tower with an India heat map. Colour is the section's board, never a chart decoration; the only chart hues are one validated two-tone series for "input at the low / high end of its range", and vermilion is reserved for errata.

**Key Characteristics:**
- Seven full-strength divider boards; the board is the section's identity and changes with the hinge.
- One milk-acetate leaf (smoked in dark theme) whose alpha and secondary ink are solved per board at runtime.
- Fore-edge tab rail: tabs whose length is proportional to their section's length; the current tab sits flush, others are pushed back 18px.
- Condensed caps in a margin column; serif prose capped at 62-64ch; mono readouts.
- Punched holes mean selection (filled = on, open ring = off) and the perforation means "the line".
- Vermilion errata slips for errors only. 90ms two-step hinges, no easing.

## Colors

Seven saturated divider boards behind one near-neutral leaf; ink and the leaf carry everything else.

### Primary
- **The Seven Divider Boards** (`board-answer` chrome yellow, `board-districts` oxide orange, `board-economics` grass, `board-ranking` teal, `board-test` ultramarine, `board-checks` violet, `board-method` sienna): the page background, the punched holes, die-cut windows, range thumbs and filled selection holes, and each tab in the rail. Exactly one board is live at a time (the current section's); `paint()` writes it to `--board`. Boards stay at full strength in dark theme.

### Secondary
- **Low-end / High-end Series** (`series-low` blue, `series-high` burnt orange; dark: `dark-series-low`, `dark-series-high`): the only chart hues, used for "this input at the low / high end of its plan range" in the tornado and end-of-range charts. Low is always hatched (pattern `hatch-low`, 25% tint + 2.4px stripes) and drawn first/upper; high is solid. The pair was validated against every board and both leaves; it is not a free accent.

### Tertiary
- **Errata Vermilion** (`vermilion`): the errata slip and a failed self-check chip (2px border + alert icon). Errors only.

### Neutral
- **Ink** (`ink`): text, rules, chart strokes, button borders, focus rings, tooltip and toast fill, and the text on any light board.
- **Paper Ink** (`paper-ink`): the dark-theme `--fg`.
- **Milk** (`milk`) / **Smoke** (`smoke`): the leaf base colours, composited over the board at the solved alpha. Milk also fills field inputs at 60% and the formula block at 45%.
- **Secondary Ink** (`ink-2-answer` is the answer-board value): computed, not fixed. `paint()` mixes ink toward the board (from 62% ink light / 70% dark, stepping +4%) until it reaches 5:1 on the solved leaf. It tints secondary text with the section's hue (e.g. #62341f on orange, #1f2956 on ultramarine).
- **Tab Ink** (`tab-ink-light-board` / `tab-ink-dark-board`): computed per tab by `inkOn()`, whichever of ink or white contrasts more with that board (ink on yellow and orange, white on the other five). The die-cut windows use the same rule (`--cut-ink`).
- **Slip Paper** (`slip-paper`): text on the ink tooltip and toast.
- **Clear acetate**: the template is `rgb(255 255 255 / .42)` in light, `/ .05` in dark; every rule and border is ink mixed to transparent (20-55%) so it takes the board's tint.

### Named Rules
**The Solved Leaf Rule.** Never hand-pick a leaf opacity or a secondary text colour. The leaf alpha is solved per board (light: luminance ≥ 0.84 over milk; dark: ≤ 0.022 over smoke) and secondary ink is stepped until 5:1. Resulting alpha runs 0.756 (yellow) to 0.918 (ultramarine) in light, 0.656 to 0.884 in dark. A new board hue joins the system only by going through `paint()`.

**The One Board Rule.** One board per section, one section on screen. Boards are identity, not data: never use a board hue to encode a value in a chart.

**The Errata Rule.** Vermilion appears only when something is wrong (input out of range, self-check mismatch). Warnings that are not errors use ink weight or an open hole.

## Typography

**Display Font:** the Univers Condensed role (Univers Condensed, with Bahnschrift at `font-stretch: 75%` as the Windows stand-in, then DIN Condensed, Avenir Next Condensed, Roboto Condensed, Arial Narrow)
**Body Font:** the Sabon role for prose (Sabon, with Iowan Old Style, Palatino Linotype, Palatino, Book Antiqua, Georgia); the Univers role for UI text (Univers, with Bahnschrift, Helvetica Neue, Segoe UI, Arial)
**Label/Mono Font:** Cascadia Mono (with SF Mono, Consolas, Liberation Mono)

**Character:** A printed technical manual's three voices: condensed caps for the apparatus (headings, tabs, labels, stamps), book serif for the argument, mono for anything the page computed. No web fonts (user-confirmed constraint); every role is a system stack.

### Hierarchy
- **Display** (700, clamp(38px, 5vw, 70px), 0.92, uppercase, -0.01em, max 30ch, balanced): one question per division.
- **Lede** (serif 400, 19px/28px, max 64ch): the answer under the question.
- **Figure** (condensed 600, 40px/1): the three finding figures; unit in a 16px `small`. Key/value figures drop to 24px/1.1.
- **Title** (condensed 700, 15px/1.15, uppercase, 0.04em): block headings hung in the margin column; finding headings 16px.
- **Prose** (serif 400, 17px/26px, max 62ch): running text and lists; findings use 15px/22px.
- **Body** (Univers role 400, 14px/1.5, tabular numerals): UI text; tables, captions and small notes 13px.
- **Label** (condensed 700, 11px/1.2, uppercase, 0.05em): field labels, table headers, window labels, key/value terms, stamps and tags (0.06-0.07em).
- **Readout** (mono 12-13px): template readout, source line, taglines, notes, table numerals, SHA fingerprints; die-cut inputs at 600 18px.

### Named Rules
**The Three Voices Rule.** Condensed caps label the apparatus, serif argues, mono reports what was computed. A sentence is never in caps; a computed number in running text may be mono, never condensed.

**The Tabular Rule.** `tabular-nums` is set on body; every recomputed number holds its width as inputs move.

## Layout

A manual laid on its board: `.manual` is a two-column grid (the leaf, then a 60px fore-edge tab rail), max 1260px, centred with 28px top padding. The leaf's left padding (84px) is the binding margin holding three 18px punched holes and a vertical mono spine label. Each division is a grid of a 150px margin column plus four body columns with a 28px gutter; every block is a subgrid ruled by a 1px top border, its condensed heading hung in the margin column and its content spanning the body columns. Findings sit in three columns under a 2px ink rule, separated by 1px rules, not boxes. A "next" link closes each division on the right.

Rhythm is set per element rather than on a strict scale: blocks 18px top / 22px bottom, template windows 8px 14px, controls gap 10px 18px, inline groups 6px.

Breakpoints: at 1100px the leaf narrows (20px 28px 36px 60px), holes shrink to 15px, the six template windows fold to three, and the margin column drops to 120px with a 20px gutter. At 860px the rail becomes a sticky horizontal strip of 48px tabs at the top, punches and spine disappear, the division becomes one column, the template collapses behind a 40px summary toggle, findings stack, and every control grows to 40px. At 420px template windows go single-column. Print removes rail, punches and controls, forces ink on white with an opaque leaf, and starts each division on a new page.

## Elevation & Depth

Depth is physical layering: board, then leaf, then things laid on the leaf. The leaf is the one surface that casts a shadow, because it really lies on the board; content on the leaf is ruled, not raised. Holes go the other way: they read as depth through the leaf because they are filled with the board.

### Shadow Vocabulary
- **Leaf** (`box-shadow: 0 1px 2px rgb(0 0 0 / .12), 0 14px 30px -14px rgb(0 0 0 / .38)`; dark `0 1px 2px rgb(0 0 0 / .4), 0 16px 34px -14px rgb(0 0 0 / .7)`): the acetate leaf only.
- **Slip** (`box-shadow: 0 1px 2px rgb(0 0 0 / .2), 0 6px 14px -6px rgb(0 0 0 / .35)`): the errata slip, tucked in at `rotate(-0.4deg)`.
- **Tip** (`box-shadow: 0 2px 3px rgb(0 0 0 / .2), 0 10px 24px rgb(0 0 0 / .25)`): the chart tooltip.

Selection holes use a 1px `0 0 0 1px` ring as a stroke; that is a border, not elevation.

### Named Rules
**The Leaf Lies Flat Rule.** Nothing on the leaf casts a shadow except a slip or tooltip laid on top of it. Panels, findings, tables and the template are ruled, never raised; no inset shadows.

## Shapes

Square-shouldered paper: 2px on the leaf, buttons, chips, fields, stamps, tags and the template; 1px on the errata slip. Two curves belong to the world: the tab's rounded fore edge (0 8px 8px 0; 0 0 6px 6px when horizontal) and the die-cut window (8px), both cut shapes. Circles mean holes: punched binding holes, selection holes (12px, 9px in tags and segments), range thumbs, and the perforation's 2.1px rings every 7px. Dashed rules mean acetate or provisional: the template's internal dividers, the "illustration" stamp, and estimate-to-raw connectors in charts. Dotted (1 3) marks the average; the perforation marks break-even.

## Components

### Buttons
Ink outline on acetate; invert on hover.
- **Shape:** 2px corners, 32px tall (40px under 860px), condensed 700 12px uppercase 0.06em, 15px icon, 6px gap.
- **Default:** transparent fill, 1px ink border. **Hover:** ink fill, milk text (ink text in dark theme). Transitions on `--hinge`.
- **Icon-only (narrow):** the masthead buttons become 40px squares with a visually hidden label.
- **Disabled:** 45% opacity plus a faint 135deg ink hatch, not-allowed cursor.

### Chips
- **Self-check chip:** mono 12px, 6px 8px, 1px ink-35% border, check icon. Failed: 2px vermilion border and alert icon.

### Status stamps and tags
- **Status stamp:** condensed 11px caps in a 1px ink frame with a leading hole. Solid frame + filled hole = "Pre-registered base inputs"; dashed frame + open hole = "Illustration at your inputs".
- **District tags:** candidate = ink fill, milk text, filled hole; watch = 1px ink frame, open hole; keep COD = secondary ink, no frame.

### Inputs / Fields
- **Die-cut window (signature input):** the assumptions template is clear acetate (1px ink-40% border, dashed internal rules) with six windows; each value sits in an 8px-radius hole filled with the board, mono 600 18px, unit beside it. Out-of-range: a 2px ink border on the cut plus a mono note.
- **Range:** 22px track drawn in ink: a 2px rail, a 20%-ink band for the plan's range, a 1px tick at the pre-registered base; 16px board-filled thumb with a 2px ink ring.
- **Field:** condensed caps label above; 32px input with a 1px ink border, milk 60% fill (black 35% in dark), 14px UI text.
- **Segmented:** 1px ink frame, 30px options divided by ink-35% rules; pressed option gets a 9% ink fill and its hole fills with the board.
- **Focus:** 2px ink outline, 2px offset, everywhere (inset -4px on tabs in tab ink).

### Navigation
- **Tab rail:** seven vertical tabs (62px wide, writing-mode vertical, condensed 700 13px caps, mono section number), each in its own board hue with computed tab ink, 1px rgb(0 0 0 / .22) border and an 8px rounded fore edge. Tab length grows with its section's length. Rest: pushed back 18px; hover: 10px; current: flush. Under 860px it becomes a horizontal 48px strip at the top.
- **Next link:** condensed 700 14px caps with an arrow over a 2px ink underline.

### Cards / Containers
- **Leaf:** the one container; milk/smoke at the solved alpha, 2px radius, leaf shadow, padding 18px 44px 40px 84px.
- **Block:** a ruled subgrid row, no fill or border box.
- **Key/value strip:** auto-fit 150px cells under a 2px ink rule, 1px rules below, condensed label over a 24px condensed figure and a 12px note.
- **Formula:** mono 14px/1.7 on milk 45%, 1px ink-25% border.

### Tables
13px UI text, 7px 10px cells, right-aligned numbers in mono, 1px ink-20% row rules, a 2px ink rule above the head; headers are condensed 11px caps. Sortable headers carry a CSS triangle. Every chart has its values in text: a "Show the numbers" table (tornado, policy curve, weeks, state groups, range ends), the district table view (the strip and the roll), or the key/value row beside it (the lift).

### Perforation (signature)
The break-even line in every district chart: a column of 2.1px open rings (1.2 stroke) every 7px, with a condensed caps call-out ("BREAK-EVEN" plus the live rate) or a 700 11.5px mono label haloed in the leaf colour (3px stroke). The region past it carries a 6px 45deg ink hatch at 16-25%. It moves on every input change.

### Errata slip
Vermilion fill, white 13px text, condensed "ERRATUM" caps, 1px corners, rotated -0.4deg with the slip shadow, max 70ch, `role="alert"`.

### Motion
`--hinge: 90ms steps(2, end)`. Divisions open with a two-step clip-path wipe from the binding side; tabs, buttons, holes and board colour change on the same hinge. While a recompute is pending (140ms debounce), charts sag (skewY -0.6deg, 75% opacity) until they redraw. Reduced motion collapses everything to 0.01ms.

## Do's and Don'ts

### Do:
- **Do** run every board through `paint()`: the leaf alpha, secondary ink, tab ink and die-cut ink are computed, never typed in.
- **Do** keep the boards at full strength in both themes; only the leaf changes (milk in light, smoke in dark).
- **Do** mark selection with a hole: filled with the board when on, an open ink ring when off.
- **Do** draw the threshold as a perforation with a condensed caps call-out, and hatch the region past it in ink.
- **Do** keep "pre-registered" (solid stamp, filled hole) and "illustration" (dashed stamp, open hole) visibly distinct.
- **Do** hang condensed-caps headings in the 150px margin column and keep serif prose to 62-64ch.
- **Do** use the hinge (90ms, two steps) for every state change and honour reduced motion.
- **Do** keep a 2px ink focus outline on every control and chart.

### Don't:
- **Don't** use a board hue, or any colour other than `series-low` / `series-high`, to encode data.
- **Don't** use vermilion for anything but an error.
- **Don't** raise anything on the leaf: no card shadows, no inset shadows; rule it instead.
- **Don't** set prose or sentences in condensed caps, or headings in serif.
- **Don't** ease the motion; the hinge snaps in two steps.
- **Don't** load web fonts or icon fonts; icons are inline 16px stroke SVG at 1.5 width.
