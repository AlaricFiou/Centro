import json
from pathlib import Path

import pytest

from centro.ui.theme import ThemeError, contrast_ratio, load_theme

TEXT_PAIRS = [
    ("text", "background"),
    ("text", "surface"),
    ("textMuted", "background"),
    ("textMuted", "surface"),
    ("textOnAccent", "accent"),
    ("error", "surface"),
]
UI_PAIRS = [("focus", "background"), ("focus", "surface")]


def test_default_theme_is_valid() -> None:
    assert load_theme()["name"] == "default"


@pytest.mark.parametrize(("fg", "bg"), TEXT_PAIRS)
def test_text_contrast_meets_aa(fg: str, bg: str) -> None:
    colors = load_theme()["colors"]
    assert contrast_ratio(colors[fg], colors[bg]) >= 4.5


@pytest.mark.parametrize(("fg", "bg"), UI_PAIRS)
def test_focus_contrast_meets_aa(fg: str, bg: str) -> None:
    colors = load_theme()["colors"]
    assert contrast_ratio(colors[fg], colors[bg]) >= 3.0


def test_contrast_ratio_known_values() -> None:
    assert contrast_ratio("#000000", "#FFFFFF") == pytest.approx(21.0)
    assert contrast_ratio("#FFFFFF", "#FFFFFF") == pytest.approx(1.0)


def test_missing_token_is_rejected(tmp_path: Path) -> None:
    data = load_theme()
    del data["colors"]["focus"]
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps(data))
    with pytest.raises(ThemeError, match="focus"):
        load_theme(bad)


def test_invalid_colour_is_rejected(tmp_path: Path) -> None:
    data = load_theme()
    data["colors"]["text"] = "red"
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps(data))
    with pytest.raises(ThemeError, match="text"):
        load_theme(bad)
