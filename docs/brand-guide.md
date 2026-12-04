# Centro — brand guide

Short visual identity guide for the default theme. The values below mirror
[`src/centro/ui/themes/default.json`](../src/centro/ui/themes/default.json),
which is the single source of truth: if they diverge, the JSON wins.

## 1. Identity

- **Name**: Centro. Original product name; no reuse of any existing media
  center name, logo or interface.
- **Idea**: the centre of the living room — calm, readable from the sofa,
  nothing in the way of the content.
- **Tone**: plain, friendly, short sentences; no jargon on screen.
- **Design principles**: readable at 3 metres, one obvious focus at all times,
  dark background so that posters carry the colour, information never carried
  by colour alone.

## 2. Logo

- File: `packaging/centro.png` (square application icon).
- **Clear space**: keep a margin equal to a quarter of the logo width on every side.
- **Minimum size**: 48 px on screen.
- **Backgrounds**: use on `background` or `surface` only (see colours).
- **Do not**: stretch, rotate, recolour, add effects, or place on busy posters
  without a `surface` backing.

## 3. Colours

Dark theme designed for a television. Contrast ratios are checked by
`tests/test_theme.py` (WCAG 2.2 AA: 4.5:1 text, 3:1 interface components).

| Token | Value | Use | Contrast |
| --- | --- | --- | --- |
| `background` | `#0F1419` | Screen background | — |
| `surface` | `#1B232D` | Cards, panels | — |
| `text` | `#F2F5F8` | Main text | 16.9:1 on background, 14.5:1 on surface |
| `textMuted` | `#B4BFCC` | Secondary text | 9.9:1 on background, 8.5:1 on surface |
| `accent` | `#FFC857` | Highlights, primary actions | — |
| `textOnAccent` | `#0F1419` | Text on accent | 12.0:1 on accent |
| `focus` | `#FFC857` | Focus ring | 12.0:1 on background, 10.3:1 on surface |
| `error` | `#FF8A80` | Error messages | 6.9:1 on surface |

Rules:

- Errors always come with an icon and a text message, never colour alone.
- The accent is used sparingly: one accent element per area of the screen.

## 4. Typography

- **Family**: Noto Sans (open licence, wide language and glyph coverage).
- **Sizes** (tokens `fonts.*`): body 28, title 44, caption 22 (px at 1080p).
  Nothing on the living-room interface is smaller than the caption size.
- Titles in bold, body in regular; no italics for long text.

## 5. Layout and focus

- **Poster card**: 240 × 360 px, corner radius 12.
- **Spacing**: 12 / 24 / 48 px (small / medium / large).
- **Focus**: always visible and never colour alone: 6 px `focus` border **and**
  an 8 % scale-up (`sizes.focusBorder`, `sizes.focusScale`).
- Navigation uses only arrows, Enter and Back; every interactive element is
  reachable and has an accessible name read by Orca.

## 6. Theme file format

A theme is one JSON file validated by
[`theme.schema.json`](../src/centro/ui/themes/theme.schema.json).

| Section | Content |
| --- | --- |
| `name` | Theme identifier (string) |
| `colors` | The eight tokens above, as `#RRGGBB` |
| `fonts` | `family` plus `sizeBody`, `sizeTitle`, `sizeCaption` |
| `sizes` | `cardWidth`, `cardHeight`, `focusBorder`, `focusScale` |
| `spacing` | `small`, `medium`, `large` |
| `radius` | `card` |

QML code never contains a hard-coded colour, size or font: it reads tokens
from the `Theme` singleton. A second theme only needs a new JSON file that
passes the schema and the contrast tests.

## 7. Legal

- All visual assets are original or under a free licence; the font is under the
  SIL Open Font License.
- No imitation of an existing brand. Poster art and metadata come from TMDB and
  MusicBrainz and must carry their attribution (see the About screen).
