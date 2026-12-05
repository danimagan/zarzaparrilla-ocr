---
name: Zarzaparrilla OCR
description: Del papel al texto. Each file is a glazed tile whose tesserae are painted as its pages are read.
colors:
  ground: "#F6F7FA"
  glaze: "#FFFFFF"
  ink: "#0E1E52"
  ink-soft: "#33427A"
  cobalt: "#1F3A93"
  cobalt-hover: "#17307E"
  on-cobalt: "#FFFFFF"
  pending: "#E3E8F4"
  line: "#1F3A93"
  ochre: "#E0A42B"
  on-ochre: "#0E1E52"
  green: "#2F7D5B"
  red: "#B3261E"
  focus: "#0E1E52"
  dark-ground: "#0E1E52"
  dark-glaze: "#182B6E"
  dark-ink: "#EEF1FA"
  dark-ink-soft: "#C3CCEA"
  dark-cobalt: "#3355C9"
  dark-cobalt-hover: "#4062D6"
  dark-pending: "#2A3D82"
  dark-line: "#6F8AE6"
  dark-ochre: "#E9B44C"
  dark-on-ochre: "#0B1640"
  dark-green: "#4FB286"
  dark-red: "#F08A80"
  dark-focus: "#F6F7FA"
typography:
  display:
    fontFamily: "Atkinson Hyperlegible Next, system-ui, Segoe UI, sans-serif"
    fontSize: "clamp(1.875rem, 4vw, 2.75rem)"
    fontWeight: 800
    lineHeight: 1.1
  headline:
    fontFamily: "Atkinson Hyperlegible Next, system-ui, Segoe UI, sans-serif"
    fontSize: "clamp(1.75rem, 3vw, 2.25rem)"
    fontWeight: 800
    lineHeight: 1.25
  plaque:
    fontFamily: "Atkinson Hyperlegible Next, system-ui, Segoe UI, sans-serif"
    fontSize: "clamp(1.25rem, 5.4vw, 2.125rem)"
    fontWeight: 800
    lineHeight: 1.25
    letterSpacing: "0.02em"
  title:
    fontFamily: "Atkinson Hyperlegible Next, system-ui, Segoe UI, sans-serif"
    fontSize: "1.25rem"
    fontWeight: 800
    lineHeight: 1.375
  body:
    fontFamily: "Atkinson Hyperlegible Next, system-ui, Segoe UI, sans-serif"
    fontSize: "1.1875rem"
    fontWeight: 400
    lineHeight: 1.55
  body-secondary:
    fontFamily: "Atkinson Hyperlegible Next, system-ui, Segoe UI, sans-serif"
    fontSize: "1.125rem"
    fontWeight: 400
    lineHeight: 1.55
  detail:
    fontFamily: "Atkinson Hyperlegible Next, system-ui, Segoe UI, sans-serif"
    fontSize: "1.0625rem"
    fontWeight: 400
    lineHeight: 1.375
    fontFeature: "tnum"
  label:
    fontFamily: "Atkinson Hyperlegible Next, system-ui, Segoe UI, sans-serif"
    fontSize: "1.125rem"
    fontWeight: 800
    lineHeight: 1.2
rounded:
  none: "0px"
spacing:
  joint: "3px"
  xs: "8px"
  sm: "12px"
  md: "16px"
  lg: "24px"
  xl: "40px"
  section: "48px"
components:
  button-primary:
    backgroundColor: "{colors.cobalt}"
    textColor: "{colors.on-cobalt}"
    typography: "{typography.label}"
    rounded: "{rounded.none}"
    padding: "12px 22px"
    height: "52px"
  button-primary-hover:
    backgroundColor: "{colors.cobalt-hover}"
  button-quiet:
    backgroundColor: "{colors.glaze}"
    textColor: "{colors.ink}"
    rounded: "{rounded.none}"
    padding: "10px 18px"
    height: "48px"
  button-quiet-hover:
    backgroundColor: "{colors.pending}"
  format-key:
    backgroundColor: "{colors.glaze}"
    textColor: "{colors.ink}"
    rounded: "{rounded.none}"
    padding: "7px 10px"
    height: "44px"
  format-key-hover:
    backgroundColor: "{colors.cobalt}"
    textColor: "{colors.on-cobalt}"
  field:
    backgroundColor: "{colors.glaze}"
    textColor: "{colors.ink}"
    rounded: "{rounded.none}"
    padding: "11px 16px"
    height: "52px"
  zone-tab:
    backgroundColor: "{colors.cobalt}"
    textColor: "{colors.on-cobalt}"
    typography: "{typography.title}"
    rounded: "{rounded.none}"
    padding: "8px 16px"
  plaque:
    backgroundColor: "{colors.glaze}"
    textColor: "{colors.cobalt}"
    typography: "{typography.plaque}"
    rounded: "{rounded.none}"
    padding: "8px 24px"
  drop-zone:
    backgroundColor: "{colors.glaze}"
    textColor: "{colors.ink}"
    rounded: "{rounded.none}"
    padding: "40px 20px"
  drop-zone-over:
    backgroundColor: "{colors.pending}"
  tile:
    backgroundColor: "{colors.glaze}"
    textColor: "{colors.ink}"
    rounded: "{rounded.none}"
    padding: "16px"
  tessera-pending:
    backgroundColor: "{colors.pending}"
    rounded: "{rounded.none}"
  tessera-read:
    backgroundColor: "{colors.cobalt}"
    rounded: "{rounded.none}"
  tessera-review:
    backgroundColor: "{colors.ochre}"
    rounded: "{rounded.none}"
  checkbox-checked:
    backgroundColor: "{colors.cobalt}"
    textColor: "{colors.on-cobalt}"
    rounded: "{rounded.none}"
    size: "24px"
  alert-caution:
    backgroundColor: "{colors.ochre}"
    textColor: "{colors.on-ochre}"
    rounded: "{rounded.none}"
    padding: "16px"
---

# Design System: Zarzaparrilla OCR

## Overview

**Creative North Star: "The Glazed Tile Panel"**

The interface is a wall of Spanish glazed tiles. Every file is one tile; its small square tesserae are its pages, and they turn from pale pending glaze to solid cobalt as each page is read. Cobalt is not an accent here: it fills whole zones (title tabs, primary buttons, the joints of the tile wall, the live status bar), the way cobalt fills an azulejo. The ground is white enamel; the ink is night cobalt. The page name sits in a street-name plaque with a double cobalt rule, the one ornamental gesture of the world.

The density is calm and large. Body text is 19px, controls are at least 44px tall, and the type is [Atkinson Hyperlegible Next](https://github.com/googlefonts/atkinson-hyperlegible-next) throughout, because many of the people using it are older and read on a home PC. Color is flat and always means something: cobalt is read or actionable, pale pending glaze is waiting, ochre is caution, green is the word "Listo", red is failure. Nothing is decorated with gradients or soft shadows.

In dark mode the ground becomes night cobalt, tiles become dark enamel, and the joints lighten so the wall keeps its grid.

**Key Characteristics:**
- Flat color in whole zones; cobalt carries both structure and meaning.
- Square everywhere: no rounded corners on any surface or control.
- Thick 3px cobalt rules as structure; 2px rules on controls.
- One typeface ([Atkinson Hyperlegible Next](https://github.com/googlefonts/atkinson-hyperlegible-next) 400/600/800), 19px base, heavy 800 for every title and button.
- Progress is shown as tesserae being glazed, not as progress bars.

## Colors

A two-blue enamel palette (white glaze and cobalt) with three single-meaning signal colors.

### Primary
- **Azulejo Cobalt** (`cobalt`): fills zone title tabs, the primary button, the live "Leyendo…" status bar, read tesserae, checked checkboxes, text selection and the format-key hover. In light mode the same value draws every structural rule (`line`). Hover deepens to **Kiln Cobalt** (`cobalt-hover`).
- **Night Cobalt Ink** (`ink`): all primary text, field borders and the focus ring in light mode. It is also the dark-mode ground, so the world inverts within one hue family.

### Secondary
- **Review Ochre** (`ochre`, text on it `on-ochre`): caution only. Low-confidence ("revisar") tesserae, the "Revisar" legend swatch, and the missing-[Tesseract](https://github.com/tesseract-ocr/tesseract) alert banner.

### Tertiary
- **Ready Green** (`green`): the word "Listo" in a tile's state line. Finished tiles are glazed cobalt, not green; green is a text signal only.
- **Fault Red** (`red`): error state text, rejected-format messages, and the failed tessera, which is drawn as an empty square with a 2px red inset rule rather than filled.

### Neutral
- **White Enamel** (`ground`): page ground in light mode.
- **Glaze** (`glaze`): surfaces that sit on the ground: tiles, plaque, drop zone, fields, quiet buttons, the help band, the text viewer.
- **Pending Glaze** (`pending`): unread tesserae, the drop zone while a file is dragged over it, quiet-button hover.
- **Soft Ink** (`ink-soft`): secondary text, help copy, placeholders, the plaque subtitle, the footer.

The app opens in dark mode by default, whatever the system setting; the toggle switches to light and the choice is remembered. Dark mode remaps every role (`dark-*` tokens) rather than inverting: ground goes to night cobalt, glaze to dark enamel, cobalt brightens, `line` separates from cobalt into a lighter periwinkle so joints stay visible, and the focus ring becomes white enamel.

### Named Rules
**The One Color, One Meaning Rule.** Cobalt means read or actionable, pending glaze means waiting, ochre means check this, green means ready, red means it failed. Never use a signal color decoratively, and never let two colors share a meaning.

**The Whole-Zone Rule.** Cobalt is applied as solid fields (tabs, buttons, bars, tesserae), not as thin accents or tints. There are no gradients anywhere.

## Typography

**Display Font:** [Atkinson Hyperlegible Next](https://github.com/googlefonts/atkinson-hyperlegible-next) (with system-ui, Segoe UI, sans-serif)
**Body Font:** [Atkinson Hyperlegible Next](https://github.com/googlefonts/atkinson-hyperlegible-next) (same stack)

**Character:** One legibility-first family does everything. Hierarchy comes from weight (800 against 400) and size, not from a second face.

### Hierarchy
- **Display** (800, clamp 30px to 44px, line-height 1.1): the drop-zone call ("Suelta aquí tus archivos"). One per screen.
- **Headline** (800, clamp 28px to 36px, line-height 1.25): section headings that are not tabbed, such as the help band.
- **Plaque** (800, clamp 20px to 34px, tracking 0.02em, set in capitals): the product name inside the street plaque only.
- **Title** (800, 20px): zone tabs, tile file names, the folder-row label, help terms.
- **Body** (400, 19px, line-height 1.55): base text. The text viewer caps at 75ch.
- **Body secondary** (400, 18px): state lines, descriptions, help paragraphs, counts.
- **Detail** (400, 17px, tabular figures): tile metadata (pages, method, confidence).
- **Label** (800, 18px on primary buttons, 17px on quiet buttons, 16px on format keys, line-height 1.2): every control label.

### Named Rules
**The Heavy Title Rule.** Every title and every button label is weight 800; running text is 400; 600 is reserved for status and alert sentences. No light or thin weights.

**The Counting Figures Rule.** Any line with page counts, progress or percentages uses tabular figures so numbers do not jitter while they update.

## Layout

A centred page capped at 1440px with gutters of 16px, 32px (from 640px) and 56px (from 1024px). From 1024px the main area is two equal columns with a 40px gap: input on the left, the tile wall on the right. The input column becomes sticky only when the viewport is at least 820px tall. The text viewer, when open, spans both columns below. Under 1024px everything stacks in the same order.

The tile wall is one column under 420px (each tile lays its tesserae beside the text, in an 88px square), two columns from 420px, three from 1280px. The empty state spans the full row.

Spacing rhythm: 8px between grouped controls, 12px between rows of a form, 16px tile padding, 24px between form blocks, 40px between columns, 48px section padding. The 3px joint is both the gap between tesserae and the width of every structural rule.

Motion: the only signature movement is the tessera glaze (background 450ms, cubic-bezier(.16,1,.3,1)) and a 1.2s pulse on the tessera currently being read. Sections fade up 14px on first scroll into view (700ms, same curve). Under reduced motion all three are switched off and content shows immediately.

## Elevation & Depth

Flat. There are no drop shadows and no blur. Depth is conveyed by tone (glaze surfaces on the ground) and by thick cobalt rules. The only `box-shadow` in the system is a 2px inset rule used to draw the failed tessera and its legend swatch as an outlined, empty square.

### Named Rules
**The Enamel Rule.** Surfaces are flat glaze separated by rules, never lifted by shadows. If something needs emphasis, give it a solid cobalt field or a heavier rule.

## Shapes

Every surface and control is a sharp square-cornered rectangle (0px radius). Borders do the shaping: 3px rules for structure (tile joints, the viewer frame, the help band top, the folder divider), 2px for controls (quiet buttons, fields, format keys, checkboxes), a 3px dashed rule for the drop zone, and the plaque's double rule (3px border, 2px outline, 4px apart). Tesserae are squares; the tesserae grid is itself square (aspect ratio 1) and its column count is the ceiling of the square root of the page count, capped at 100 pages. Icons are inline SVG at 24px (20px inside format keys) with 2px strokes and mostly square caps and mitred joins.

## Components

### Buttons
Solid, heavy and unmistakable.
- **Shape:** square (0px), minimum 52px tall.
- **Primary:** cobalt field, white 800 label, 12px by 22px padding. Used for the single next action in a zone ("Elegir archivos", "Leer carpeta", "Copiar todo").
- **Hover / Focus:** background deepens to kiln cobalt over 150ms; focus is the global 3px ink outline, 3px offset.
- **Disabled:** 50% opacity, not-allowed cursor.
- **Quiet:** glaze background, 2px line border, ink label, 48px tall; hover fills with pending glaze. Used for secondary actions (theme toggle, "Examinar…", "Descargar todo", "Abrir carpeta", "Quitar terminados", close, "Cerrar Zarzaparrilla").

### Format keys (segmented download group)
- **Style:** compact 44px keys with 2px line borders on glaze, joined edge to edge (the shared border overlaps by 2px) into one group: `.md`, `.txt`, `.epub`, `.docx`. When the four keys do not fit in one row (the narrow tiles of the three-column wall), the group becomes a 2×2 block, like a small tile, through a container query on the tile's key row (`.keys`); it never wraps loosely or overflows the tile. "Ver" and "Cancelar" use the same key style standing alone, with a 20px icon.
- **State:** hover fills the key with cobalt and turns the label white.

### Cards / Containers
- **Tile:** square, glaze background, 16px padding. Each tile draws only its right and bottom 3px joints; the wall draws top and left, so the grid reads as one continuous set of grout lines and a missing tile leaves an honest gap.
- **Plaque:** glaze, double cobalt rule, product name in cobalt capitals (ink in dark mode) with a soft-ink subtitle from 768px.
- **Text viewer:** glaze inside a 3px line frame, 20px padding (32px from 640px), max height 70vh.

### Inputs / Fields
- **Style:** glaze background, 2px ink border, 0px radius, 52px tall, 17px text; placeholder in soft ink at full opacity.
- **Focus:** global 3px focus outline at 3px offset.
- **Checkbox:** custom 24px square, 2px line border on glaze; checked fills cobalt with a white drawn tick.

### Navigation
There is no navigation bar. The header holds the plaque on the left and the quiet theme toggle on the right (icon only under 640px).

### Footer
Soft-ink line with the product name, its version and the Tesseract credit, and on the right the quiet "Cerrar Zarzaparrilla" button with a 24px power icon (hidden when sharing). It lives in the footer, not the header: at 320px (also 1280px zoomed to 400%) the header has no room for a second button beside the plaque. The footer wraps onto two lines when narrow.

### Closed notice
When the app has been closed (the footer button, or it stops answering twice in a row), a full-window ground layer covers the page: a centred plaque (640px max, 24px padding, 40px from 640px) with a 28–40px 800 heading ("Zarzaparrilla OCR está cerrada" or "… se ha cerrado") and three 18px lines saying the finished texts are kept, how to open it again and that the tab can be closed. Everything underneath becomes inert and the heading takes focus.

### Zone Tab (signature)
Every work zone is titled by a solid cobalt tab sitting flush on top of the zone, white 800 title text, 8px by 16px padding, numbered in reading order ("1 · Elige qué leer", "2 · En marcha y listos", "3 · Texto de …"). The tab is the zone's heading itself, not a label above one.

### Drop Zone (signature)
A tall glaze field (304px, 416px from 1024px) framed by a 3px dashed cobalt rule, holding a 48px upload icon, the display line, a soft-ink hint and a primary button. While files are dragged anywhere over the window the field fills with pending glaze, the rule turns solid and the line changes to "Suéltalos ya". Keyboard focus on the hidden file input rings the whole zone.

### Tesserae (signature)
The progress display. Pending tesserae are pale glaze; read ones glaze to cobalt one by one; the one being read pulses between pending and a 45% cobalt mix; a finished low-confidence file is entirely ochre; a failed or cancelled file is all empty squares outlined in red. A legend below the wall (16px swatches with a 1px line border) names Leído, Pendiente, Revisar and, when relevant, No se pudo leer.

### Live status bar
While a file is being read, a solid cobalt bar sits directly on top of the wall (3px line sides) with a white 600 sentence: "Leyendo «nombre»: página N de M".

## Do's and Don'ts

### Do:
- **Do** fill whole zones with cobalt (tabs, primary buttons, status bar, read tesserae) rather than tinting or outlining with it.
- **Do** keep every corner square (0px) and draw structure with 3px rules and controls with 2px rules.
- **Do** keep body text at 19px and every interactive target at least 44px tall.
- **Do** title each work zone with a numbered cobalt tab.
- **Do** show progress by glazing tesserae, and give long figures tabular numerals.
- **Do** remap every color for dark mode through the `dark-*` tokens; keep the joints a distinct lighter blue there.
- **Do** switch off the tessera glaze, the reading pulse and the scroll fade under reduced motion.

### Don't:
- **Don't** use gradients, soft or diffuse drop shadows, or blur.
- **Don't** round corners on surfaces or controls.
- **Don't** use ochre, green or red for anything other than caution, ready and failure.
- **Don't** replace the tessera grid with progress bars or spinners.
- **Don't** introduce a second typeface or weights lighter than 400.

### Known limitation (accepted, not a rule)
Long file names in tiles use a middle ellipsis that always keeps the last 10 characters visible. At 320px and in the three-column wall this can cut the start of a name down to a few letters. The user accepted this as-is; future surfaces should not copy the fixed 10-character tail as a pattern.
