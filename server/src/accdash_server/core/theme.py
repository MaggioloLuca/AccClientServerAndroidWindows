"""Loads the user-editable theme.ini and turns it into JSON for the app."""
from __future__ import annotations

import configparser
import os
import re
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parents[3] / "theme.ini"
_HEX = re.compile(r"^#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
_warned: set[str] = set()


def theme_path() -> Path:
    return Path(os.environ.get("ACCDASH_THEME", DEFAULT_PATH))


def _warn(msg: str) -> None:
    if msg not in _warned:  # the file is re-read every few seconds; warn once per problem
        _warned.add(msg)
        print(f"[warn] theme.ini: {msg}")


def load_theme(path: Path | None = None) -> dict[str, dict[str, str | float]]:
    """{section: {key: '#RRGGBB' | number}}. Invalid entries are dropped with a warning."""
    path = path or theme_path()
    cp = configparser.ConfigParser(comment_prefixes=(";",), inline_comment_prefixes=(";",))
    try:
        cp.read_string(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return {}
    except (configparser.Error, OSError, UnicodeDecodeError) as exc:
        _warn(f"cannot read {path}: {exc}")
        return {}
    out: dict[str, dict[str, str | float]] = {}
    for section in cp.sections():
        for key, raw in cp.items(section):
            value = raw.strip()
            if _HEX.match(value):
                out.setdefault(section, {})[key] = value
                continue
            try:
                out.setdefault(section, {})[key] = float(value)
            except ValueError:
                _warn(f"[{section}] {key} = {value!r} is neither #RRGGBB nor a number; using default")
    return out
