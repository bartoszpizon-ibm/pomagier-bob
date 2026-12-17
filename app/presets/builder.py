"""
Pure functions that turn a wizard selection into project data.

No Streamlit here.  The selection is a plain dict:

    {
        "cache": "256" | "512",
        "connectivity": "fc8" | "fc16" | "gbe25" | "fc8_sas",
        "capacity_range": "r1".."r4",
        "capacity": <drive count, int>,
        "shipping": "standard" | "premium",
        "term": 3 | 5,
        "support_type": "Advanced" | "Premium",
        "committed_fix": bool,
        "media_retention": bool,
        "sic": bool,    # IBM Storage Intelligence Control licence, default True
    }

``build_project_data`` writes a synthetic e-config CSV and runs it through the
regular ``parse_project_csv_only`` so all downstream generators receive exactly
the same dict shape as for an uploaded CSV.
"""
from __future__ import annotations

import io
from typing import Any

from app.knowledge.preset_configs import TB_TO_TIB

def fmt_cap(tb: float, label: str, pb: bool = False) -> str:
    """'212.1 Usable TB'.  ``pb`` (C300): from 1000 TB as PB truncated to 2 decimals, like the option document."""
    if pb and tb >= 1000:
        return f"{int(tb / 10) / 100:.2f} {label} PB"
    return f"{tb:g} {label} TB"


# Order of wizard steps (selection keys)
STEP_KEYS = [
    "cache", "connectivity", "capacity_range", "capacity",
    "shipping", "term", "support_type", "committed_fix", "media_retention",
]


# ─────────────────────────────────────────────────────────────────────────────
# Options & validation
# ─────────────────────────────────────────────────────────────────────────────
def get_range(model: dict, range_id: str | None) -> dict | None:
    return next((r for r in model["capacity_ranges"] if r["id"] == range_id), None)


def available_options(model: dict, selection: dict) -> dict[str, list]:
    """Options that are valid for the current partial selection."""
    rng = get_range(model, selection.get("capacity_range"))
    support_type = selection.get("support_type")
    term = selection.get("term")
    mr = model["media_retention"]
    return {
        "cache": model["cache_options"],
        "connectivity": model["connectivity_options"],
        "capacity_range": model["capacity_ranges"],
        "capacity": rng["options"] if rng else [],
        "shipping": model["shipping_options"],
        "term": list(model["support_terms"]),
        "support_type": list(model["support_types"]),
        "committed_fix": [False, True] if support_type in model["committed_fix_types"] else [False],
        "media_retention": (
            [False, True]
            if support_type in mr["types"] and term in mr["feature_by_term"]
            else [False]
        ),
    }


def sanitize_selection(model: dict, selection: dict) -> dict:
    """Drop choices that are no longer valid after an upstream change."""
    sel = dict(selection)
    opts = available_options(model, sel)
    if sel.get("capacity") not in [o["count"] for o in opts["capacity"]]:
        sel.pop("capacity", None)
    if sel.get("committed_fix") and True not in opts["committed_fix"]:
        sel["committed_fix"] = False
    if sel.get("media_retention") and True not in opts["media_retention"]:
        sel["media_retention"] = False
    return sel


def is_complete(model: dict, selection: dict) -> bool:
    sel = sanitize_selection(model, selection)
    required = ["cache", "connectivity", "capacity_range", "capacity",
                "shipping", "term", "support_type"]
    return all(sel.get(k) not in (None, "") for k in required)


def _find(options: list[dict], key: str, value: Any) -> dict:
    return next(o for o in options if o[key] == value)


# ─────────────────────────────────────────────────────────────────────────────
# Feature list
# ─────────────────────────────────────────────────────────────────────────────
def build_feature_list(model: dict, selection: dict) -> list[dict]:
    """
    Hardware lines (excluding the model line and the support product):
    [{"code", "description", "qty", "unit_price", "price"}], sorted by code.
    ``price`` is None for N/C lines.
    """
    sel = sanitize_selection(model, selection)
    prices = model["prices"]
    descs = model["descriptions"]
    qty_by_code: dict[str, int] = {}

    def add(code: str, qty: int) -> None:
        qty_by_code[code] = qty_by_code.get(code, 0) + qty

    for code, _desc, qty in model["fixed_items"]:
        add(code, qty)
    for code, qty in _find(model["cache_options"], "id", sel["cache"])["items"]:
        add(code, qty)
    for code, qty in _find(model["connectivity_options"], "id", sel["connectivity"])["items"]:
        add(code, qty)
    rng = get_range(model, sel["capacity_range"])
    # Bundled capacity (C300: base + increments) lists its features explicitly
    for code, qty in _capacity_option(model, sel).get("items", [(rng["drive_feature"], sel["capacity"])]):
        add(code, qty)
    add(_find(model["shipping_options"], "id", sel["shipping"])["feature"], 1)

    sup = model["support"][(sel["term"], sel["support_type"], bool(sel.get("committed_fix")))]
    add(sup["feature"], 1)

    mr = model["media_retention"]
    if sel.get("media_retention"):
        add(mr["feature_by_term"][sel["term"]], 1)

    fixed_desc = {c: d for c, d, _ in model["fixed_items"]}
    lines = []
    for code, qty in sorted(qty_by_code.items()):
        if code == sup["feature"]:
            desc, unit = sup["feature_desc"], None
        elif code in (mr["feature_by_term"].get(sel["term"]),) and sel.get("media_retention"):
            desc, unit = mr["feature_desc"], None
        else:
            desc = descs.get(code) or fixed_desc.get(code, code)
            unit = prices.get(code)
        if code == "ALH0":
            unit = None
        price = None if unit is None else round(unit * qty, 2)
        lines.append({"code": code, "description": desc, "qty": qty,
                      "unit_price": unit, "price": price})
    return lines


def shipping_charge(model: dict, selection: dict) -> float:
    """Non-discountable S&H charge (per shipping option when the model defines it)."""
    ship = next((o for o in model["shipping_options"] if o["id"] == selection.get("shipping")), None)
    return (ship or {}).get("charge", model["shipping_charge"])


def compute_prices(model: dict, selection: dict) -> dict[str, float]:
    """Totals in model currency."""
    sel = sanitize_selection(model, selection)
    hw_items = round(model["prices"][model["model_code"]]
                     + sum(l["price"] or 0.0 for l in build_feature_list(model, sel)), 2)
    sup = model["support"][(sel["term"], sel["support_type"], bool(sel.get("committed_fix")))]
    support_price = round(hw_items * sup["pct"], 2)
    sw_price = round(sum(r["price"] for r in _software_rows(model, sel)), 2)
    return {
        "hw_items": hw_items,
        "support": support_price,
        "hardware_total": round(hw_items + support_price, 2),
        "software": sw_price,
        "system_total": round(hw_items + support_price + sw_price, 2),
        "shipping": shipping_charge(model, sel),
    }


def _capacity_option(model: dict, sel: dict) -> dict:
    """The selected capacity option ({} while the selection is incomplete)."""
    rng = get_range(model, sel.get("capacity_range"))
    return next((o for o in (rng or {}).get("options", []) if o["count"] == sel.get("capacity")), {})


# IBM Storage Intelligence Control = the 5608-PC2 licence + its SWMA (5608-B22 / 5608-B24)
SIC_PRODUCTS = ("5608-PC2", "5608-B22", "5608-B24")


def _software_rows(model: dict, sel: dict) -> list[dict]:
    with_sic = sel.get("sic", True)      # included by default
    sw_qty = _capacity_option(model, sel).get("sw_qty", 1)
    rows = []
    for r in model["software"][sel["term"]]:
        if r.get("premium_only") and sel["support_type"] != "Premium":
            continue
        if not with_sic and r["product"] in SIC_PRODUCTS:
            continue
        if r.get("per_capacity"):      # licensed per capacity option (C300)
            r = dict(r, qty=sw_qty, price=round(r["unit_price"] * sw_qty, 2))
        rows.append(r)
    return rows


def get_warnings(model: dict, selection: dict) -> list[str]:
    """Human-readable caveats for the preview step."""
    sel = sanitize_selection(model, selection)
    warns: list[str] = []
    conn = _find(model["connectivity_options"], "id", sel["connectivity"])
    if conn["fc_ports"] == 0:
        warns.append(
            "This configuration has no Fibre Channel ports (25GbE). The RFP/Exec "
            "Summary generators may print “0 FC ports” — check the document before sending."
        )
    rng = get_range(model, sel["capacity_range"])
    if rng["drive_feature"] in model.get("unverified_prices", {}):
        warns.append(
            f"Drive price {rng['drive_feature']}: "
            f"{model['unverified_prices'][rng['drive_feature']]}. Verify in e-config."
        )
    for line in build_feature_list(model, sel):
        if line["code"] in model.get("unverified_prices", {}) and line["code"] != rng["drive_feature"]:
            warns.append(f"Price {line['code']}: {model['unverified_prices'][line['code']]}.")
    sup = model["support"][(sel["term"], sel["support_type"], bool(sel.get("committed_fix")))]
    if sup.get("estimate"):
        warns.append(f"Expert Care price/code {sup['product']} is an estimate: {sup['estimate']}. "
                     "Verify in e-config.")
    if sel.get("shipping") == "premium" and model["key"] == "FS5600":
        warns.append("Premium Shipping code (AKNC) confirmed only on an FS7600 sample — verify for FS5600.")
    if sel.get("media_retention"):
        warns.append(
            "Media Retention: only feature B0PF (N/C) was added. The separate 6664-xxx product "
            "and its FS5600 price are unknown — add it in e-config."
        )
    warns.append(f"List prices from price list {model['price_list_short']} — always verify in e-config before quoting.")
    return warns


# ─────────────────────────────────────────────────────────────────────────────
# CSV + project data
# ─────────────────────────────────────────────────────────────────────────────
def _fmt(v: float | None) -> str:
    return "N/C" if v is None else f"{v:.2f}"


def build_csv_text(model: dict, selection: dict) -> str:
    """Synthetic e-config CSV (same layout the e-config exporter produces)."""
    sel = sanitize_selection(model, selection)
    totals = compute_prices(model, sel)
    sup = model["support"][(sel["term"], sel["support_type"], bool(sel.get("committed_fix")))]
    mc = model["model_code"]

    def row(*cells: str) -> str:
        return ",".join(f'"{c}"' for c in cells)

    pl = model["price_list"]
    date = pl.rsplit(" ", 1)[-1]
    out: list[str] = [
        row("Output File Name: PRESET_" + model["key"] + ".csv"),
        row("", "", "", f"{mc} #1"),
        "",
        row(f"Currency : {model['currency']}"),
        row(f"Hardware Price File : {pl}"),
        row(f"Software Price File : {pl.rsplit(' ', 1)[0]} {date.replace('/', '//', 1)}"),
        "",
        row("Configuration ID: PRESET-" + model["key"]),
        "",
        row("*******************************  HARDWARE  *******************************"),
        "",
        row("Product", "Description", "Qty", "Purchase"),
        "",
        row(mc, model["model_desc"], "1", _fmt(model["prices"][mc])),
    ]
    for l in build_feature_list(model, sel):
        out.append(row(l["code"], l["description"], str(l["qty"]), _fmt(l["price"])))
    out += [
        row("", "", "", "========="),
        row("", f"{mc} Price", "", _fmt(totals["hw_items"])),
        "",
        row("", "Non-discountable Shipping and Handling Charge", "", _fmt(totals["shipping"])),
        "",
        row(sup["product"], sup["product_desc"], "1", _fmt(totals["support"])),
        row("", "", "", "========="),
        row("", f"{sup['product']} Price", "", _fmt(totals["support"])),
        "",
        "",
        row("*******************************  SOFTWARE  *******************************"),
        "",
        row("Product", "Description", "Qty", "License"),
        "",
    ]
    for r in _software_rows(model, sel):
        out += [
            row(r["product"], r["product_desc"], "1", "N/C"),
            row(r["feature"], r["feature_desc"], str(r.get("qty", 1)),
                _fmt(r["price"] or None) if r["price"] else "N/C"),
            row("", "", "", "========="),
            row("", f"{r['product']} Price", "", _fmt(r["price"])),
            "",
            "",
        ]
    out += [
        row("*****************************  GRAND TOTALS  *****************************"),
        "",
        row("", "Hardware Price", "", _fmt(totals["hardware_total"])),
        row("", "Software OTC", "", _fmt(totals["software"])),
        row("", "", "", "========="),
        row("", "System Total", "", _fmt(totals["system_total"])),
        row("", "Non-discountable Shipping and Handling Charge", "", _fmt(totals["shipping"])),
        "",
    ]
    return "\n".join(out)


def build_project_data(model: dict, selection: dict) -> dict:
    """Parse the synthetic CSV and overwrite capacity with table values."""
    from app.parsers.econfig_parser import parse_project_csv_only

    sel = sanitize_selection(model, selection)
    csv_text = build_csv_text(model, sel)
    project = parse_project_csv_only(io.StringIO(csv_text))

    rng = get_range(model, sel["capacity_range"])
    opt = _find(rng["options"], "count", sel["capacity"])
    raw_tb, phys_tb = opt["raw_tb"], opt["physical_tb"]
    conn = _find(model["connectivity_options"], "id", sel["connectivity"])
    project.update({
        # parser counts ALB9 as 4 ports; the option table is authoritative (8 per ALB9)
        "fc_ports": conn["fc_ports"],
        # option table is authoritative (the parser assumes a 512 GB base for C300)
        "cache_gb": _find(model["cache_options"], "id", sel["cache"])["cache_gb"],
        "raw_tb": raw_tb,
        "raw_tib": round(raw_tb / TB_TO_TIB, 1),
        "usable_tb": phys_tb,
        "usable_tib": round(phys_tb / TB_TO_TIB, 1),
        "san_switches": [],
        "_preset": model["key"],
        "_preset_selection": sel,
    })
    return project


# ─────────────────────────────────────────────────────────────────────────────
# Optional Storage Modeller reports
# ─────────────────────────────────────────────────────────────────────────────
def source_csv_bytes(project: dict, uploaded_csv: bytes | None = None) -> bytes | None:
    """e-config CSV the project was built from (preset → regenerated, upload → cached)."""
    from app.knowledge.preset_configs import PRESET_MODELS
    model = PRESET_MODELS.get(project.get("_preset") or "")
    if model and project.get("_preset_selection"):
        return build_csv_text(model, project["_preset_selection"]).encode("utf-8")
    return uploaded_csv


def attach_storm_reports(project: dict, csv_bytes: bytes, capacity_source,
                         performance_source=None, perf_report_index: int = 0) -> dict:
    """Re-parse the project with Storage Modeller XLSX reports (exact capacity + performance)."""
    from app.parsers.econfig_parser import parse_project

    new = parse_project(io.BytesIO(csv_bytes), capacity_source,
                        performance_xlsx_source=performance_source,
                        perf_report_index=perf_report_index)
    new["san_switches"] = project.get("san_switches", [])
    for key in ("_preset", "_preset_selection"):
        if key in project:
            new[key] = project[key]
    if project.get("_preset"):
        new["fc_ports"] = project["fc_ports"]   # option table is authoritative (see build_project_data)
    return new


def describe_selection(model: dict, selection: dict) -> str:
    """One-line, human-readable summary of a complete selection."""
    sel = sanitize_selection(model, selection)
    cache = _find(model["cache_options"], "id", sel["cache"])
    conn = _find(model["connectivity_options"], "id", sel["connectivity"])
    rng = get_range(model, sel["capacity_range"])
    cap = _find(rng["options"], "count", sel["capacity"])
    ship = _find(model["shipping_options"], "id", sel["shipping"])
    support = f"Expert Care {sel['support_type']} {sel['term']} years"
    parts = [
        f"{cache['label'].replace(' System Memory', '')} cache",
        conn["label"],
        f"{fmt_cap(cap['physical_tb'], 'Usable', model.get('pb_units', False))} ({cap['count']} × {rng['drive_tb']:g} TB)",
        ship["label"],
        support + (" + Committed Fix" if sel.get("committed_fix") else ""),
    ]
    if sel.get("media_retention"):
        parts.append("Media Retention")
    if not sel.get("sic", True):
        parts.append("no Storage Intelligence Control")
    return " · ".join(parts)
