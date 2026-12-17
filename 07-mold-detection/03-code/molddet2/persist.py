"""Atomic save/load of the detector state: one .npz holding arrays plus a JSON meta block (design 7.3)."""
from __future__ import annotations

import dataclasses
import json
import os
import pathlib
import tempfile

import numpy as np

from .refstore import Ring
from .state import AlarmState, CamState

_RINGS = ("ring", "pending")
_INT_KEY_TABLES = ("table_green", "table_white")
FORMAT = 2


class StateError(RuntimeError):
    """A state file exists but cannot be used; the run stops instead of silently starting over (review M5)."""


def _default(o):
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    raise TypeError(f"not serialisable: {type(o)}")


def save_state(state: CamState, path: str | pathlib.Path) -> None:
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    arrays: dict[str, np.ndarray] = {}
    meta: dict = {"format": FORMAT}
    for f in dataclasses.fields(state):
        v = getattr(state, f.name)
        if f.name in _RINGS:
            for rf in dataclasses.fields(Ring):
                arrays[f"{f.name}.{rf.name}"] = getattr(v, rf.name)
        elif isinstance(v, np.ndarray):
            arrays[f.name] = v
        elif isinstance(v, AlarmState):
            meta[f.name] = dataclasses.asdict(v)
        else:
            meta[f.name] = v
    arrays["__meta__"] = np.frombuffer(json.dumps(meta, default=_default).encode(), dtype=np.uint8)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".npz")
    try:
        with os.fdopen(fd, "wb") as fh:
            np.savez(fh, **arrays)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def load_state(path: str | pathlib.Path) -> CamState | None:
    """The saved state, or None if the file is missing, unreadable or from another format."""
    p = pathlib.Path(path)
    if not p.is_file():
        return None
    try:
        with np.load(p, allow_pickle=False) as z:
            meta = json.loads(bytes(z["__meta__"]).decode())
            if meta.get("format") != FORMAT:
                return None
            kw: dict = {}
            for f in dataclasses.fields(CamState):
                if f.name in _RINGS:
                    kw[f.name] = Ring(**{rf.name: z[f"{f.name}.{rf.name}"] for rf in dataclasses.fields(Ring)})
                elif f.name in z.files:
                    kw[f.name] = z[f.name]
                elif f.name == "alarm":
                    kw[f.name] = AlarmState(**meta["alarm"])
                elif f.name in meta:
                    v = meta[f.name]
                    kw[f.name] = {int(k): x for k, x in v.items()} if f.name in _INT_KEY_TABLES else v
            return CamState(**kw)
    except (OSError, ValueError, KeyError, json.JSONDecodeError, TypeError):
        return None
