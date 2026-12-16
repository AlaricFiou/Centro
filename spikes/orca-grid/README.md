# Spike SP2 — Orca on a QML poster grid

Issue: #149 · Decision recorded in [ADR 0007](../../docs/adr/0007-theme-et-accessibilite.md)

Throwaway prototype: never imported by `src/`, never packaged.

## Goal

Check that a grid of cards navigated with the arrow keys is read correctly by
Orca (AT-SPI), and decide between native Orca and a speech-synthesis fallback.

## What the prototype does

- 8 fake movie cards in a `Grid`, 4 columns, built with a `Repeater`.
- Each card takes **real keyboard focus** (`forceActiveFocus`); arrow keys move it.
- Visible focus: thick border + scale (never colour alone).
- Accessibility properties on each card: `Accessible.role`, `name`, `description`.

## Run

Prerequisites: `sudo apt install orca accerciser`

```sh
# from the repository root, in a normal (non-snap) terminal
QT_LINUX_ACCESSIBILITY_ALWAYS_ON=1 uv run python spikes/orca-grid/main.py
orca &   # in another terminal
```

Inspect the accessibility tree with `accerciser`.

## Results

| Test | Result |
| --- | --- |
| Name + description read on every arrow move | OK |
| Role `Button` | Orca adds an unintelligible word → rejected |
| Role `ListItem` | Clean announcement → **kept** |
| `ListItem` without description | Name still read → description kept for context |
| `Accessible.focusable` removed, window title changed | No effect |
| Grid declared as `Accessible.List` with a name | Speech stops entirely → rejected |

## Decision

**Native Orca via Qt AT-SPI.** Cards use `Accessible.ListItem` and take real
focus. The `QtTextToSpeech` fallback stays documented but is not implemented.

## Constraints

- Test and demo **outside confined (snap) terminals**, with confined apps
  (Discord, VS Code snap) closed: AppArmor blocks AT-SPI calls and Orca stops
  answering the application.
- Harmless Qt logs: `QSpiApplication::keyEventError NoReply`,
  `Subscription string not handled: "Window:Destroy:"`,
  `applicationInterface does not implement "GetApplicationBusAddress"`.

## Next

Reuse the pattern in `src/centro/ui/components/` (`PosterCard`, `PosterGrid`),
fed by a Qt list model over `LibraryService`. Delete this folder once done.
