"""
Streamlit UI for the guided configurator (preset wizard).

State lives in ``st.session_state["preset_model"]`` (selected tile) and widget
keys prefixed with ``preset_w_``.  The wizard never touches ``project_data``
itself — ``render_wizard`` returns a project dict only when the user confirms.
"""
from __future__ import annotations

import io
from pathlib import Path
from typing import Callable

import streamlit as st

from app.knowledge.preset_configs import PRESET_MODELS, PRESET_TILE_LABELS
from app.knowledge.econfig_catalog import catalog_date, get_live_model, get_price, load_catalog
from app.parsers.econfig_parser import scan_performance_reports
from app.presets.builder import (
    attach_storm_reports, available_options, build_feature_list, build_project_data,
    compute_prices, describe_selection, fmt_cap, get_range, get_warnings, is_complete,
    sanitize_selection, source_csv_bytes,
)

_IMG_DIR = Path(__file__).resolve().parent.parent / "assets" / "images"
_TILE_IMAGES = {"FS5600": "5127-A20.png", "FS7600": "IBM-FS7600-FS.png",
                "FS9600": "IBM-FS9600-FS.png", "FSC300": "IBM-FSc200-FS.png"}


def _metric(label: str, value: str, delta: str = "") -> str:
    d = f'<div class="ibm-metric-delta">{delta}</div>' if delta else ""
    return (f'<div class="ibm-metric"><div class="ibm-metric-label">{label}</div>'
            f'<div class="ibm-metric-value">{value}</div>{d}</div>')


def _pick(label: str, key: str, options: list, fmt: Callable) -> object:
    """Selectbox with no default; returns the chosen option or None."""
    return st.selectbox(label, options, index=None, key=key, format_func=fmt,
                        placeholder="Select…")


# ── Wizard step CSS ──────────────────────────────────────────────────────────
_WIZARD_CSS = """
<style>
/* Step tracker — each row is a separate flex container */
.wiz-steps-bar {
  display: flex; align-items: center;
  width: 100%; margin-bottom: 10px;
}
.wiz-steps-bar:last-of-type { margin-bottom: 20px; }
.wiz-step-dot {
  display: flex; align-items: center; gap: 6px; flex-shrink: 0;
}
.wiz-dot {
  width: 32px; height: 32px; border-radius: 50%;
  font-size: 12px; font-weight: 700;
  display: flex; align-items: center; justify-content: center;
  flex-shrink: 0; font-family: 'IBM Plex Sans', sans-serif;
  transition: background .15s;
}
.wiz-dot.done   { background: #24a148; color: #fff; }
.wiz-dot.active { background: #0f62fe; color: #fff; box-shadow: 0 0 0 4px #d0e2ff; }
.wiz-dot.todo   { background: #e8e8e8; color: #8d8d8d; }
.wiz-step-label { font-size: 11px; font-family: 'IBM Plex Sans', sans-serif; white-space: nowrap; }
.wiz-step-label.done   { color: #24a148; font-weight: 600; }
.wiz-step-label.active { color: #0f62fe; font-weight: 700; }
.wiz-step-label.todo   { color: #8d8d8d; }
.wiz-step-line {
  flex: 1; height: 2px; min-width: 10px;
  background: #e8e8e8; margin: 0 4px;
}
.wiz-step-line.done { background: #24a148; }

/* Done chips row */
.wiz-chips { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 20px; }
.wiz-chip {
  display: flex; align-items: center; gap: 6px;
  background: #f4f4f4; border: 1px solid #c6c6c6;
  border-radius: 16px; padding: 4px 12px 4px 8px;
  font-size: 12px; font-family: 'IBM Plex Sans', sans-serif;
  color: #161616;
}
.wiz-chip-label { font-size: 10px; font-weight: 700; text-transform: uppercase;
  letter-spacing: .06em; color: #8d8d8d; margin-right: 2px; }
.wiz-chip-val { font-weight: 600; }
.wiz-chip-done { background: #defbe6; border-color: #42be65; color: #0e6027; }

/* Price sidebar */
.wiz-price-box {
  background: #f4f4f4; border: 1px solid #e8e8e8;
  border-top: 3px solid #0f62fe;
  padding: 20px 18px; position: sticky; top: 72px;
}
.wiz-price-eyebrow { font-size: 10px; font-weight: 700; text-transform: uppercase;
  letter-spacing: .08em; color: #525252; margin-bottom: 12px;
  font-family: 'IBM Plex Sans', sans-serif; }
.wiz-price-main { font-size: 26px; font-weight: 300; color: #0f62fe;
  font-family: 'IBM Plex Mono', monospace; line-height: 1.1; }
.wiz-price-cur { font-size: 14px; font-weight: 600; color: #525252; margin-left: 4px; }
.wiz-price-note { font-size: 11px; color: #8d8d8d; margin-top: 6px; line-height: 1.5;
  font-family: 'IBM Plex Sans', sans-serif; }
.wiz-price-row { display: flex; justify-content: space-between;
  font-size: 12px; color: #525252; padding: 5px 0;
  border-bottom: 1px solid #e8e8e8;
  font-family: 'IBM Plex Sans', sans-serif; }
.wiz-price-row:last-child { border-bottom: none; }
.wiz-price-row .val { font-family: 'IBM Plex Mono', monospace; color: #161616; font-size: 12px; }
.wiz-price-total-row { display: flex; justify-content: space-between;
  font-size: 13px; font-weight: 700; color: #161616;
  padding: 8px 0 0 0; margin-top: 4px;
  border-top: 2px solid #c6c6c6;
  font-family: 'IBM Plex Sans', sans-serif; }
.wiz-price-total-row .val { font-family: 'IBM Plex Mono', monospace; color: #0f62fe; font-size: 14px; }

/* Active step card */
.wiz-active-card {
  border: 1px solid #78a9ff; border-top: 3px solid #0f62fe;
  background: #fff; padding: 20px 20px 16px; margin-bottom: 4px;
}
.wiz-active-title { font-size: 14px; font-weight: 700; color: #0f62fe;
  margin-bottom: 4px; font-family: 'IBM Plex Sans', sans-serif; }
.wiz-active-hint { font-size: 12px; color: #525252; margin-bottom: 12px; line-height: 1.5;
  font-family: 'IBM Plex Sans', sans-serif; }
</style>
"""

# Descriptions shown under each step widget
_STEP_HINTS: dict[str, str] = {
    "cache":      "System memory for caching I/O operations — larger cache improves read performance.",
    "connectivity": "Host interface type and number of ports connecting the array to your SAN/network.",
    "capacity_range": "Choose the FlashCore Module size. Larger modules = fewer drives for the same capacity.",
    "capacity":   "Number of drives (FCM) installed. More drives = higher raw capacity and better parallelism.",
    "shipping":   "Standard: regular delivery. Premium: express / high-priority handling.",
    "term":       "Expert Care contract length. 5-year contracts offer a lower effective annual cost.",
    "support_type": "Advanced: business hours response. Premium: 24×7 with 4h hardware replacement.",
    "committed_fix": "IBM commits to a 24-hour fix time. Requires Expert Care Premium.",
    "media_retention": "Customer keeps failed drives — required for data security classifications.",
    "sic":        "IBM Storage Intelligence Control — AI-powered anomaly detection and insights platform.",
}


@st.cache_data(show_spinner=False)
def _thumb_data_uri(filename: str, max_px: int = 640) -> str:
    """Downscaled PNG as a data URI (the originals are up to 1920 px / 1 MB)."""
    import base64
    import io
    from PIL import Image
    path = _IMG_DIR / filename
    if not path.is_file():
        return ""
    im = Image.open(path).convert("RGBA")
    # Crop transparent / white margins (some sources are 1000×1000 with the array in a thin strip)
    alpha = im.getchannel("A").point(lambda v: 255 if v > 10 else 0)
    white = Image.new("RGB", im.size, (255, 255, 255))
    white.paste(im, mask=im.getchannel("A"))
    from PIL import ImageChops
    nonwhite = ImageChops.difference(white, Image.new("RGB", im.size, (255, 255, 255))) \
        .convert("L").point(lambda v: 255 if v > 12 else 0)
    bbox = ImageChops.multiply(alpha, nonwhite).getbbox()
    if bbox:
        im = im.crop(bbox)
    im.thumbnail((max_px, max_px))
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


_TILE_CSS = """
<style>
.preset-img-frame{height:110px;display:flex;align-items:center;justify-content:center;
  background:#fff;border:1px solid #e0e0e0;padding:6px;box-sizing:border-box;margin-bottom:8px;}
.preset-img-frame img{width:100%;height:100%;object-fit:contain;display:block;}
.preset-img-frame.soon img{opacity:.35;filter:grayscale(1);}
.preset-name{font-size:14px;font-weight:600;color:#161616;text-align:center;line-height:1.3;}
/* padding-bottom keeps the caption clear of the button: Streamlit pulls the next
   element up under a markdown block (negative bottom margin) */
.preset-sub{font-size:11px;color:#6f6f6f;text-align:center;line-height:1.3;padding-bottom:18px;}
[class*="st-key-preset_card_"]{padding:10px !important;gap:.5rem !important;}
[class*="st-key-preset_card_"] button{min-height:34px !important;padding:2px 8px !important;font-size:13px !important;}
</style>
"""



# ── Guided stepper: left rail (all steps) + one active step in the middle ────
_RAIL_CSS = """
<style>
[class*="st-key-rail_"] { position: relative; padding: 0 0 18px 44px !important; gap: 0 !important; min-height: 62px; }
[class*="st-key-rail_"]::before {
  position: absolute; left: 0; top: 0; width: 30px; height: 30px; border-radius: 50%;
  display: flex; align-items: center; justify-content: center; box-sizing: border-box;
  font-size: 13px; font-weight: 700; font-family: 'IBM Plex Sans', sans-serif; z-index: 1;
}
[class*="st-key-rail_"]::after {
  content: ""; position: absolute; left: 14px; top: 34px; bottom: 2px; width: 2px; background: #e0e0e0;
}
[class*="st-key-rail_"] [data-testid="stElementContainer"] { margin: 0 !important; }
[class*="st-key-rail_"] .stButton > button,
[class*="st-key-rail_"] .stButton > button:not([kind="primary"]),
[class*="st-key-rail_"] .stButton > button:disabled {
  background: transparent !important; border: none !important; box-shadow: none !important;
  opacity: 1 !important; padding: 5px 0 0 !important; min-height: 0 !important; height: auto !important;
  width: auto !important; justify-content: flex-start !important; border-radius: 0 !important;
}
[class*="st-key-rail_"] .stButton > button p,
[class*="st-key-rail_"] .stButton > button:not([kind="primary"]) p,
[class*="st-key-rail_"] .stButton > button:disabled p {
  font-size: 14px !important; font-weight: 600 !important; text-align: left; white-space: nowrap;
}
[class*="st-key-rail_"] .stButton > button:not(:disabled):hover { background: transparent !important; }
[class*="st-key-rail_"] .stButton > button:not(:disabled):hover p { color: #0f62fe !important; text-decoration: underline; }
.wr-val { font-size: 12px; color: #525252; line-height: 1.35; margin-top: -2px; }
.wr-val.off { color: #a8a8a8; }

/* Active step panel */
.st-key-wiz_panel { background: #fff; border: 1px solid #e0e0e0; border-top: 3px solid #0f62fe;
  padding: 22px 26px 20px !important; }
.wp-eyebrow { font-size: 11px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase;
  color: #0f62fe; font-family: 'IBM Plex Sans', sans-serif; }
.wp-title { font-size: 24px; font-weight: 300; color: #161616; margin: 2px 0 4px;
  font-family: 'IBM Plex Sans', sans-serif; }
.wp-hint { font-size: 13px; color: #525252; line-height: 1.5; margin-bottom: 14px; }
.st-key-wiz_panel [role="radiogroup"] { gap: 8px !important; }
.st-key-wiz_panel [role="radiogroup"] > label {
  width: 100%; margin: 0 !important; padding: 12px 14px; background: #fff;
  border: 1px solid #e0e0e0; cursor: pointer; transition: border-color .12s, background .12s; }
.st-key-wiz_panel [role="radiogroup"] > label:hover { border-color: #0f62fe; background: #f6f9ff; }
.st-key-wiz_panel [role="radiogroup"] > label:has(input:checked) { border-color: #0f62fe; background: #edf5ff; }
</style>
"""

_OPTIONAL = ("committed_fix", "media_retention", "sic")

# key -> (panel title, subtitle)
_STEP_TITLES = {
    "cache":           ("Cache",                    "System memory"),
    "connectivity":    ("Connectivity",             "Host interface"),
    "capacity_range":  ("Drive type",               "FlashCore Module size"),
    "capacity":        ("Capacity",                 "Number of drives"),
    "shipping":        ("Shipping",                 "Delivery option"),
    "term":            ("Expert Care — Term",       "Support contract length"),
    "support_type":    ("Expert Care — Service level", "Support type"),
    "committed_fix":   ("Committed Fix",            "24-hour fix time"),
    "media_retention": ("Media Retention",          "Keep failed drives"),
    "sic":             ("SIC Licence",              "Storage Intelligence Control"),
}


def _select_model(key: str) -> None:
    if st.session_state.get("preset_model") != key:
        for k in [k for k in st.session_state if str(k).startswith("preset_w_")]:
            del st.session_state[k]
        st.session_state["preset_sel"] = {}
        st.session_state["preset_seen"] = []
    st.session_state["preset_model"] = key
    st.session_state["preset_focus"] = None
    st.rerun()


def _model_panel() -> None:
    chosen = st.session_state.get("preset_model")
    st.markdown(_TILE_CSS, unsafe_allow_html=True)
    if chosen:
        st.markdown(
            f"<style>.st-key-preset_card_{chosen}{{border:2px solid #0f62fe !important;"
            f"background:#f0f5ff;}}</style>", unsafe_allow_html=True)
    items = list(PRESET_MODELS.items())
    for i in range(0, len(items), 2):
        cols = st.columns(2, gap="small")
        for col, (key, data) in zip(cols, items[i:i + 2]):
            with col:
                with st.container(border=True, key=f"preset_card_{key}"):
                    uri = _thumb_data_uri(_TILE_IMAGES.get(key, ""))
                    img = f'<img src="{uri}" alt="{PRESET_TILE_LABELS[key]}">' if uri else ""
                    st.markdown(
                        f'<div class="preset-img-frame{"" if data else " soon"}">{img}</div>'
                        f'<div class="preset-name">{PRESET_TILE_LABELS[key]}</div>'
                        f'<div class="preset-sub">{"Ready-made configs" if data else "Coming soon"}</div>',
                        unsafe_allow_html=True)
                    if data is None:
                        st.button("Coming soon", key=f"preset_tile_{key}", disabled=True, width="stretch")
                    elif st.button("✓ Selected" if chosen == key else "Select",
                                   key=f"preset_tile_{key}", width="stretch",
                                   type="primary" if chosen == key else "secondary"):
                        _select_model(key)



# Step definitions: (key, short_label, required)
_STEPS = [
    ("cache",          "Cache",          True),
    ("connectivity",   "Connectivity",   True),
    ("capacity_range", "Drive type",     True),
    ("capacity",       "Capacity",       True),
    ("shipping",       "Shipping",       True),
    ("term",           "EC term",        True),
    ("support_type",   "EC type",        True),
    ("committed_fix",  "Committed Fix",  False),
    ("media_retention","Media Retain.",  False),
    ("sic",            "SIC licence",    False),
]


def _step_value_label(model: dict, sel: dict, key: str) -> str:
    """Short human label for a completed step."""
    v = sel.get(key)
    if v is None or v is False:
        return ""
    if key == "cache":
        opt = next((o for o in model["cache_options"] if o["id"] == v), None)
        return opt["label"] if opt else v
    if key == "connectivity":
        opt = next((o for o in model["connectivity_options"] if o["id"] == v), None)
        return opt["label"] if opt else v
    if key == "capacity_range":
        rng = get_range(model, v)
        return rng["label"] if rng else v
    if key == "capacity":
        rng = get_range(model, sel.get("capacity_range"))
        opt = next((o for o in (rng or {}).get("options", []) if o["count"] == v), None)
        return f"{opt['raw_tb']:g} TB raw ({v} drives)" if opt else str(v)
    if key == "shipping":
        opt = next((o for o in model["shipping_options"] if o["id"] == v), None)
        return opt["label"] if opt else v
    if key == "term":
        return f"{v} years"
    if key == "support_type":
        return str(v)
    if key == "committed_fix":
        return "Yes" if v else ""
    if key == "media_retention":
        return "Yes" if v else ""
    if key == "sic":
        return "Included" if v else "Excluded"
    return str(v)


# ── Stepper state (kept in our own dicts: Streamlit drops widgets that are not rendered) ──
def _seen() -> list:
    return list(st.session_state.get("preset_seen", []))


def _store(key: str, val) -> None:
    d = dict(st.session_state.get("preset_sel", {}))
    if key == "capacity_range" and d.get("capacity_range") != val:
        d.pop("capacity", None)
    d[key] = val
    st.session_state["preset_sel"] = d


def _mark_seen(key: str) -> None:
    seen = _seen()
    if key not in seen:
        seen.append(key)
    st.session_state["preset_seen"] = seen


def _current_sel(model: dict) -> dict:
    stored = st.session_state.get("preset_sel", {})
    sel = {k: stored.get(k) for k, _sl, _req in _STEPS}
    sel["committed_fix"] = bool(sel["committed_fix"])
    sel["media_retention"] = bool(sel["media_retention"])
    sel["sic"] = True if stored.get("sic") is None else bool(stored["sic"])
    return sanitize_selection(model, sel)


def _step_available(model: dict, sel: dict, key: str) -> bool:
    if key in ("committed_fix", "media_retention"):
        return True in available_options(model, sel)[key]
    return True


def _step_done(model: dict, sel: dict, seen: list, key: str) -> bool:
    if key in _OPTIONAL:
        return key in seen or not _step_available(model, sel, key)
    return sel.get(key) not in (None, "")


def _auto_next(model: dict, sel: dict, seen: list) -> str | None:
    return next((k for k, _sl, _r in _STEPS if not _step_done(model, sel, seen, k)), None)


def _enabled(model: dict, sel: dict, seen: list, key: str) -> bool:
    keys = [k for k, _sl, _r in _STEPS]
    if key in _OPTIONAL:
        return (all(_step_done(model, sel, seen, k) for k, _sl, req in _STEPS if req)
                and _step_available(model, sel, key))
    return all(_step_done(model, sel, seen, k) for k in keys[:keys.index(key)])


def _focus(model: dict | None, sel: dict, seen: list) -> str:
    f = st.session_state.get("preset_focus")
    if f == "line":
        return "line"
    if model is None:
        return "model"
    if f == "model":
        return "model"
    if f in [k for k, _sl, _r in _STEPS] and _enabled(model, sel, seen, f):
        return f
    return _auto_next(model, sel, seen) or "done"


def _render_rail(model: dict | None, sel: dict, seen: list, focus: str,
                 chosen: str | None, line_label: str) -> None:
    items = [
        dict(key="line", num=None, title="Product line", value=line_label, done=True, enabled=True),
        dict(key="model", num=None, title="Model",
             value=PRESET_TILE_LABELS[chosen] if chosen else "Choose an array",
             done=bool(chosen), enabled=True),
    ]
    for n, (k, label, _req) in enumerate(_STEPS, 1):
        if model is None:
            items.append(dict(key=k, num=n, title=label, value="", done=False, enabled=False))
            continue
        avail = _step_available(model, sel, k)
        done = _step_done(model, sel, seen, k)
        if not avail:
            value = "Not available"
        elif k in _OPTIONAL:
            value = _optional_value(k, sel) if k in seen else ""
        else:
            value = _step_value_label(model, sel, k) if done else ""
        items.append(dict(key=k, num=n, title=label, value=value, done=done and avail,
                          enabled=_enabled(model, sel, seen, k), off=not avail))

    css = ""
    for it in items:
        k = it["key"]
        active = (k == focus)
        if active:
            bg, fg, ring, line, tcol = "#0f62fe", "#fff", "box-shadow:0 0 0 4px #d0e2ff;", "#e0e0e0", "#0f62fe"
            sym = "●" if it["num"] is None else str(it["num"])
        elif it["done"]:
            bg, fg, ring, line, tcol = "#24a148", "#fff", "", "#24a148", "#161616"
            sym = "✓"
        elif it["enabled"]:
            bg, fg, ring, line, tcol = "#e0e0e0", "#161616", "", "#e0e0e0", "#161616"
            sym = "○" if it["num"] is None else str(it["num"])
        else:
            bg, fg, ring, line, tcol = "#f4f4f4", "#a8a8a8", "", "#e0e0e0", "#a8a8a8"
            sym = "○" if it["num"] is None else str(it["num"])
        css += (f".st-key-rail_{k}::before{{content:'{sym}';background:{bg};color:{fg};{ring}}}"
                f".st-key-rail_{k}::after{{background:{line};}}"
                f".st-key-rail_{k} .stButton > button p{{color:{tcol} !important;}}")
    css += f".st-key-rail_{items[-1]['key']}::after{{display:none;}}"
    css += f".st-key-rail_{items[-1]['key']}{{padding-bottom:28px !important;}}"
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

    for it in items:
        k = it["key"]
        with st.container(key=f"rail_{k}"):
            if st.button(it["title"], key=f"railbtn_{k}", disabled=not it["enabled"]):
                st.session_state["preset_focus"] = k
                st.rerun()
            if it["value"]:
                st.markdown(f'<div class="wr-val{" off" if it.get("off") else ""}">{it["value"]}</div>',
                            unsafe_allow_html=True)


def _optional_value(key: str, sel: dict) -> str:
    v = bool(sel.get(key))
    if key == "sic":
        return "Included" if v else "Excluded"
    return "Yes" if v else "No"


def _radio_spec(model: dict, sel: dict, opts: dict, step: str):
    """(options, format_func, option -> stored value) for a single-choice step."""
    if step in ("cache", "connectivity", "capacity_range", "shipping"):
        return opts[step], (lambda o: o["label"]), (lambda o: o["id"])
    if step == "capacity":
        rng = get_range(model, sel["capacity_range"])
        pb = model.get("pb_units", False)
        return (opts["capacity"],
                lambda o: (f"{fmt_cap(o['raw_tb'], 'Raw', pb)}  ·  {fmt_cap(o['physical_tb'], 'Usable', pb)}"
                           f"  ·  {o['count']} × {rng['drive_tb']:g} TB FCM"),
                lambda o: o["count"])
    if step == "term":
        return opts["term"], (lambda o: f"{o} years"), (lambda o: o)
    return opts["support_type"], str, (lambda o: o)          # support_type


def _step_panel(model: dict, sel: dict, step: str) -> None:
    num = next(n for n, (k, _sl, _r) in enumerate(_STEPS, 1) if k == step)
    title, sub = _STEP_TITLES[step]
    st.markdown(f'<div class="wp-eyebrow">Step {num} of {len(_STEPS)} · {sub}</div>'
                f'<div class="wp-title">{title}</div>'
                f'<div class="wp-hint">{_STEP_HINTS.get(step, "")}</div>', unsafe_allow_html=True)

    if step in _OPTIONAL:
        val = st.checkbox(
            {"committed_fix": "Add Committed Fix (24h)",
             "media_retention": "Add Media Retention",
             "sic": "Include SIC licence"}[step],
            value=bool(sel.get(step)),
            key=f"preset_w_{step}_{sel.get('support_type')}_{sel.get('term')}")
        last = step == _STEPS[-1][0]
        if st.button("Finish ✓" if last else "Next step →", type="primary", key=f"wp_next_{step}"):
            _store(step, val)
            _mark_seen(step)
            st.session_state["preset_focus"] = None
            st.rerun()
        return

    options, fmt, to_val = _radio_spec(model, sel, available_options(model, sel), step)
    cur = sel.get(step)
    idx = next((i for i, o in enumerate(options) if to_val(o) == cur), None)
    suffix = f"_{sel['capacity_range']}" if step == "capacity" else ""
    chosen = st.radio(title, options, index=idx, key=f"preset_w_{step}{suffix}",
                      format_func=fmt, label_visibility="collapsed")
    if chosen is not None and to_val(chosen) != cur:
        _store(step, to_val(chosen))
        st.session_state["preset_focus"] = None
        st.rerun()
    if cur is not None and st.button("Continue →", type="primary", key=f"wp_cont_{step}"):
        st.session_state["preset_focus"] = None
        st.rerun()


def _render_price_panel(model: dict, sel: dict) -> None:
    sel_so_far = sanitize_selection(model, sel)
    cur = model["currency"]
    live_date = model.get("_live_date", "")
    live_badge = (
        f'<span style="background:#defbe6;color:#0e6027;border:1px solid #42be65;'
        f'padding:1px 6px;border-radius:2px;font-size:9px;font-weight:700;'
        f'letter-spacing:.05em;margin-left:4px">LIVE · {live_date}</span>'
        if live_date else ""
    )

    # Build price rows — only show lines for items already selected
    anything_selected = any(
        sel_so_far.get(k) not in (None, "")
        for k in ("cache", "connectivity", "capacity", "term", "support_type")
    )

    def _price_row(label: str, val: str) -> str:
        return f'<div class="wiz-price-row"><span>{label}</span><span class="val">{val}</span></div>'

    base_p    = model["prices"].get(model["model_code"], 0.0)
    hw_partial = base_p
    line_rows  = ""
    sup_row    = ""

    if anything_selected:
        line_rows += _price_row("Base unit", f"{base_p:,.0f}")

        if sel_so_far.get("cache"):
            cache_opt = next((o for o in model["cache_options"] if o["id"] == sel_so_far["cache"]), {})
            cache_items = cache_opt.get("items", [])
            if cache_items:
                cp = sum(model["prices"].get(c, 0) * q for c, q in cache_items)
                hw_partial += cp
                line_rows += _price_row("Cache upgrade", f"+{cp:,.0f}")

        if sel_so_far.get("connectivity"):
            conn_opt = next((o for o in model["connectivity_options"] if o["id"] == sel_so_far["connectivity"]), {})
            cp = sum(model["prices"].get(c, 0) * q for c, q in conn_opt.get("items", []))
            hw_partial += cp
            line_rows += _price_row(conn_opt.get("label", "Connectivity"), f"+{cp:,.0f}")

        if sel_so_far.get("capacity") and sel_so_far.get("capacity_range"):
            rng = get_range(model, sel_so_far["capacity_range"])
            if rng:
                dp = model["prices"].get(rng["drive_feature"], 0) * sel_so_far["capacity"]
                hw_partial += dp
                line_rows += _price_row(
                    f"{sel_so_far['capacity']} × FCM {rng['drive_tb']:g} TB",
                    f"+{dp:,.0f}",
                )

        if sel_so_far.get("term") and sel_so_far.get("support_type"):
            sup_key = (sel_so_far["term"], sel_so_far["support_type"], bool(sel_so_far.get("committed_fix")))
            sup_entry = model["support"].get(sup_key)
            if sup_entry:
                sup_est = round(hw_partial * sup_entry["pct"], 0)
                is_est = sup_entry.get("estimate", "")
                sup_row = _price_row(
                    f"Expert Care {sel_so_far['term']}y {sel_so_far['support_type']}"
                    + (" ≈" if is_est else ""),
                    f"+{sup_est:,.0f}",
                )

    # Total & status line
    total_html = ""
    status_html = ""
    if not anything_selected:
        status_html = (
            '<div style="font-size:11px;color:#8d8d8d;line-height:1.5;text-align:center;padding:12px 0">'
            'Select options on the left<br>to see the price estimate</div>'
        )
    elif not is_complete(model, sel_so_far):
        total_html = f"""
  <div class="wiz-price-total-row">
    <span>Partial total</span>
    <span class="val">{hw_partial:,.0f} <span style="font-size:10px;font-weight:400">{cur}</span></span>
  </div>"""
        status_html = (
            '<div style="font-size:10px;color:#8d8d8d;margin-top:6px;line-height:1.4">'
            '⟳ Updates as you complete steps</div>'
        )
    else:
        try:
            all_prices = compute_prices(model, sel_so_far)
            final_total = all_prices["system_total"]
            sup_row = _price_row(
                f"Expert Care {sel_so_far['term']}y {sel_so_far['support_type']}",
                f"+{all_prices['support']:,.0f}",
            )
            total_html = f"""
  <div class="wiz-price-total-row">
    <span>Total list price</span>
    <span class="val">{final_total:,.0f} <span style="font-size:10px;font-weight:400">{cur}</span></span>
  </div>"""
            status_html = (
                '<div style="font-size:10px;color:#24a148;margin-top:6px;line-height:1.4;font-weight:600">'
                '✓ Configuration complete</div>'
            )
        except Exception:
            pass

    st.markdown(f"""
<div class="wiz-price-box">
  <div class="wiz-price-eyebrow">List Price Estimate {live_badge}</div>
  {line_rows}
  {sup_row}
  {total_html}
  {status_html}
</div>
""", unsafe_allow_html=True)


def _take_snapshot() -> None:
    """Remember the stepper state so that "← Back" can restore it (session keys starting with
    ``preset_`` are wiped when a new project is created)."""
    import copy
    st.session_state["wiz_snapshot"] = copy.deepcopy({
        k: st.session_state[k] for k in ("preset_model", "preset_sel", "preset_seen")
        if k in st.session_state
    })


def _restore_snapshot() -> None:
    if st.session_state.pop("wiz_restore", False):
        import copy
        for k, v in (st.session_state.get("wiz_snapshot") or {}).items():
            st.session_state[k] = copy.deepcopy(v)
        st.session_state["preset_focus"] = None


def render_wizard(notif: Callable[[str, str], str],
                  section: Callable[[str], None],
                  line_picker: Callable[[], None] | None = None,
                  line_label: str = "FlashSystem + SAN") -> dict | None:
    """Screen 1.  Left: step rail · middle: active step · right: live price.
    Returns the project data when the user clicks "Next", else None."""
    _restore_snapshot()
    st.markdown(_WIZARD_CSS, unsafe_allow_html=True)
    st.markdown(_RAIL_CSS, unsafe_allow_html=True)

    chosen = st.session_state.get("preset_model")
    model = get_live_model(PRESET_MODELS[chosen]) if chosen else None
    sel = _current_sel(model) if model else {}
    seen = _seen()
    focus = _focus(model, sel, seen)

    if model:
        live_info = (
            f' <span style="font-size:10px;background:#defbe6;color:#0e6027;'
            f'border:1px solid #42be65;padding:1px 7px;border-radius:2px;'
            f'font-weight:700;letter-spacing:.05em;vertical-align:middle">'
            f'LIVE · {model["_live_date"]}</span>' if model.get("_live") else "")
        section(f"Configuration — {PRESET_TILE_LABELS[chosen]}{live_info}")

    rail_col, main_col, price_col = st.columns([1.0, 2.5, 1.1], gap="large")
    with rail_col:
        _render_rail(model, sel, seen, focus, chosen, line_label)

    result = None
    with main_col:
        with st.container(key="wiz_panel"):
            if focus == "line":
                st.markdown('<div class="wp-eyebrow">Product line</div>'
                            '<div class="wp-title">What are you configuring?</div>', unsafe_allow_html=True)
                if line_picker:
                    line_picker()
            elif focus == "model":
                st.markdown('<div class="wp-eyebrow">Model</div>'
                            '<div class="wp-title">Choose an array</div>', unsafe_allow_html=True)
                _model_panel()
            elif focus == "done":
                st.markdown('<div class="wp-eyebrow">All steps completed</div>'
                            '<div class="wp-title">Configuration ready</div>'
                            '<div class="wp-hint">Review the price on the right and continue to the summary.</div>',
                            unsafe_allow_html=True)
            else:
                _step_panel(model, sel, focus)

        if model and is_complete(model, sel):
            st.markdown(notif("ok", "<b>Selected configuration:</b> " + describe_selection(model, sel)),
                        unsafe_allow_html=True)
            pc1, pc2, pc3 = st.columns([1, 2, 1])
            with pc2:
                if st.button("Next → Summary", type="primary", width="stretch", key="preset_confirm"):
                    _take_snapshot()
                    result = build_project_data(model, sel)

    with price_col:
        if model:
            _render_price_panel(model, sel)
        else:
            st.markdown('<div class="wiz-price-box"><div class="wiz-price-eyebrow">List Price Estimate</div>'
                        '<div style="font-size:11px;color:#8d8d8d;line-height:1.5;text-align:center;padding:12px 0">'
                        'Choose a model to see<br>the price estimate</div></div>', unsafe_allow_html=True)
    return result



# ── CSS for the marketplace summary card ─────────────────────────────────────
_SUMMARY_CSS = """
<style>
/* ── Product hero card ─────────────────────────────────────────── */
.mp-card {
  display: flex; gap: 0;
  border: 1px solid #e8e8e8;
  background: #fff;
  margin-bottom: 24px;
}
.mp-card-img {
  flex: 0 0 260px; max-width: 260px;
  background: #f4f4f4;
  display: flex; align-items: center; justify-content: center;
  padding: 24px; box-sizing: border-box;
  border-right: 1px solid #e8e8e8;
}
.mp-card-img img { width: 100%; height: auto; object-fit: contain; display: block; max-height: 200px; }
.mp-card-body { flex: 1; padding: 28px 32px; display: flex; flex-direction: column; gap: 16px; }
.mp-card-eyebrow { font-size: 11px; font-weight: 600; color: #4589ff;
  text-transform: uppercase; letter-spacing: .1em; }
.mp-card-title { font-size: 26px; font-weight: 300; color: #161616; line-height: 1.25;
  margin: 0; font-family: 'IBM Plex Sans', sans-serif; }
.mp-card-desc { font-size: 14px; color: #525252; line-height: 1.6; margin: 0; }

/* ── Key metrics strip ─────────────────────────────────────────── */
.mp-metrics {
  display: flex; gap: 0; flex-wrap: wrap;
  border: 1px solid #e8e8e8; margin-bottom: 24px;
}
.mp-metric {
  flex: 1 1 160px;
  padding: 16px 20px;
  border-right: 1px solid #e8e8e8;
  border-top: 3px solid #0f62fe;
}
.mp-metric:last-child { border-right: none; }
.mp-metric-label { font-size: 10px; font-weight: 600; text-transform: uppercase;
  letter-spacing: .08em; color: #525252; margin-bottom: 6px; }
.mp-metric-value { font-size: 18px; font-weight: 400; color: #161616;
  font-family: 'IBM Plex Mono', monospace; line-height: 1.2; }
.mp-metric-sub { font-size: 11px; color: #8d8d8d; margin-top: 4px; }

/* ── Components table ──────────────────────────────────────────── */
.mp-table { width: 100%; border-collapse: collapse; margin-bottom: 0; }
.mp-table th {
  background: #f4f4f4; color: #161616; font-size: 11px; font-weight: 600;
  text-transform: uppercase; letter-spacing: .08em;
  padding: 10px 14px; border-bottom: 1px solid #c6c6c6; text-align: left;
}
.mp-table th.right { text-align: right; }
.mp-table td { font-size: 13px; color: #161616; padding: 9px 14px;
  border-bottom: 1px solid #e8e8e8; background: #fff; }
.mp-table td.right { text-align: right; font-family: 'IBM Plex Mono', monospace; }
.mp-table td.muted { color: #8d8d8d; }
.mp-table tr.group-header td {
  background: #f4f4f4; font-size: 10px; font-weight: 700;
  text-transform: uppercase; letter-spacing: .08em; color: #525252;
  padding: 7px 14px; border-bottom: 1px solid #e8e8e8;
}
.mp-table tr.total-row td {
  background: #f4f4f4; font-weight: 600; font-size: 14px;
  border-top: 2px solid #c6c6c6; border-bottom: none; padding: 12px 14px;
}
.mp-table tr.total-row td.right { font-family: 'IBM Plex Mono', monospace; color: #0f62fe; font-size: 16px; }

/* ── Price badge ───────────────────────────────────────────────── */
.mp-price-badge {
  display: inline-flex; align-items: baseline; gap: 8px;
  background: #f4f4f4; border: 1px solid #e8e8e8;
  border-top: 3px solid #0f62fe;
  padding: 14px 20px; margin-bottom: 8px;
}
.mp-price-label { font-size: 11px; font-weight: 600; text-transform: uppercase;
  letter-spacing: .08em; color: #525252; }
.mp-price-value { font-size: 28px; font-weight: 300; color: #0f62fe;
  font-family: 'IBM Plex Mono', monospace; }
.mp-price-cur { font-size: 16px; font-weight: 600; color: #525252; }
.mp-price-note { font-size: 11px; color: #8d8d8d; margin-top: 4px; }

/* ── Live badge ────────────────────────────────────────────────── */
.mp-live-badge {
  display: inline-block; padding: 2px 8px; font-size: 10px; font-weight: 700;
  text-transform: uppercase; letter-spacing: .06em;
  background: #defbe6; color: #0e6027; border: 1px solid #42be65;
  border-radius: 2px; margin-left: 8px; vertical-align: middle;
}
.mp-stale-badge {
  display: inline-block; padding: 2px 8px; font-size: 10px; font-weight: 700;
  text-transform: uppercase; letter-spacing: .06em;
  background: #fdf6dd; color: #7d5c00; border: 1px solid #f1c21b;
  border-radius: 2px; margin-left: 8px; vertical-align: middle;
}
@media (max-width: 860px) {
  .mp-card { flex-direction: column; }
  .mp-card-img { max-width: 100%; border-right: none; border-bottom: 1px solid #e8e8e8; }
  .mp-metrics { flex-direction: column; }
  .mp-metric { border-right: none; border-bottom: 1px solid #e8e8e8; }
}
</style>
"""


def _fmt_eur(v: float | None) -> str:
    if v is None:
        return "N/C"
    return f"{v:,.2f}"


def render_summary(project: dict, notif: Callable[[str, str], str],
                   section: Callable[[str], None]) -> None:
    """Screen 2 (presets only): IBM marketplace-style configuration summary."""
    base_model = PRESET_MODELS.get(project.get("_preset") or "")
    sel = project.get("_preset_selection")
    if not base_model or not sel:
        return

    st.markdown(_SUMMARY_CSS, unsafe_allow_html=True)

    # ── Live prices (re-uses get_live_model — same logic as wizard step 1) ────
    live_model = get_live_model(base_model)
    live       = live_model.get("_live", False)
    cat_date   = live_model.get("_live_date", "")

    # For showing per-line preset vs live diff, still need the raw catalog.
    cat = load_catalog(live_model["model_code"]) if live else {}

    model  = live_model          # use live-priced model throughout
    cur    = model["currency"]
    mc     = model["model_code"]
    base_lp = model["prices"].get(mc, 0.0)

    prices        = compute_prices(model, sel)
    feature_lines = build_feature_list(model, sel)
    sup = model["support"][(sel["term"], sel["support_type"], bool(sel.get("committed_fix")))]

    # ── Product hero card ─────────────────────────────────────────────────────
    img_file = _TILE_IMAGES.get(model["key"], "")
    try:
        img_uri = _thumb_data_uri(img_file) if img_file else ""
    except Exception:
        img_uri = ""

    img_html = f'<img src="{img_uri}" alt="{model["name"]}">' if img_uri else ""
    highlights_html = "".join(
        f'<li style="font-size:13px;color:#525252;margin-bottom:4px">{h}</li>'
        for h in model.get("highlights", [])
    )
    live_badge = (
        f'<span class="mp-live-badge">Live · {cat_date}</span>'
        if live else
        '<span class="mp-stale-badge">Preset prices</span>'
    )

    st.markdown(f"""
<div class="mp-card">
  <div class="mp-card-img">{img_html}</div>
  <div class="mp-card-body">
    <div class="mp-card-eyebrow">IBM Storage · Configuration Summary {live_badge}</div>
    <div class="mp-card-title">{model["name"]}</div>
    <div class="mp-card-desc">
      <strong>{describe_selection(live_model, sel)}</strong>
    </div>
    <ul style="margin:0;padding-left:18px">{highlights_html}</ul>
  </div>
</div>
""", unsafe_allow_html=True)

    # ── Key metrics strip ─────────────────────────────────────────────────────
    rng = get_range(model, sel["capacity_range"])
    cap_opt = next((o for o in rng["options"] if o["count"] == sel["capacity"]), {})
    raw_tb   = cap_opt.get("raw_tb", 0)
    phys_tb  = cap_opt.get("physical_tb", 0)
    cache_gb = next(
        (o["cache_gb"] for o in model["cache_options"] if o["id"] == sel["cache"]), 0
    )
    cache_label = f"{cache_gb / 1024:.1f} TiB" if cache_gb >= 1024 else f"{cache_gb} GiB"

    conn_opt = next((o for o in model["connectivity_options"] if o["id"] == sel["connectivity"]), {})
    conn_label = conn_opt.get("label", "—")
    fc_ports   = conn_opt.get("fc_ports", 0)

    metrics_html = "".join([
        f'<div class="mp-metric">'
        f'<div class="mp-metric-label">{lbl}</div>'
        f'<div class="mp-metric-value">{val}</div>'
        f'<div class="mp-metric-sub">{sub}</div>'
        f'</div>'
        for lbl, val, sub in [
            ("Raw Capacity",   f"{raw_tb:g} TB",   f"{raw_tb / 1.0995:.1f} TiB"),
            ("Usable Capacity", f"{phys_tb:g} TB",  f"DRAID6 · {sel['capacity']} × {rng['drive_tb']:g} TB FCM"),
            ("System Cache",    cache_label,        "NVMe flash cache"),
            ("Host Connectivity", conn_label,       f"{fc_ports} FC ports" if fc_ports else "Ethernet only"),
            ("Expert Care",
             f"{sel['term']}y {sel['support_type']}",
             "+ 24h Committed Fix" if sel.get("committed_fix") else ""),
            ("List Price (HW + EC)",
             f"{prices['hardware_total']:,.0f}",
             cur),
        ]
    ])
    st.markdown(f'<div class="mp-metrics">{metrics_html}</div>', unsafe_allow_html=True)

    # ── Components table ──────────────────────────────────────────────────────
    section("Configuration Components")

    def _row(code: str, desc: str, qty: int, unit: float | None, live_unit: float | None) -> str:
        price_cell = f"{unit * qty:,.2f}" if unit is not None else "N/C"
        live_cell  = (
            f'<span style="color:#0e6027">{live_unit * qty:,.2f}</span>'
            if live_unit is not None and live else ""
        )
        # Show live price only if it differs from preset
        unit_display = (
            f'{live_unit:,.2f}'
            if (live and live_unit is not None and unit is not None and abs(live_unit - unit) > 0.01)
            else (f"{unit:,.2f}" if unit is not None else "N/C")
        )
        return (
            f"<tr><td>{code}</td><td>{desc}</td>"
            f"<td class='right'>{qty}</td>"
            f"<td class='right'>{unit_display}</td>"
            f"<td class='right'>{price_cell}</td></tr>"
        )

    # Base unit row
    preset_base = model["prices"].get(mc, 0.0)
    live_base   = get_price(cat, mc) if live else None
    rows_hw = (
        f"<tr class='group-header'><td colspan='5'>Hardware</td></tr>"
        f"<tr><td>{mc}</td><td>{model['model_desc']}</td>"
        f"<td class='right'>1</td>"
        f"<td class='right'>"
        + (f'<span style="color:#0e6027">{live_base:,.2f}</span>'
           if live and live_base is not None else f"{preset_base:,.2f}")
        + f"</td><td class='right'>"
        + (f"{(live_base or preset_base):,.2f}")
        + "</td></tr>"
    )

    for ln in feature_lines:
        code = ln["code"]
        live_u = get_price(cat, code) if live else None
        rows_hw += _row(code, ln["description"], ln["qty"], ln["unit_price"], live_u)

    # Support product row
    rows_support = (
        f"<tr class='group-header'><td colspan='5'>Expert Care</td></tr>"
        f"<tr><td>{sup['product']}</td><td>{sup['product_desc']}</td>"
        f"<td class='right'>1</td><td class='right muted'>% of HW</td>"
        f"<td class='right'>{prices['support']:,.2f}</td></tr>"
    )

    # Software rows
    rows_sw = "<tr class='group-header'><td colspan='5'>Software</td></tr>"
    from app.presets.builder import _software_rows as _sw_rows
    for r in _sw_rows(live_model, sel):
        if r["price"]:
            rows_sw += (
                f"<tr><td>{r['feature']}</td><td>{r['feature_desc']}</td>"
                f"<td class='right'>{r.get('qty',1)}</td>"
                f"<td class='right'>{r['price'] / r.get('qty',1):,.2f}</td>"
                f"<td class='right'>{r['price']:,.2f}</td></tr>"
            )
        else:
            rows_sw += (
                f"<tr><td>{r['feature']}</td><td>{r['feature_desc']}</td>"
                f"<td class='right'>{r.get('qty',1)}</td>"
                f"<td class='right muted'>N/C</td><td class='right muted'>N/C</td></tr>"
            )

    hw_total   = prices["hw_items"]
    sup_total  = prices["support"]
    sw_total   = prices["software"]
    ship_total = prices["shipping"]
    grand      = prices["system_total"]

    table_html = f"""
<table class="mp-table">
  <thead><tr>
    <th>Code</th><th>Description</th>
    <th class="right">Qty</th>
    <th class="right">Unit Price ({cur})</th>
    <th class="right">Line Total ({cur})</th>
  </tr></thead>
  <tbody>
    {rows_hw}
    <tr><td colspan='3'></td>
        <td style='text-align:right;font-size:11px;color:#8d8d8d;padding:4px 14px'>HW subtotal</td>
        <td class='right' style='font-size:13px;font-weight:600'>{hw_total:,.2f}</td></tr>
    {rows_support}
    {rows_sw}
    <tr class="total-row">
      <td colspan="4">Total List Price (HW + Expert Care + Software)</td>
      <td class="right">{grand:,.2f} {cur}</td>
    </tr>
    <tr><td colspan='4' style='font-size:11px;color:#8d8d8d;padding:6px 14px'>
      + Non-discountable Shipping &amp; Handling</td>
      <td class='right' style='font-size:11px;color:#8d8d8d'>{ship_total:,.2f} {cur}</td></tr>
  </tbody>
</table>
"""
    st.markdown(table_html, unsafe_allow_html=True)

    # ── Price badge ───────────────────────────────────────────────────────────
    price_src = f"Live price list {cat_date}" if live else f"Preset · {model['price_list_short']}"
    st.markdown(f"""
<div style="margin-top:20px;display:flex;align-items:flex-start;gap:32px;flex-wrap:wrap">
  <div>
    <div class="mp-price-badge">
      <span class="mp-price-label">Total List Price</span>
      <span class="mp-price-value">{grand:,.0f}</span>
      <span class="mp-price-cur">{cur}</span>
    </div>
    <div class="mp-price-note">
      {price_src} &nbsp;·&nbsp;
      + shipping {ship_total:,.2f} {cur} &nbsp;·&nbsp;
      prices before discount
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

    # ── Warnings ──────────────────────────────────────────────────────────────
    for w in get_warnings(live_model, sel):
        st.markdown(notif("warn", w), unsafe_allow_html=True)

    # ── Download CSV ──────────────────────────────────────────────────────────
    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
    st.download_button(
        "⬇ Download configuration (CSV)", data=source_csv_bytes(project),
        file_name=f"{mc}_preset_econfig.csv",
        mime="text/csv", key="preset_csv_download",
        help="e-config style CSV generated from the selected configuration.")


def render_storm_attach(project: dict, notif: Callable[[str, str], str],
                        section: Callable[[str], None]) -> dict | None:
    """Screen 2: optionally attach Storage Modeller reports.  Returns the new project on apply."""
    if st.session_state.get("product_line") != "flashsystem" or not project.get("model_code"):
        return None
    section("Storage Modeller Reports (optional)")
    if not project.get("_csv_only"):
        st.markdown(notif("ok", "StorM reports attached — capacity and performance come from Storage Modeller."),
                    unsafe_allow_html=True)
        return None
    csv_bytes = source_csv_bytes(project, st.session_state.get("src_csv_bytes"))
    if csv_bytes is None:
        st.markdown(notif("info", "No source CSV in session — StorM reports cannot be attached."),
                    unsafe_allow_html=True)
        return None
    st.markdown(notif(
        "info",
        "Without StorM reports, capacity comes from the configuration table and performance data "
        "(IOPS, latency) is empty. Attach the <b>Capacity</b> report (and optionally the <b>Performance</b> report) "
        "for accurate values."), unsafe_allow_html=True)
    c1, c2 = st.columns(2, gap="large")
    with c1:
        cap = st.file_uploader("StorM Capacity Report", type=["xlsx"], key="wiz_storm_cap")
    with c2:
        perf = st.file_uploader("StorM Performance Report", type=["xlsx"], key="wiz_storm_perf")
    idx = 0
    if perf is not None:
        reports = scan_performance_reports(io.BytesIO(perf.getvalue()))
        if len(reports) > 1:
            labels = [r["label"] for r in reports]
            idx = labels.index(st.selectbox(
                "Performance report to use", labels, key="wiz_storm_perf_sel",
                help="The file contains several configurations — pick the one matching yours."))
    if perf is not None and cap is None:
        st.markdown(notif("warn", "The performance report also requires the capacity report."),
                    unsafe_allow_html=True)
    if st.button("Attach StorM reports", type="primary", disabled=cap is None,
                 key="wiz_storm_apply"):
        try:
            return attach_storm_reports(
                project, csv_bytes, io.BytesIO(cap.getvalue()),
                io.BytesIO(perf.getvalue()) if perf is not None else None, idx)
        except Exception as e:  # noqa: BLE001 — show parser problems to the user
            st.error(f"Could not read the StorM reports: {e}")
    return None
