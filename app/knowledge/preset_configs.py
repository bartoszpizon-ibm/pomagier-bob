"""
Declarative preset configurations for the guided configurator (wizard).

Only data lives here — no logic, no Streamlit.  The builder in
``app/presets/builder.py`` turns a selection of options into an e-config
style CSV that is then parsed by the regular parser.

Source of the option trees:
    "Configuration Options for FlashSystem 5600.docx"
    "Configuration Options for FlashSystem 7600.docx"
    "Configuration Options for FlashSystem 9600.docx"
    "Configuration Options for FlashSystem c300.docx"
Source of prices:
    e-config CSV exports (EUR).  All prices are normalised to ONE price list
    (``price_list`` below).  Prices that could not be read from a CSV for this
    exact price list are flagged in ``UNVERIFIED_PRICES``.
"""
from __future__ import annotations

TB_TO_TIB = 1.099511627776

# ─────────────────────────────────────────────────────────────────────────────
# FS5600
# ─────────────────────────────────────────────────────────────────────────────
FS5600: dict = {
    "key": "FS5600",
    "name": "IBM FlashSystem 5600",
    "model_code": "5127-A20",
    "model_desc": "FlashSystem 5600",
    "image": "5127-A20.png",
    "currency": "EUR",
    "price_list": "LV EUR Euros Commercial--Storage 11/03/2026",
    "price_list_short": "LV · EUR · 03.11.2026",
    "econfig_file": "offering_5127A20",   # live price source in ECONFIG_FILES/

    # Always present in every FS5600 configuration: (code, description, qty)
    # Prices are looked up in ``prices`` below.
    "fixed_items": [
        ("9730", "Power Cord - PDU Connection", 1),
        ("ACEG", "Encryption activated", 1),
        ("ACJC", "10GbE SFP+ RJ45 transceivers", 2),
        ("ALEC", "Encryption USB drive pack", 1),
        ("ALH0", "Expert Care Indicator", 1),
    ],

    # Unit prices, EUR, price list ``price_list``.  ``None`` = unknown.
    "prices": {
        "5127-A20": 54308.64,
        "9730": 38.94,
        "ACEG": 0.0,
        "ACJC": 1176.64,        # 2353.28 for 2 pcs
        "ALEC": 0.0,
        "ACSR": 92.12,
        "ACJ5": 1313.39,
        "ALB9": 12973.41,
        "ALB6": 4232.67,
        "ALBQ": 3672.37,        # LT 3601.02 × 1.019814
        "ALGE": 15618.23,
        "ADSJ": 11533.71,
        "ADSK": 22788.0,        # ESTIMATE (geometric mean ADSJ/ADSL) — no CSV sample
        "ADSL": 45022.81,       # LT 44148.06 × 1.019814
        "ADSM": 83785.40,       # LT/EE 82157.53 × 1.019814
        "AKCH": 0.0,
        "AKNC": 0.0,
    },
    # Prices NOT read directly from a CSV for this price list.
    "unverified_prices": {
        "ADSK": "no CSV sample — price estimated",
        "ADSL": "converted from LT price list (×1.019814)",
        "ADSM": "converted from LT/EE price list (×1.019814)",
        "ALBQ": "converted from LT price list (×1.019814)",
    },
    "descriptions": {
        "ACSR": "5m OM3 Fiber Cable (LC)",
        "ACJ5": "25GbE SW SFP28 transceivers",
        "ALB9": "32Gb FC Adapter pair (4 port)",
        "ALB6": "25/10 GbE Adapter pair (4 port)",
        "ALBQ": "SAS enclosure attach card pair",
        "ALGE": "256 GB cache upgrade",
        "ADSJ": "6.6 TB FlashCore Module 5",
        "ADSK": "13.2 TB FlashCore Module 5",
        "ADSL": "26.4 TB FlashCore Module 5",
        "ADSM": "52.8 TB FlashCore Module 5",
        "AKCH": "Standard S&H Indicator",
        "AKNC": "Premium S&H Indicator",
    },

    # 1. Cache
    "cache_options": [
        {"id": "256", "label": "256 GiB System Memory", "items": [], "cache_gb": 256},
        {"id": "512", "label": "512 GiB System Memory", "items": [("ALGE", 1)], "cache_gb": 512},
    ],

    # 2. Connectivity.  ``fc_ports`` is informational (the parser recomputes it).
    "connectivity_options": [
        {"id": "fc8", "label": "8 × 32Gb Fibre Channel",
         "items": [("ALB9", 1), ("ACSR", 8)], "fc_ports": 8},
        {"id": "fc16", "label": "16 × 32Gb Fibre Channel",
         "items": [("ALB9", 2), ("ACSR", 16)], "fc_ports": 16},
        {"id": "gbe25", "label": "8 × 25GbE",
         "items": [("ALB6", 1), ("ACJ5", 4), ("ACSR", 8)], "fc_ports": 0},
        {"id": "fc8_sas", "label": "8 × 32Gb Fibre Channel + SAS Attach Card",
         "items": [("ALB9", 1), ("ALBQ", 1), ("ACSR", 8)], "fc_ports": 8},
    ],

    # 3./4. Capacity range → capacity.  raw / physical in TB (from the document).
    "capacity_ranges": [
        {"id": "r1", "label": "16.3 – 49.6 Usable TB",
         "drive_feature": "ADSJ", "drive_tb": 6.6,
         "options": [
             {"count": 6,  "raw_tb": 39.6,  "physical_tb": 16.3},
             {"count": 7,  "raw_tb": 46.2,  "physical_tb": 21.9},
             {"count": 8,  "raw_tb": 52.8,  "physical_tb": 27.4},
             {"count": 9,  "raw_tb": 59.4,  "physical_tb": 32.9},
             {"count": 10, "raw_tb": 66.0,  "physical_tb": 38.5},
             {"count": 12, "raw_tb": 79.2,  "physical_tb": 49.6},
         ]},
        {"id": "r2", "label": "66 – 99.3 Usable TB",
         "drive_feature": "ADSK", "drive_tb": 13.2,
         "options": [
             {"count": 9,  "raw_tb": 118.8, "physical_tb": 66.0},
             {"count": 10, "raw_tb": 132.0, "physical_tb": 77.0},
             {"count": 11, "raw_tb": 145.1, "physical_tb": 88.2},
             {"count": 12, "raw_tb": 158.4, "physical_tb": 99.3},
         ]},
        {"id": "r3", "label": "109.8 – 198.8 Usable TB",
         "drive_feature": "ADSL", "drive_tb": 26.4,
         "options": [
             {"count": 8,  "raw_tb": 211.2, "physical_tb": 109.8},
             {"count": 9,  "raw_tb": 237.6, "physical_tb": 132.0},
             {"count": 10, "raw_tb": 264.0, "physical_tb": 154.3},
             {"count": 12, "raw_tb": 316.8, "physical_tb": 198.8},
         ]},
        {"id": "r4", "label": "219.7 – 397.7 Usable TB",
         "drive_feature": "ADSM", "drive_tb": 52.8,
         "options": [
             {"count": 8,  "raw_tb": 422.4, "physical_tb": 219.7},
             {"count": 10, "raw_tb": 527.7, "physical_tb": 308.6},
             {"count": 12, "raw_tb": 633.6, "physical_tb": 397.7},
         ]},
    ],

    # 5. Shipping
    "shipping_options": [
        {"id": "standard", "label": "Standard Shipping", "feature": "AKCH"},
        {"id": "premium",  "label": "Premium Shipping",  "feature": "AKNC"},
    ],
    "shipping_charge": 334.00,   # non-discountable, same in all samples

    # 6./7./8. Expert Care.  Support price = ``pct`` × total HW price.
    "support_terms": [3, 5],
    "support_types": ["Advanced", "Premium"],
    "committed_fix_types": ["Premium"],     # Committed Fix only valid for these types
    "support": {
        (5, "Advanced", False): {
            "feature": "ALK5", "feature_desc": "5 year IBM Storage Expert Care Advanced",
            "product": "5132-A05", "product_desc": "5 year IBM Storage Expert Care Advanced",
            "pct": 0.275},
        (5, "Premium", False): {
            "feature": "ALL5", "feature_desc": "5 year IBM Storage Expert Care premium",
            "product": "5132-P05", "product_desc": "5 year IBM Storage Expert Care Premium",
            "pct": 0.425},
        (5, "Premium", True): {
            "feature": "ALDN",
            "feature_desc": "5 year, IBM Storage Expert Care Premium, 24hr Committed Fix",
            "product": "5132-PF5",
            "product_desc": "5 year, IBM Storage Expert Care Premium, 24hr Committed Fix",
            "pct": 0.455},
        (3, "Advanced", False): {
            "feature": "ALK3", "feature_desc": "3 year IBM Storage Expert Care Advanced",
            "product": "5132-A03", "product_desc": "3 year IBM Storage Expert Care Advanced",
            "pct": 0.165},
        (3, "Premium", False): {
            "feature": "ALL3", "feature_desc": "3 year IBM Storage Expert Care premium",
            "product": "5132-P03", "product_desc": "3 year IBM Storage Expert Care Premium",
            "pct": 0.27},
        (3, "Premium", True): {
            "feature": "ALLX",
            "feature_desc": "3 year, IBM Storage Expert Care Premium, 24hr Committed Fix",
            "product": "5132-PF3",
            "product_desc": "3 year, IBM Storage Expert Care Premium, 24hr Committed Fix",
            "pct": 0.289},
    },

    # SOFTWARE section.  Keyed by support term; ``premium_only`` rows only for Premium.
    "software": {
        5: [
            {"product": "5608-B24", "product_desc": "5-Year Registration SWMA for 5608-PC2",
             "feature": "M3TDX6", "feature_desc": "Per Storage Device SWMA 5 Year Reg", "price": 5864.00},
            {"product": "5608-PC2", "product_desc": "IBM Storage Intelligence Control",
             "feature": "M3R6QE", "feature_desc": "Per Storage Device with 1 Year SW Maint", "price": 9090.00},
            {"product": "5775-ECP", "product_desc": "IBM Storage Expert Care Premium - 5 Year",
             "feature": "MACR2B", "feature_desc": "Expert Care Premium", "price": 0.0,
             "premium_only": True},
            {"product": "5775-STG", "product_desc": "Support Line for Storage - 5 Year",
             "feature": "PACMDA", "feature_desc": "Support per Server (N/C)", "price": 0.0},
        ],
        3: [
            {"product": "5608-B22", "product_desc": "3-Year Registration SWMA for 5608-PC2",
             "feature": "M3TBQH", "feature_desc": "Per Storage Device SWMA 3 Year Reg", "price": 2933.00},
            {"product": "5608-PC2", "product_desc": "IBM Storage Intelligence Control",
             "feature": "M3R6QE", "feature_desc": "Per Storage Device with 1 Year SW Maint", "price": 9090.00},
            {"product": "5773-ECP", "product_desc": "IBM Storage Expert Care Premium - 3 Year",
             "feature": "S1T0GD", "feature_desc": "Expert Care Premium", "price": 0.0,
             "premium_only": True},
            {"product": "5773-STG", "product_desc": "Support Line for Storage - 3 Year",
             "feature": "M1TVX4", "feature_desc": "Support per Server (N/C)", "price": 0.0},
        ],
    },

    # Optional add-on: Hard Drive / Media Retention.  Only for Advanced & Premium.
    # The separate 6664-xxx product code and price for FS5600 are NOT known
    # (only the FS7600 sample exists) → we never invent them.
    "media_retention": {
        "types": ["Advanced", "Premium"],
        "feature_by_term": {5: "B0PF"},          # 3Y feature code unknown
        "feature_desc": "SP HDR/MR STR 5Y",
        "product": None,
        "price": None,
        "verified": False,
    },

    # Key characteristics shown on the preview step
    "highlights": [
        "2U, 12 × NVMe FlashCore Module 5 (hardware compression, DRAID6)",
        "Hardware encryption (ACEG) included as standard",
        "256 GiB cache in the base system, expandable to 512 GiB",
        "Built-in 10GbE ports plus optional 32Gb FC / 25GbE",
    ],
}

# ─────────────────────────────────────────────────────────────────────────────
# FS7600
# ─────────────────────────────────────────────────────────────────────────────
FS7600: dict = {
    "key": "FS7600",
    "name": "IBM FlashSystem 7600",
    "model_code": "5075-A30",
    "model_desc": "FlashSystem 7600",
    "image": "IBM-FS7600-FS.png",
    "currency": "EUR",
    "price_list": "LV EUR Euros Commercial--Storage 11/03/2026",
    "price_list_short": "LV · EUR · 03.11.2026",
    "econfig_file": "offering_5075A30",   # live price source in ECONFIG_FILES/

    "fixed_items": [
        ("9730", "Power Cord - PDU Connection", 2),
        ("ACEA", "Encryption USB drive pack", 1),
        ("ACEG", "Encryption activated", 1),
        ("ALH0", "Expert Care Indicator", 1),
    ],

    # Unit prices, EUR — all read from the BOB_FS7600_* e-config CSVs (price list above).
    "prices": {
        "5075-A30": 307030.38,
        "9730": 40.84,
        "ACEA": 0.0,
        "ACEG": 0.0,
        "ACSR": 92.12,
        "ACJ5": 1313.39,
        "AHBL": 13555.56,
        "AHBP": 27111.11,
        "AHBM": 4816.71,
        "ALGG": 79900.28,
        "ADSJ": 11533.71,
        "ADSK": 23612.54,
        "ADSL": 45022.79,
        "ADSM": 83785.37,
        "AKCH": 0.0,
        "AKNC": 0.0,
    },
    "unverified_prices": {},
    "descriptions": {
        "ACSR": "5m OM3 Fiber Cable (LC)",
        "ACJ5": "25GbE SW SFP28 transceivers",
        "AHBL": "32Gb FC Adapter Pair (4 port)",
        "AHBP": "64Gb FC Adapter Pair (4 port)",
        "AHBM": "25/10 GbE Adapter Pair (4 port)",
        "ALGG": "768 GB cache upgrade",
        "ADSJ": "6.6 TB FlashCore Module 5",
        "ADSK": "13.2 TB FlashCore Module 5",
        "ADSL": "26.4 TB FlashCore Module 5",
        "ADSM": "52.8 TB FlashCore Module 5",
        "AKCH": "Standard S&H Indicator",
        "AKNC": "Premium S&H Indicator",
    },

    # 1. Cache (the document says "756 GiB" — the base system has 768 GiB)
    "cache_options": [
        {"id": "768", "label": "768 GiB System Memory", "items": [], "cache_gb": 768},
        {"id": "1536", "label": "1.5 TiB System Memory", "items": [("ALGG", 1)], "cache_gb": 1536},
    ],

    # 2. Connectivity.  An adapter pair (AHBL/AHBP) provides 8 ports.
    "connectivity_options": [
        {"id": "fc8", "label": "8 × 32Gb Fibre Channel",
         "items": [("AHBL", 1), ("ACSR", 8)], "fc_ports": 8},
        {"id": "fc16", "label": "16 × 32Gb Fibre Channel",
         "items": [("AHBL", 2), ("ACSR", 16)], "fc_ports": 16},
        {"id": "fc32", "label": "32 × 32Gb Fibre Channel",
         "items": [("AHBL", 4), ("ACSR", 32)], "fc_ports": 32},
        {"id": "fc64_24", "label": "24 × 64Gb Fibre Channel",
         "items": [("AHBP", 3), ("ACSR", 24)], "fc_ports": 24},
        {"id": "fc24_gbe8", "label": "24 × 32Gb Fibre Channel + 8 × 25GbE",
         "items": [("AHBL", 3), ("ACSR", 32), ("AHBM", 1), ("ACJ5", 4)], "fc_ports": 24},
    ],

    # 3./4. Capacity range → capacity (raw / usable TB from the document).
    "capacity_ranges": [
        {"id": "r1", "label": "59.8 – 106 Usable TB",
         "drive_feature": "ADSJ", "drive_tb": 6.6,
         "options": [
             {"count": 14, "raw_tb": 92.4,  "physical_tb": 59.8},
             {"count": 18, "raw_tb": 118.8, "physical_tb": 78.3},
             {"count": 24, "raw_tb": 158.4, "physical_tb": 106.0},
         ]},
        {"id": "r2", "label": "157.7 – 286.1 Usable TB",
         "drive_feature": "ADSK", "drive_tb": 13.2,
         "options": [
             {"count": 18, "raw_tb": 237.6, "physical_tb": 156.7},
             {"count": 24, "raw_tb": 316.8, "physical_tb": 212.1},
             {"count": 32, "raw_tb": 422.4, "physical_tb": 286.1},
         ]},
        {"id": "r3", "label": "313.6 – 572.6 Usable TB",
         "drive_feature": "ADSL", "drive_tb": 26.4,
         "options": [
             {"count": 18, "raw_tb": 475.2, "physical_tb": 313.6},
             {"count": 24, "raw_tb": 633.6, "physical_tb": 424.6},
             {"count": 32, "raw_tb": 844.8, "physical_tb": 572.6},
         ]},
        {"id": "r4", "label": "627.3 – 1145.5 Usable TB",
         "drive_feature": "ADSM", "drive_tb": 52.8,
         "options": [
             {"count": 18, "raw_tb": 950.4,  "physical_tb": 627.3},
             {"count": 24, "raw_tb": 1267.2, "physical_tb": 849.4},
             {"count": 32, "raw_tb": 1689.6, "physical_tb": 1145.5},
         ]},
    ],

    # 5. Shipping — the non-discountable charge depends on the option
    "shipping_options": [
        {"id": "standard", "label": "Standard Shipping", "feature": "AKCH", "charge": 519.00},
        {"id": "premium",  "label": "Premium Shipping",  "feature": "AKNC", "charge": 630.00},
    ],
    "shipping_charge": 519.00,

    # 6./7./8. Expert Care.  Support price = ``pct`` × total HW price.
    # ``estimate`` = percentage / product code NOT seen in an e-config sample for this
    # price list — the text is shown as a warning in the wizard.
    "support_terms": [3, 5],
    "support_types": ["Advanced", "Premium"],
    "committed_fix_types": ["Premium"],
    "support": {
        (5, "Advanced", False): {
            "feature": "ALK5", "feature_desc": "5 year IBM Storage Expert Care Advanced",
            "product": "5076-A05", "product_desc": "5 year IBM Storage Expert Care Advanced",
            "pct": 0.15},
        (5, "Premium", False): {
            "feature": "ALL5", "feature_desc": "5 year IBM Storage Expert Care premium",
            "product": "5076-P05", "product_desc": "5 year IBM Storage Expert Care Premium",
            "pct": 0.30,
            "estimate": "30% taken from the 10/01/2026 price list (FS7600 PL sample)"},
        (5, "Premium", True): {
            "feature": "ALDN",
            "feature_desc": "5 year, IBM Storage Expert Care Premium, 24hr Committed Fix",
            "product": "5076-PF5",
            "product_desc": "5 year, IBM Storage Expert Care Premium, 24hr Committed Fix",
            "pct": 0.323},
        (3, "Advanced", False): {
            "feature": "ALK3", "feature_desc": "3 year IBM Storage Expert Care Advanced",
            "product": "5076-A03", "product_desc": "3 year IBM Storage Expert Care Advanced",
            "pct": 0.09,
            "estimate": "no sample — 3y/5y ratio of the FS5600 price (0.6 × 15%), product code by pattern"},
        (3, "Premium", False): {
            "feature": "ALL3", "feature_desc": "3 year IBM Storage Expert Care premium",
            "product": "5076-P03", "product_desc": "3 year IBM Storage Expert Care Premium",
            "pct": 0.195},
        (3, "Premium", True): {
            "feature": "ALLX",
            "feature_desc": "3 year, IBM Storage Expert Care Premium, 24hr Committed Fix",
            "product": "5076-PF3",
            "product_desc": "3 year, IBM Storage Expert Care Premium, 24hr Committed Fix",
            "pct": 0.2087,
            "estimate": "no sample — Committed Fix surcharge of the FS5600 price (×1.0704 on 19.5%), "
                        "product code by pattern"},
    },

    # SOFTWARE section.  ``price`` is the line total for ``qty`` (2 per FS7600 sample).
    "software": {
        5: [
            {"product": "5608-B24", "product_desc": "5-Year Registration SWMA for 5608-PC2",
             "feature": "M3TDX6", "feature_desc": "Per Storage Device SWMA 5 Year Reg",
             "qty": 2, "price": 11728.00},
            {"product": "5608-PC2", "product_desc": "IBM Storage Intelligence Control",
             "feature": "M3R6QE", "feature_desc": "Per Storage Device with 1 Year SW Maint",
             "qty": 2, "price": 18180.00},
            {"product": "5775-ECP", "product_desc": "IBM Storage Expert Care Premium - 5 Year",
             "feature": "MACR2B", "feature_desc": "Expert Care Premium", "price": 0.0,
             "premium_only": True},
            {"product": "5775-STG", "product_desc": "Support Line for Storage - 5 Year",
             "feature": "PACMDA", "feature_desc": "Support per Server (N/C)", "price": 0.0},
        ],
        3: [
            {"product": "5608-B22", "product_desc": "3-Year Registration SWMA for 5608-PC2",
             "feature": "M3TBQH", "feature_desc": "Per Storage Device SWMA 3 Year Reg",
             "qty": 2, "price": 5866.00},
            {"product": "5608-PC2", "product_desc": "IBM Storage Intelligence Control",
             "feature": "M3R6QE", "feature_desc": "Per Storage Device with 1 Year SW Maint",
             "qty": 2, "price": 18180.00},
            {"product": "5773-ECP", "product_desc": "IBM Storage Expert Care Premium - 3 Year",
             "feature": "S1T0GD", "feature_desc": "Expert Care Premium", "price": 0.0,
             "premium_only": True},
            {"product": "5773-STG", "product_desc": "Support Line for Storage - 3 Year",
             "feature": "M1TVX4", "feature_desc": "Support per Server (N/C)", "price": 0.0},
        ],
    },

    # Media Retention is not part of the FS7600 option list.
    "media_retention": {"types": [], "feature_by_term": {}, "feature_desc": "",
                        "product": None, "price": None, "verified": False},

    "highlights": [
        "NVMe FlashCore Module 5 (6.6 – 52.8 TB), hardware compression, DRAID6",
        "Hardware encryption (ACEG) included as standard",
        "768 GiB cache in the base system, expandable to 1.5 TiB",
        "32Gb / 64Gb Fibre Channel, optional 25GbE",
    ],
}

# ─────────────────────────────────────────────────────────────────────────────
# FSC300
# ─────────────────────────────────────────────────────────────────────────────
# Capacity is sold as bundles, not as single drives:
#   52.8 TB FCM:  ADU1 (422 TB base = 8 drives)   + n × ADUA (211 TB = 4 drives)
#   105.6 TB FCM: ADU2 (1.47 PB base = 14 drives) + n × ADUB (211 TB = 2 drives)
# ``sw_qty`` = quantity of the per-device Storage Intelligence Control licence
# (taken from the e-config samples, one per capacity option).
FSC300: dict = {
    "key": "FSC300",
    "name": "IBM FlashSystem C300",
    "model_code": "5202-C30",
    "model_desc": "IBM Storage FlashSystem C300",
    "image": "IBM-FSc200-FS.png",
    "currency": "EUR",
    "price_list": "LV EUR Euros Commercial--Storage 11/05/2026",
    "price_list_short": "LV · EUR · 05.11.2026",
    "pb_units": True,        # capacities >= 1000 TB are shown in PB, like the option document

    "fixed_items": [
        ("9730", "Power Cord - PDU Connection", 2),
        ("ACEA", "Encryption USB drive pack", 1),
        ("ACEG", "Encryption activated", 1),
        ("ALH0", "Expert Care Indicator", 1),
    ],

    # Unit prices, EUR — all read from the BOB_FSc300_* e-config CSVs (price list above).
    "prices": {
        "5202-C30": 252475.43,
        "9730": 44.63,
        "ACEA": 299.15,
        "ACEG": 0.0,
        "ACSR": 98.77,
        "AHBL": 14706.46,
        "AHBP": 29412.91,
        "ALGJ": 16944.21,
        "ADU1": 607205.89,
        "ADUA": 303602.95,
        "ADU2": 2182406.08,
        "ADUB": 311771.87,
        "AKCH": 0.0,
        "AKNC": 0.0,
    },
    "unverified_prices": {},
    "descriptions": {
        "ACSR": "5m OM3 Fiber Cable (LC)",
        "AHBL": "32Gb FC Adapter Pair (4 port)",
        "AHBP": "64Gb FC Adapter Pair (4 port)",
        "ALGJ": "256 GB cache upgrade",
        "ADU1": "422 TB Base",
        "ADUA": "211 TB Increment for 422 TB Base",
        "ADU2": "1.47 PB Base",
        "ADUB": "211 TB Increment for 1.47 PB Base",
        "AKCH": "Standard S&H Indicator",
        "AKNC": "Premium S&H Indicator",
    },

    # 1. Cache — the base system has 256 GiB, ALGJ adds 256 GiB
    "cache_options": [
        {"id": "256", "label": "256 GiB System Memory", "items": [], "cache_gb": 256},
        {"id": "512", "label": "512 GiB System Memory", "items": [("ALGJ", 1)], "cache_gb": 512},
    ],

    # 2. Connectivity.  An adapter pair (AHBL/AHBP) provides 8 ports.
    "connectivity_options": [
        {"id": "fc8", "label": "8 × 32Gb Fibre Channel",
         "items": [("AHBL", 1), ("ACSR", 8)], "fc_ports": 8},
        {"id": "fc16", "label": "16 × 32Gb Fibre Channel",
         "items": [("AHBL", 2), ("ACSR", 16)], "fc_ports": 16},
        {"id": "fc64_16", "label": "16 × 64Gb Fibre Channel",
         "items": [("AHBP", 2), ("ACSR", 16)], "fc_ports": 16},
    ],

    # 3./4. Capacity range → capacity.  ``raw_tb`` = drives × drive size; ``physical_tb``
    # (= usable) is taken from the document, which gives the PB ranges to 2 decimals only.
    "capacity_ranges": [
        {"id": "r1", "label": "553.3 – 849.4 Usable TB",
         "drive_feature": "ADU1", "drive_tb": 52.8,
         "options": [
             {"count": 16, "raw_tb": 844.8,  "physical_tb": 553.3, "sw_qty": 2,
              "items": [("ADU1", 1), ("ADUA", 2)]},
             {"count": 20, "raw_tb": 1056.0, "physical_tb": 701.3, "sw_qty": 2,
              "items": [("ADU1", 1), ("ADUA", 3)]},
             {"count": 24, "raw_tb": 1267.2, "physical_tb": 849.4, "sw_qty": 3,
              "items": [("ADU1", 1), ("ADUA", 4)]},
         ]},
        {"id": "r2", "label": "1.10 – 2.29 Usable PB",
         "drive_feature": "ADU2", "drive_tb": 105.6,
         "options": [
             {"count": 16, "raw_tb": 1689.6, "physical_tb": 1100.0, "sw_qty": 4,
              "items": [("ADU2", 1), ("ADUB", 1)]},
             {"count": 20, "raw_tb": 2112.0, "physical_tb": 1400.0, "sw_qty": 4,
              "items": [("ADU2", 1), ("ADUB", 3)]},
             {"count": 24, "raw_tb": 2534.4, "physical_tb": 1690.0, "sw_qty": 5,
              "items": [("ADU2", 1), ("ADUB", 5)]},
             {"count": 32, "raw_tb": 3379.2, "physical_tb": 2290.0, "sw_qty": 7,
              "items": [("ADU2", 1), ("ADUB", 9)]},
         ]},
    ],

    # 5. Shipping — the non-discountable charge depends on the option
    "shipping_options": [
        {"id": "standard", "label": "Standard Shipping", "feature": "AKCH", "charge": 546.00},
        {"id": "premium",  "label": "Premium Shipping",  "feature": "AKNC", "charge": 663.00},
    ],
    "shipping_charge": 546.00,

    # 6./7./8. Expert Care.  Support price = ``pct`` × total HW price (product codes 5293-xxx).
    "support_terms": [3, 5],
    "support_types": ["Advanced", "Premium"],
    "committed_fix_types": ["Premium"],
    "support": {
        (5, "Advanced", False): {
            "feature": "ALK5", "feature_desc": "5 year IBM Storage Expert Care Advanced",
            "product": "5293-A05", "product_desc": "5 year IBM Storage Expert Care Advanced",
            "pct": 0.125},
        (5, "Premium", False): {
            "feature": "ALL5", "feature_desc": "5 year IBM Storage Expert Care premium",
            "product": "5293-P05", "product_desc": "5 year IBM Storage Expert Care Premium",
            "pct": 0.2335,
            "estimate": "no sample — derived from the 25% of the 5-year Committed Fix with the "
                        "FS5600 price ratio, product code by pattern"},
        (5, "Premium", True): {
            "feature": "ALDN",
            "feature_desc": "5 year, IBM Storage Expert Care Premium, 24hr Committed Fix",
            "product": "5293-PF5",
            "product_desc": "5 year, IBM Storage Expert Care Premium, 24hr Committed Fix",
            "pct": 0.25},
        (3, "Advanced", False): {
            "feature": "ALK3", "feature_desc": "3 year IBM Storage Expert Care Advanced",
            "product": "5293-A03", "product_desc": "3 year IBM Storage Expert Care Advanced",
            "pct": 0.09},
        (3, "Premium", False): {
            "feature": "ALL3", "feature_desc": "3 year IBM Storage Expert Care premium",
            "product": "5293-P03", "product_desc": "3 year IBM Storage Expert Care Premium",
            "pct": 0.15},
        (3, "Premium", True): {
            "feature": "ALLX",
            "feature_desc": "3 year, IBM Storage Expert Care Premium, 24hr Committed Fix",
            "product": "5293-PF3",
            "product_desc": "3 year, IBM Storage Expert Care Premium, 24hr Committed Fix",
            "pct": 0.1606,
            "estimate": "no sample — Committed Fix surcharge of the FS5600 price (×1.0704 on 15%), "
                        "product code by pattern"},
    },

    # SOFTWARE section.  ``per_capacity`` rows: qty comes from the capacity option (``sw_qty``).
    "software": {
        5: [
            {"product": "5608-B24", "product_desc": "5-Year Registration SWMA for 5608-PC2",
             "feature": "M3TDX6", "feature_desc": "Per Storage Device SWMA 5 Year Reg",
             "per_capacity": True, "unit_price": 5864.00},
            {"product": "5608-PC2", "product_desc": "IBM Storage Intelligence Control",
             "feature": "M3R6QE", "feature_desc": "Per Storage Device with 1 Year SW Maint",
             "per_capacity": True, "unit_price": 9090.00},
            {"product": "5775-ECP", "product_desc": "IBM Storage Expert Care Premium - 5 Year",
             "feature": "MACR2B", "feature_desc": "Expert Care Premium", "price": 0.0,
             "premium_only": True},
            {"product": "5775-STG", "product_desc": "Support Line for Storage - 5 Year",
             "feature": "PACMDA", "feature_desc": "Support per Server (N/C)", "price": 0.0},
        ],
        3: [
            {"product": "5608-B22", "product_desc": "3-Year Registration SWMA for 5608-PC2",
             "feature": "M3TBQH", "feature_desc": "Per Storage Device SWMA 3 Year Reg",
             "per_capacity": True, "unit_price": 2933.00},
            {"product": "5608-PC2", "product_desc": "IBM Storage Intelligence Control",
             "feature": "M3R6QE", "feature_desc": "Per Storage Device with 1 Year SW Maint",
             "per_capacity": True, "unit_price": 9090.00},
            {"product": "5773-ECP", "product_desc": "IBM Storage Expert Care Premium - 3 Year",
             "feature": "S1T0GD", "feature_desc": "Expert Care Premium", "price": 0.0,
             "premium_only": True},
            {"product": "5773-STG", "product_desc": "Support Line for Storage - 3 Year",
             "feature": "M1TVX4", "feature_desc": "Support per Server (N/C)", "price": 0.0},
        ],
    },

    # Media Retention is not part of the C300 option list.
    "media_retention": {"types": [], "feature_by_term": {}, "feature_desc": "",
                        "product": None, "price": None, "verified": False},

    "highlights": [
        "FlashCore Module 5 capacity bundles: 422 TB / 1.47 PB base plus 211 TB increments",
        "Hardware encryption (ACEG) included as standard",
        "256 GiB cache in the base system, expandable to 512 GiB",
        "32Gb / 64Gb Fibre Channel",
    ],
}

# ─────────────────────────────────────────────────────────────────────────────
# FS9600
# ─────────────────────────────────────────────────────────────────────────────
# Source: "Configuration Options for FlashSystem 9600.docx"
#         + e-config CSV exports from INPUT-FILES/BOB_FS5600_1/FS9600_configs/
#         Price list: LV EUR Euros Commercial--Storage 11/09/2026
#
# Base system includes 1.5 TiB cache — ALGH is the upgrade to 3.0 TiB.
# Capacity ranges from the document use "Physical TB" (= usable raw TB before
# RAID overhead).  The document labels match the FS7600 column exactly.
# Note: the document lists ADSK (13.2 TB) as the smallest drive — no 6.6 TB.
FS9600: dict = {
    "key": "FS9600",
    "name": "IBM FlashSystem 9600",
    "model_code": "5078-A40",
    "model_desc": "FlashSystem 9600",
    "image": "IBM-FS9600-FS.png",
    "currency": "EUR",
    "price_list": "LV EUR Euros Commercial--Storage 11/09/2026",
    "price_list_short": "LV · EUR · 09.11.2026",
    "econfig_file": "offering_5078A40",   # live price source in ECONFIG_FILES/

    "fixed_items": [
        ("9730", "Power Cord - PDU Connection", 2),
        ("ACEA", "Encryption USB drive pack", 1),
        ("ACEG", "Encryption activated", 1),
        ("ALH0", "Expert Care Indicator", 1),
    ],

    # Unit prices, EUR — read from BOB_FS9600_* e-config CSVs (price list above).
    "prices": {
        "5078-A40": 1283417.83,
        "9730": 83.57,
        "ACEA": 0.0,
        "ACEG": 0.0,
        "ACSR": 113.96,
        "ACJ5": 1313.39,
        "AHBL": 13555.56,
        "AHBP": 27111.11,
        "AHBM": 4816.71,
        "ALGH": 293118.70,
        "ADSK": 23612.54,
        "ADSL": 45022.79,
        "ADSM": 83785.37,
        "ADSN": 350677.11,
        "AKCH": 0.0,
        "AKNC": 0.0,
    },
    "unverified_prices": {},
    "descriptions": {
        "ACSR": "5m OM3 Fiber Cable (LC)",
        "ACJ5": "25GbE SW SFP28 transceivers",
        "AHBL": "32Gb FC Adapter Pair (4 port)",
        "AHBP": "64Gb FC Adapter Pair (4 port)",
        "AHBM": "25/10 GbE Adapter Pair (4 port)",
        "ALGH": "1.5 TB cache upgrade",
        "ADSK": "13.2 TB FlashCore Module 5",
        "ADSL": "26.4 TB FlashCore Module 5",
        "ADSM": "52.8 TB FlashCore Module 5",
        "ADSN": "105.6 TB FlashCore Module 5",
        "AKCH": "Standard S&H Indicator",
        "AKNC": "Premium S&H Indicator",
    },

    # 1. Cache — base system ships with 1.5 TiB; ALGH upgrades it to 3.0 TiB.
    "cache_options": [
        {"id": "1536", "label": "1.5 TiB System Memory", "items": [], "cache_gb": 1536},
        {"id": "3072", "label": "3.0 TiB System Memory", "items": [("ALGH", 1)], "cache_gb": 3072},
    ],

    # 2. Connectivity.  An adapter pair (AHBL/AHBP) provides 8 ports.
    "connectivity_options": [
        {"id": "fc16_32", "label": "16 × 32Gb Fibre Channel",
         "items": [("AHBL", 2), ("ACSR", 16)], "fc_ports": 16},
        {"id": "fc32_32", "label": "32 × 32Gb Fibre Channel",
         "items": [("AHBL", 4), ("ACSR", 32)], "fc_ports": 32},
        {"id": "fc16_64", "label": "16 × 64Gb Fibre Channel",
         "items": [("AHBP", 2), ("ACSR", 16)], "fc_ports": 16},
        {"id": "fc24_64", "label": "24 × 64Gb Fibre Channel",
         "items": [("AHBP", 3), ("ACSR", 24)], "fc_ports": 24},
        {"id": "fc16_64_gbe8", "label": "16 × 64Gb Fibre Channel + 8 × 25GbE",
         "items": [("AHBP", 2), ("AHBM", 1), ("ACJ5", 4), ("ACSR", 8)], "fc_ports": 16},
    ],

    # 3./4. Capacity range → capacity (raw / physical TB from the document).
    "capacity_ranges": [
        {"id": "r1", "label": "119.7 – 212.2 Physical TB",
         "drive_feature": "ADSK", "drive_tb": 13.2,
         "options": [
             {"count": 14, "raw_tb": 184.8,  "physical_tb": 119.7},
             {"count": 18, "raw_tb": 237.6,  "physical_tb": 156.7},
             {"count": 24, "raw_tb": 316.8,  "physical_tb": 212.2},
         ]},
        {"id": "r2", "label": "313.6 – 572.6 Physical TB",
         "drive_feature": "ADSL", "drive_tb": 26.4,
         "options": [
             {"count": 18, "raw_tb": 475.2,  "physical_tb": 313.6},
             {"count": 24, "raw_tb": 633.6,  "physical_tb": 424.6},
             {"count": 32, "raw_tb": 844.8,  "physical_tb": 572.6},
         ]},
        {"id": "r3", "label": "627.4 – 1145.5 Physical TB",
         "drive_feature": "ADSM", "drive_tb": 52.8,
         "options": [
             {"count": 18, "raw_tb": 950.4,  "physical_tb": 627.3},
             {"count": 24, "raw_tb": 1267.2, "physical_tb": 849.4},
             {"count": 32, "raw_tb": 1689.6, "physical_tb": 1145.5},
         ]},
        {"id": "r4", "label": "1254.9 – 2291.4 Physical TB",
         "drive_feature": "ADSN", "drive_tb": 105.6,
         "options": [
             {"count": 18, "raw_tb": 1900.8, "physical_tb": 1254.9},
             {"count": 24, "raw_tb": 2534.4, "physical_tb": 1699.1},
             {"count": 32, "raw_tb": 3379.2, "physical_tb": 2291.4},
         ]},
    ],

    # 5. Shipping — non-discountable charge per shipping option.
    # Standard (AKCH): 741.00 EUR; Premium (AKNC): 900.00 EUR — read from CSV samples.
    "shipping_options": [
        {"id": "standard", "label": "Standard Shipping", "feature": "AKCH", "charge": 741.00},
        {"id": "premium",  "label": "Premium Shipping",  "feature": "AKNC", "charge": 900.00},
    ],
    "shipping_charge": 741.00,

    # 6./7./8. Expert Care.  Support price = ``pct`` × total HW price.
    # Percentages derived from CSV samples (support product price / 5078-A40 Price):
    #   5y Advanced:    411197.85 / 2741319.00 = 15.00%   (sample: ADSL×18, 64Gbps)
    #   5y PremFix:    1240115.46 / 3679867.83 = 33.70%   (sample: ADSM×24, 64Gbps+GbE)
    #   3y Premium:     717574.23 / 3679867.83 = 19.50%   (sample: ADSM×24, 64Gbps+GbE)
    # Remaining entries are estimates (no CSV sample available):
    #   5y Premium: assumed same ratio as FS7600 (~30%)
    #   3y Advanced: 0.6 × 5y Advanced rate (pattern from FS5600/FS7600)
    #   3y PremFix: FS7600 ratio (×1.0704 on 3y Premium)
    "support_terms": [3, 5],
    "support_types": ["Advanced", "Premium"],
    "committed_fix_types": ["Premium"],
    "support": {
        (5, "Advanced", False): {
            "feature": "ALK5", "feature_desc": "5 year IBM Storage Expert Care Advanced",
            "product": "5079-A05", "product_desc": "5 year IBM Storage Expert Care Advanced",
            "pct": 0.15},
        (5, "Premium", False): {
            "feature": "ALL5", "feature_desc": "5 year IBM Storage Expert Care premium",
            "product": "5079-P05", "product_desc": "5 year IBM Storage Expert Care Premium",
            "pct": 0.30,
            "estimate": "30% estimated — no CSV sample for 5y Premium (non-committed); verify in e-config"},
        (5, "Premium", True): {
            "feature": "ALDN",
            "feature_desc": "5 year, IBM Storage Expert Care Premium, 24hr Committed Fix",
            "product": "5079-PF5",
            "product_desc": "5 year, IBM Storage Expert Care Premium, 24hr Committed Fix",
            "pct": 0.337},
        (3, "Advanced", False): {
            "feature": "ALK3", "feature_desc": "3 year IBM Storage Expert Care Advanced",
            "product": "5079-A03", "product_desc": "3 year IBM Storage Expert Care Advanced",
            "pct": 0.09,
            "estimate": "9% estimated — no CSV sample for 3y Advanced (0.6 × 15%); verify in e-config"},
        (3, "Premium", False): {
            "feature": "ALL3", "feature_desc": "3 year IBM Storage Expert Care premium",
            "product": "5079-P03", "product_desc": "3 year IBM Storage Expert Care Premium",
            "pct": 0.195},
        (3, "Premium", True): {
            "feature": "ALLX",
            "feature_desc": "3 year, IBM Storage Expert Care Premium, 24hr Committed Fix",
            "product": "5079-PF3",
            "product_desc": "3 year, IBM Storage Expert Care Premium, 24hr Committed Fix",
            "pct": 0.2087,
            "estimate": "20.87% estimated — no CSV sample for 3y Committed Fix (×1.0704 on 3y Premium); verify in e-config"},
    },

    # SOFTWARE section.  ``price`` is the line total for ``qty`` (2 per min config sample).
    "software": {
        5: [
            {"product": "5608-B24", "product_desc": "5-Year Registration SWMA for 5608-PC2",
             "feature": "M3TDX6", "feature_desc": "Per Storage Device SWMA 5 Year Reg",
             "qty": 2, "price": 11728.00},
            {"product": "5608-PC2", "product_desc": "IBM Storage Intelligence Control",
             "feature": "M3R6QE", "feature_desc": "Per Storage Device with 1 Year SW Maint",
             "qty": 2, "price": 18180.00},
            {"product": "5775-ECP", "product_desc": "IBM Storage Expert Care Premium - 5 Year",
             "feature": "MACR2B", "feature_desc": "Expert Care Premium", "price": 0.0,
             "premium_only": True},
            {"product": "5775-STG", "product_desc": "Support Line for Storage - 5 Year",
             "feature": "PACMDA", "feature_desc": "Support per Server (N/C)", "price": 0.0},
        ],
        3: [
            {"product": "5608-B22", "product_desc": "3-Year Registration SWMA for 5608-PC2",
             "feature": "M3TBQH", "feature_desc": "Per Storage Device SWMA 3 Year Reg",
             "qty": 2, "price": 5866.00},
            {"product": "5608-PC2", "product_desc": "IBM Storage Intelligence Control",
             "feature": "M3R6QE", "feature_desc": "Per Storage Device with 1 Year SW Maint",
             "qty": 2, "price": 18180.00},
            {"product": "5773-ECP", "product_desc": "IBM Storage Expert Care Premium - 3 Year",
             "feature": "S1T0GD", "feature_desc": "Expert Care Premium", "price": 0.0,
             "premium_only": True},
            {"product": "5773-STG", "product_desc": "Support Line for Storage - 3 Year",
             "feature": "M1TVX4", "feature_desc": "Support per Server (N/C)", "price": 0.0},
        ],
    },

    # Media Retention is not part of the FS9600 option list.
    "media_retention": {"types": [], "feature_by_term": {}, "feature_desc": "",
                        "product": None, "price": None, "verified": False},

    "highlights": [
        "NVMe FlashCore Module 5 (13.2 – 105.6 TB), hardware compression, DRAID6",
        "Hardware encryption (ACEG) included as standard",
        "1.5 TiB cache in the base system, expandable to 3.0 TiB",
        "32Gb / 64Gb Fibre Channel, optional 25GbE",
    ],
}

# Models that appear as tiles in the wizard.  ``data`` is None → "Coming soon".
PRESET_MODELS: dict[str, dict | None] = {
    "FS5600": FS5600,
    "FS7600": FS7600,
    "FS9600": FS9600,
    "FSC300": FSC300,
}

PRESET_TILE_LABELS: dict[str, str] = {
    "FS5600": "FlashSystem 5600",
    "FS7600": "FlashSystem 7600",
    "FS9600": "FlashSystem 9600",
    "FSC300": "FlashSystem C300",
}
