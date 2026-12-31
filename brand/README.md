# Pulse visual identity

![Pulse. Build live pages in Blood. A printed ticket for seat 07, the owner's reservation screen, the three ink colors and the construction of the mark.](media/pulse-identity.svg)

Open the [gallery](index.html) in a browser to save any design as **SVG** or
**PNG**. It works offline, even if you copy just the HTML file. Choose
**Identity** for the landscape and portrait sheets. **Media** includes the
README banner, a 1280 × 640 repository card and a 1200 × 630 social card.

The gallery shows the PNG dimensions below each preview. Logos keep their
transparent background in both formats, so you can preview the red logo on
paper and place the same file on ink.

## The mark

A square pulse cuts the Blood drop into two pieces. They fit together like
the two views of the last seat. The owner can release it. Everyone else
sees that it's taken. The slant of the pulse repeats in the **L** and **E**,
and a smaller drop forms the opening in the **P**.

## Choose artwork

| Placement | Files |
| --- | --- |
| Page header | [Horizontal logo](svg/pulse.svg) · [Two colors on ink](svg/pulse-duo.svg) |
| Toolbar or sidebar | [Mark](svg/pulse-mark.svg) · [Ink](svg/pulse-mark-ink.svg) · [Paper](svg/pulse-mark-paper.svg) |
| Next to an existing symbol | [Wordmark](svg/pulse-wordmark.svg) |
| Square or narrow space | [Stacked logo](svg/pulse-stacked.svg) · [Two colors on ink](svg/pulse-stacked-duo.svg) |
| Large print | [Rough ink impression](svg/pulse-press.svg) · [Seat 07 ticket](art/pulse-ticket.svg) |
| Profile picture | [Blood avatar](icons/avatar.svg) · [Ink avatar](icons/avatar-ink.svg) |
| Browser tab | [Small-size favicon](icons/favicon.svg) |
| Documentation | [README banner](media/pulse-banner.svg) · [Identity sheet](media/pulse-identity.svg) |

The [logo files](svg/) have transparent backgrounds. Each letter and both
parts of the symbol are separate paths. The illustrated banner and identity
sheet contain their own images. All SVGs render without installed fonts.

## Size and spacing

Use the full logo from 120 px wide and the rough impression from 320 px.
At smaller widths, switch to the mark. Below 24 px high, use the favicon.
It has a wider outline and an opening sized for a 16 px grid.

The [construction drawing](art/pulse-construction.svg) shows the 72 × 102
unit mark. The channel enters and leaves the drop through 9-unit openings.
Leave twice that height clear on every side. This is also the gap between
the symbol and the **P** in the horizontal logo.

## Color and type

| Color | Hex | Use |
| --- | --- | --- |
| Ink | `#0A0A0A` | Dark backgrounds and lettering on light surfaces |
| Blood | `#DC1F3A` | Primary mark, display type and printed highlights |
| Paper | `#F4F0E8` | Light backgrounds and lettering on ink |

Use the red logo on ink or paper, the `-ink` version on red, and the
`-paper` or `-duo` version on ink. Pair ink and paper for small text.

Use **Anton** for short headlines, **OpenMono Kinky** for copy and code,
and **OpenMono Brand Bold** for emphasis. The [CSS tokens](pulse.css)
declare the palette and type stacks without styling page elements.
Use the drawn wordmark for the logo and write **Pulse** in normal prose.

## In a project

With the folder at `brand/`, use the compact logo and favicon like this.

```html
<link rel="icon" type="image/svg+xml" href="brand/icons/favicon.svg">
<img src="brand/svg/pulse.svg" width="360" alt="Pulse">
```

## Credits

The palette, condensed lettering and print texture follow the Blood library
family, especially Albumin. Pulse has its own symbol and lettering.
The [illustration notes](art/PROMPTS.md) cover the halftone artwork and
the ticket mockup. Use the flat SVGs for production.
