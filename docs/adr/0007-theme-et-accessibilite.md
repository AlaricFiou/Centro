# ADR 0007 — JSON theme and accessibility

**Status**: accepted, Orca to be confirmed by a spike · **Date**: 2026-11-19

## Context

The default theme must be described in a documented format, independent of the UI code. The living-room interface and the remote control target WCAG 2.2 level AA (RGAA).

## Decisions

**Theme**: JSON file (colours, fonts, sizes, spacing, corner radius) validated by a schema, loaded into a QML `Theme` singleton. The QML contains no hard-coded style values.

**Living-room interface**:

- Navigation with arrows, Enter and Back through `FocusScope` and `KeyNavigation`.
- Always-visible focus: thick border + scale change (never colour alone).
- Screen reader: `Accessible` properties (name, role, description) on every element, exposed through AT-SPI to Orca.
- 4.5:1 contrast checked by a test on the theme tokens.

**Remote control**: semantic HTML, hierarchical headings, labels on every control, alternative text on posters, form errors linked to their field.

**Audits**: axe-core and Lighthouse for the remote control (in CI); Accerciser for the interface; manual Orca and VoiceOver/TalkBack tests; accessibility statement.

## Consequences

- A second theme becomes possible without touching the code (brief bonus).
- Spike: walk through the home grid with Orca. Fallback: built-in speech synthesis of the selected items.

## Spike result (SP2, 2026-12-03)

**Decision**: native Orca via Qt AT-SPI. The speech-synthesis fallback is kept
as documentation only.

| Test | Result |
| --- | --- |
| Name + description read on every arrow move | OK |
| Role `Button` | Orca appends an unintelligible role word → rejected |
| Role `ListItem` | Clean announcement → kept |
| `Accessible.focusable`, window title | No effect |

## Constraints

- Each card takes real keyboard focus (`forceActiveFocus`); Orca follows `activeFocus`.
- Test and demo outside confined (snap) terminals and with confined apps closed:
  AppArmor blocks AT-SPI calls and breaks Orca.
- Harmless Qt logs: `NoReply` on key events, `Window:Destroy:`, `GetApplicationBusAddress`.
