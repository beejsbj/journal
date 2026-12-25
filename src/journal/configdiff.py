"""Where the live config file and a deployment's overlay disagree (``journal config diff --overlay FILE``, #112).

A deployment may keep a private overlay (``deploy/example-overlay.json`` shows the shape) that its live config file
was built from (``journal migrate-config --merge``), and then change the live file by hand, with ``journal config set``
or in the web app's Settings. The engine reads only the live file, so the two drift silently until someone rebuilds
from the overlay. This module compares them; it reads both files and writes neither.

Each side is read over the defaults (``config.DEFAULTS``), so a setting one file leaves out compares as the default it
gets, and a file that spells the default out agrees with one that leaves it out. Rows come in two kinds:

- ``differences``: a setting the overlay sets whose value is not what the live file gives (set there, or by default).
  A rebuild from the overlay would change it.
- ``only_in_live``: a setting the live file sets, and the overlay leaves out, to something other than the default.
  An overlay is usually partial (``root``, the chat id and the like come from what it is merged over), so these are
  listed apart; a rebuild keeps one only if that base carries it.

Behaviour switches (``SWITCHES``) sort first. A secret's value is not returned: by the name of any part of its path
(``is_secret``: a token, key, password or the like, never a count of tokens), by a key below it holding such a name, or
by a value that looks like a credential (a bearer or basic header, an auth flag's argument, a URL with a password).
Its row says only that it differs. This is a filter by name and shape, not a guarantee: a credential under an
ordinary name in an unknown shape still prints. Hermes plugin settings and ``$JOURNAL_*`` overrides are layers above the file and are in neither side.
"""
from __future__ import annotations

import re
from typing import Any, Mapping

from .config import DEFAULTS, deep_merge

# The settings that switch a behaviour on or off, or route what is sent: the drift that matters most, first.
SWITCHES = (
    "telegram.annotation_replies",
    "channel.platform",
    "channel.telegram",
    "capture.mode",
    "ops.repo",
    "margin.mode",
    "channel.chat_id",
    "telegram.chat_id",
    "adapter",
    "agent.enabled",
    "conversations.enabled",
    "images.describe",
    "audio.transcribe",
    "push.when",
    "serve.allow_write",
    "guard.enabled",
    "hermes.mirror_to_chat",
    "ops.command",
)

_SECRET = re.compile(r"token(?!s$)|secret|passw|passphrase|credential|authori[sz]ation|bearer|api[_-]?key|private[_-]?key"
                     r"|cookie|(^|_)key$", re.I)   # a count of tokens (``agent.max_tokens``) is a number, not a secret
# A value that carries a credential whatever its key is called: a bearer or basic header, an auth flag's argument, a URL
# with a password in it (review of #116).
_SECRET_VALUE = re.compile(r"\b(bearer|basic)\s+\S|authori[sz]ation\s*[:=]"
                           r"|(api[-_]?key|auth[-_]?token|access[-_]?token|token|secret|passw(or)?d)\s*[:=]\s*\S"
                           r"|^--?(auth|token|password|api-?key|access-?token)\b|://[^/\s:@]+:[^@\s]+@", re.I)
_MISSING = object()
SECRET_NOTE = "differs (a secret: values not shown)"


def is_secret(key: str) -> bool:
    """A dotted key any part of which names a secret (``serve.token_command``, ``sources.x.api_key``)."""
    return any(_SECRET.search(part) for part in key.split("."))


def _holds_secret(value) -> bool:
    if isinstance(value, Mapping):
        return any(is_secret(str(k)) or _holds_secret(v) for k, v in value.items())
    if isinstance(value, list):
        return any(_holds_secret(v) for v in value)
    return isinstance(value, str) and bool(_SECRET_VALUE.search(value))


def _leaves(tree: Mapping, prefix: str = "") -> dict[str, Any]:
    """Every dotted key a file sets: dicts open up, anything else (lists, null, numbers) is one value."""
    out: dict[str, Any] = {}
    for k, v in tree.items():
        key = f"{prefix}{k}"
        if isinstance(v, Mapping) and v:
            out.update(_leaves(v, f"{key}."))
        else:
            out[key] = v
    return out


def _at(tree: Mapping, key: str):
    node: Any = tree
    for part in key.split("."):
        if not isinstance(node, Mapping) or part not in node:
            return _MISSING
        node = node[part]
    return node


def _order(key: str) -> tuple:
    return (SWITCHES.index(key), "") if key in SWITCHES else (len(SWITCHES), key)


def _row(key: str, live, overlay, live_set: bool, overlay_set: bool) -> dict:
    secret = is_secret(key) or _holds_secret(live) or _holds_secret(overlay)
    row: dict[str, Any] = {"key": key, "switch": key in SWITCHES, "secret": secret,
                           "live_set": live_set, "overlay_set": overlay_set}
    if secret:
        row["note"] = SECRET_NOTE
    else:
        row["live"] = None if live is _MISSING else live
        row["overlay"] = None if overlay is _MISSING else overlay
    return row


def _settings_key(key: str, *trees: Mapping) -> str:
    """The key a row is about: the shortest prefix at which the two effective trees stop both being groups (so a
    group in one file and ``null`` in the other is one row, ``coordinates``, not one per member)."""
    parts = key.split(".")
    for n in range(1, len(parts)):
        prefix = ".".join(parts[:n])
        if not all(isinstance(_at(t, prefix), Mapping) for t in trees):
            return prefix
    return key


def compare(live: Mapping, overlay: Mapping) -> list[dict]:
    """The settings the overlay sets that the live file does not give the same value, as rows (switches first)."""
    return report(live, overlay)["differences"]


def report(live: Mapping, overlay: Mapping) -> dict:
    """``{"differences": [...], "only_in_live": [...]}`` for two config files' contents (see the module doc)."""
    # Neither ``version`` nor a legacy ``schedule`` block survives a rebuild (``migrate-config`` drops both), so neither
    # is drift.
    live = {k: v for k, v in live.items() if k not in ("version", "schedule")}
    overlay = {k: v for k, v in overlay.items() if k not in ("version", "schedule")}
    eff_live, eff_overlay = deep_merge(DEFAULTS, live), deep_merge(DEFAULTS, overlay)
    live_keys = {_settings_key(k, eff_live, eff_overlay) for k in _leaves(live)}
    overlay_keys = {_settings_key(k, eff_live, eff_overlay) for k in _leaves(overlay)}
    differences, only_live = [], []
    for key in sorted(live_keys | overlay_keys, key=_order):
        a, b = _at(eff_live, key), _at(eff_overlay, key)
        if a == b and isinstance(a, bool) == isinstance(b, bool):  # (1 is not true: a switch refuses it)
            continue
        set_live = _at(live, key) is not _MISSING
        set_overlay = _at(overlay, key) is not _MISSING
        (differences if key in overlay_keys else only_live).append(_row(key, a, b, set_live, set_overlay))
    return {"differences": differences, "only_in_live": only_live}


def failing(result: Mapping) -> bool:
    """Exit 1: a setting the overlay sets differs, or a switch is set only in the live file (a rebuild loses it)."""
    return bool(result["differences"]) or any(r["switch"] for r in result["only_in_live"])
