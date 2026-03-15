from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, Optional, Sequence

from django.conf import settings
from django.core.management.base import CommandError


# -------------------------
# Base data root resolution
# -------------------------

def default_data_root() -> Path:
    # settings.BASE_DIR should be apps/backend
    candidate = (Path(settings.BASE_DIR) / "data").resolve()
    if candidate.exists():
        return candidate

    # Fallback: find manage.py and use its folder (works even if BASE_DIR changes)
    # Walk up until we find manage.py
    here = Path(__file__).resolve()
    for parent in [here] + list(here.parents):
        maybe_manage = parent / "manage.py"
        if maybe_manage.exists():
            return (parent / "data").resolve()

    # last resort
    return candidate


# -------------------------
# Discovery (generic)
# -------------------------

@dataclass(frozen=True)
class PickOption:
    path: Path
    label: str


def discover_dirs(
    data_root: Path,
    *,
    dir_name: Optional[str] = None,
    predicate: Optional[Callable[[Path], bool]] = None,
    labeler: Optional[Callable[[Path, Path], str]] = None,
) -> list[PickOption]:
    """
    Discover directories under data_root.

    - dir_name: if set, uses rglob(dir_name) and keeps only directories with that name.
    - predicate: additional filter for candidates.
    - labeler: builds human-friendly label.
    """
    data_root = data_root.resolve()

    if dir_name:
        candidates = [p for p in data_root.rglob(dir_name) if p.is_dir()]
    else:
        # If no dir_name is given, scan all directories (can be expensive)
        candidates = [p for p in data_root.rglob("*") if p.is_dir()]

    if predicate:
        candidates = [p for p in candidates if predicate(p)]

    # stable order
    candidates = sorted({p.resolve() for p in candidates}, key=lambda x: str(x))

    def _label(p: Path) -> str:
        if labeler:
            return labeler(p, data_root)
        try:
            return p.relative_to(data_root).as_posix()
        except Exception:
            return str(p)

    return [PickOption(path=p, label=_label(p)) for p in candidates]


# -------------------------
# Prompting (generic)
# -------------------------

def prompt_choice(
    options: Sequence[PickOption],
    *,
    title: str,
    non_interactive: bool = False,
) -> Path:
    """
    Interactive picker. Returns chosen option.path.

    In non_interactive mode: raises CommandError if >1 option or if none.
    """
    if not options:
        raise CommandError("No matching entries found.")

    if non_interactive:
        if len(options) == 1:
            return options[0].path
        raise CommandError(
            f"{title}: multiple matches found in --non-interactive mode. "
            "Provide an explicit path or make the selector more specific."
        )

    print(f"\n{title}\n")
    for i, opt in enumerate(options, start=1):
        print(f"  [{i}] {opt.label}")
    print("\n  [0] Cancel\n")

    while True:
        raw = input("Enter number: ").strip()
        if raw == "0":
            raise CommandError("Cancelled.")
        if raw.isdigit():
            idx = int(raw)
            if 1 <= idx <= len(options):
                return options[idx - 1].path
        print(f"Invalid choice: {raw}. Please enter 1..{len(options)} or 0 to cancel.")
