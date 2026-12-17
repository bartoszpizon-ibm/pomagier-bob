"""
Live price catalog loaded from IBM eConfig offering CSV files.

Files live under  INPUT-FILES/ECONFIG_FILES/<date>/offering_<model>.csv
(semicolon-separated, columns: Offering Id; Type; Feature; Description;
 Customer Setup; Country; Price Type; Price Description; Zero Priced;
 Priced Indicator; Currency; Price Value; Start Date; End Date; Last Updated)

``load_catalog(path)``  → { feature_code: {"desc": str, "price": float} }

The function is cached by Streamlit when called inside a widget run;
for plain Python use it returns a plain dict every time.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

# ── root of offering files (relative to this file) ───────────────────────────
_INPUT_DIR = Path(__file__).resolve().parent.parent.parent / "INPUT-FILES" / "ECONFIG_FILES"

# Model code → offering filename stem (without .csv)
OFFERING_FILES: dict[str, str] = {
    "5127-A20": "offering_5127A20",   # FlashSystem 5600
    "5075-A30": "offering_5075A30",   # FlashSystem 7600
    "5078-A40": "offering_5078A40",   # FlashSystem 9600
}


def _parse_price(raw: str) -> float:
    """'307,030.38' → 307030.38  (handles European thousands comma)."""
    return float(raw.replace(",", "").strip()) if raw.strip() else 0.0


def _latest_dir() -> Path | None:
    """Return the most-recently-named subdirectory of _INPUT_DIR (YYYY-MM-DD)."""
    if not _INPUT_DIR.is_dir():      # e.g. deployment without INPUT-FILES/
        return None
    dirs = sorted(
        (d for d in _INPUT_DIR.iterdir() if d.is_dir()),
        reverse=True,
    )
    return dirs[0] if dirs else None


def load_catalog(model_code: str) -> dict[str, dict]:
    """
    Load live unit prices for *model_code* from the newest offering CSV.

    Returns a dict  { feature_code: {"desc": str, "price": float} }
    where feature_code is the IBM feature/option code (e.g. "ADSL", "AHBP")
    or the offering-level price type code (e.g. "PUR" for the base unit).

    Falls back to an empty dict if the file cannot be found or parsed.
    """
    stem = OFFERING_FILES.get(model_code)
    if not stem:
        return {}

    # Search newest date directory first, then the root.
    search_dirs: list[Path] = []
    latest = _latest_dir()
    if latest:
        search_dirs.append(latest)
    search_dirs.append(_INPUT_DIR)

    csv_path: Path | None = None
    for d in search_dirs:
        candidate = d / f"{stem}.csv"
        if candidate.is_file():
            csv_path = candidate
            break

    if csv_path is None:
        return {}

    catalog: dict[str, dict] = {}
    try:
        with csv_path.open(encoding="utf-8-sig", newline="") as fh:
            reader = csv.DictReader(fh, delimiter=";")
            for row in reader:
                row_type  = row.get("Type", "").strip()
                feature   = row.get("Feature", "").strip()
                price_type = row.get("Price Type", "").strip()
                desc      = row.get("Description", "").strip()
                price_raw = row.get("Price Value", "").strip()
                priced    = row.get("Priced Indicator", "").strip().lower()

                # Only Purchase prices, only priced (Yes) rows.
                if price_type != "PUR" or priced != "yes":
                    continue

                price = _parse_price(price_raw)

                if row_type == "Offering":
                    # Base unit purchase price — key is offering id (model code without dash)
                    offering_id = row.get("Offering Id", "").strip()
                    # Normalise "5127A20" → "5127-A20" style for lookup
                    normed = re.sub(r"^(\d{4})([A-Z]\d{2})$", r"\1-\2", offering_id)
                    catalog[normed] = {"desc": desc, "price": price}
                elif row_type == "Feature" and feature:
                    catalog[feature] = {"desc": desc, "price": price}
    except Exception:  # noqa: BLE001
        return {}

    return catalog


def get_price(catalog: dict[str, dict], code: str, fallback: float | None = None) -> float | None:
    """Return the unit price for *code* from *catalog*, or *fallback*."""
    entry = catalog.get(code)
    if entry is not None:
        return entry["price"]
    return fallback


def catalog_date(model_code: str) -> str:
    """Best-effort date string of the loaded catalog file (YYYY-MM-DD or '')."""
    latest = _latest_dir()
    if latest:
        stem = OFFERING_FILES.get(model_code)
        if stem and (latest / f"{stem}.csv").is_file():
            return latest.name
    return ""


def get_live_model(model: dict) -> dict:
    """Return a copy of *model* with unit prices updated from the offering CSV.

    If no offering file is available, the original model is returned unchanged.
    The returned dict is a **shallow copy with a new ``prices`` dict** — the
    module-level preset dict is never mutated.

    Extra keys added:
      ``_live``      bool — True when prices came from an offering file
      ``_live_date`` str  — YYYY-MM-DD of the offering file used ('' if not live)
    """
    mc  = model.get("model_code", "")
    cat = load_catalog(mc)
    date = catalog_date(mc)

    if not cat:
        return dict(model, _live=False, _live_date="")

    # Shallow-copy prices dict and overlay offering values.
    new_prices = dict(model.get("prices", {}))
    for code in list(new_prices.keys()):
        p = get_price(cat, code)
        if p is not None:
            new_prices[code] = p

    # Also update the base model-code price (e.g. "5078-A40").
    base_p = get_price(cat, mc)
    if base_p is not None:
        new_prices[mc] = base_p

    return dict(model, prices=new_prices, _live=True, _live_date=date)
