"""
Business configuration — Pilot Country (~750k PODs, ELE + GAS).

All parameters centralised here for easy calibration.
Pilot Country represents a generic European retail energy market.
All values are realistic order-of-magnitude figures, anonymised.

Structure:
    1. SIZING
    2. HORIZON
    3. COMMODITY (ELE / GAS)
    4. PRODUCTS (tariff families)
    5. CHANNELS
    6. SEGMENTS (consumption profiles)
    7. TARIFFS (by commodity × product)
    8. COSTS (by commodity)
    9. CHURN & RENEWAL
   10. NEW SALES
"""

# ============================================================================
# 1. PORTFOLIO SIZING
# ============================================================================

DEMO_PORTFOLIO_SIZE = 50_000          # PODs simulated (for interactive speed)
FULL_PORTFOLIO_SIZE = 2_000_000       # Pilot Country full portfolio
SCALE_FACTOR = FULL_PORTFOLIO_SIZE / DEMO_PORTFOLIO_SIZE

COUNTRY = "Pilot Country"
CURRENCY = "€"

# ============================================================================
# 2. TIME HORIZON
# ============================================================================

START_DATE = "2026-05-01"
HORIZON_MONTHS = 24
HISTORY_MONTHS = 60

# ============================================================================
# 3. COMMODITY (ELE / GAS)
# ============================================================================
# Mix typical of European retail markets with both commodities.

COMMODITIES = {
    "ELE": {"share": 0.40, "label": "Electricity"},
    "GAS": {"share": 0.60, "label": "Gas"},
}

# ============================================================================
# 4. PRODUCTS (tariff families — applicable to both commodities)
# ============================================================================
# A = basic fixed · B = market-indexed · C = premium long commitment

PRODUCTS = {
    "A1": {"family": "A", "type": "fixe",     "duration_months": 12, "share": 0.20},
    "A2": {"family": "A", "type": "fixe",     "duration_months": 12, "share": 0.20},
    "A3": {"family": "A", "type": "fixe",     "duration_months": 24, "share": 0.10},
    "A4": {"family": "A", "type": "fixe",     "duration_months": 24, "share": 0.10},
    "B1": {"family": "B", "type": "variable", "duration_months": 12, "share": 0.15},
    "B2": {"family": "B", "type": "variable", "duration_months": 24, "share": 0.10},
    "B3": {"family": "B", "type": "variable", "duration_months": 12, "share": 0.05},
    "C1": {"family": "C", "type": "fixe",     "duration_months": 36, "share": 0.07},
    "C2": {"family": "C", "type": "fixe",     "duration_months": 36, "share": 0.03},
}

# ============================================================================
# 5. ACQUISITION CHANNELS
# ============================================================================

CHANNELS = {
    "D2D": {
        "share": 0.25, "cac": 175,
        "churn_3m": 0.13, "churn_12m": 0.67, "churn_24m": 0.89,
        "agencies": {
            "D2D_Agence_01": {"churn_3m": 0.15, "churn_12m": 0.74, "churn_24m": 0.96, "npv": -59},
            "D2D_Agence_02": {"churn_3m": 0.10, "churn_12m": 0.68, "churn_24m": 0.89, "npv": -58},
            "D2D_Agence_03": {"churn_3m": 0.18, "churn_12m": 0.65, "churn_24m": 0.86, "npv": -13},
            "D2D_Agence_04": {"churn_3m": 0.16, "churn_12m": 0.62, "churn_24m": 0.83, "npv": -1},
            "D2D_Agence_05": {"churn_3m": 0.14, "churn_12m": 0.66, "churn_24m": 0.88, "npv": -31},
            "D2D_Agence_06": {"churn_3m": 0.13, "churn_12m": 0.76, "churn_24m": 0.97, "npv": -39},
            "D2D_Agence_07": {"churn_3m": 0.19, "churn_12m": 0.77, "churn_24m": 0.98, "npv": -39},
            "D2D_Agence_08": {"churn_3m": 0.03, "churn_12m": 0.51, "churn_24m": 0.72, "npv": +36},
            "D2D_Agence_09": {"churn_3m": 0.13, "churn_12m": 0.63, "churn_24m": 0.84, "npv": -20},
            "D2D_Agence_10": {"churn_3m": 0.10, "churn_12m": 0.71, "churn_24m": 0.92, "npv": -2},
        }
    },
    "DPS": {
        "share": 0.05, "cac": 120,
        "churn_3m": 0.16, "churn_12m": 0.44, "churn_24m": 0.65,
        "agencies": {
            "DPS_Agence_01": {"churn_3m": 0.09, "churn_12m": 0.39, "churn_24m": 0.65, "npv": +9},
            "DPS_Agence_02": {"churn_3m": 0.22, "churn_12m": 0.48, "churn_24m": 0.65, "npv": +17},
        }
    },
    "I2S": {
        "share": 0.15, "cac": 80,
        "churn_3m": 0.10, "churn_12m": 0.26, "churn_24m": 0.40,
        "agencies": {
            "I2S_Agence_01": {"churn_3m": 0.10, "churn_12m": 0.25, "churn_24m": 0.40, "npv": +152},
            "I2S_Agence_02": {"churn_3m": 0.10, "churn_12m": 0.26, "churn_24m": 0.40, "npv": +185},
        }
    },
    "Ranger": {
        "share": 0.15, "cac": 60,
        "churn_3m": 0.07, "churn_12m": 0.67, "churn_24m": 0.89,
        "agencies": {
            "Ranger_Agence_01": {"churn_3m": 0.07, "churn_12m": 0.67, "churn_24m": 0.89, "npv": -25},
        }
    },
    "TLS": {
        "share": 0.10, "cac": 50,
        "churn_3m": 0.28, "churn_12m": 0.58, "churn_24m": 0.74,
        "agencies": {
            "TLS_Agence_01": {"churn_3m": 0.25, "churn_12m": 0.53, "churn_24m": 0.70, "npv": +1},
            "TLS_Agence_02": {"churn_3m": 0.31, "churn_12m": 0.63, "churn_24m": 0.78, "npv": -30},
        }
    },
    "Web": {
        "share": 0.30, "cac": 25,
        "churn_3m": 0.12, "churn_12m": 0.32, "churn_24m": 0.51,
        "agencies": {
            "Web_Agence_01": {"churn_3m": 0.13, "churn_12m": 0.31, "churn_24m": 0.49, "npv": +117},
            "Web_Agence_02": {"churn_3m": 0.14, "churn_12m": 0.38, "churn_24m": 0.57, "npv": +29},
            "Web_Agence_03": {"churn_3m": 0.08, "churn_12m": 0.28, "churn_24m": 0.47, "npv": +96},
        }
    },
}

# ============================================================================
# 6. CONSUMPTION SEGMENTS (volumes per commodity)
# ============================================================================
# ELE residential average : ~2,500 kWh/yr
# GAS residential average : ~14,000 kWh/yr
# SME : significantly higher volumes

SEGMENT_VOLUMES_MWH = {
    ("ELE", "residential"): 2.5,
    ("GAS", "residential"): 14.0,
}

SEGMENT_MIX = {
    "residential": {"share": 1.0, "label": "Residential"},
}

# Monthly seasonal profile (Jan→Dec), per commodity.
# ELE: moderate winter peak (partial electric heating) + small summer dip
# GAS: very seasonal — strong winter peak, near-zero summer

SEASONAL_PROFILE_ELE = [1.20, 1.15, 1.05, 0.92, 0.88, 0.90,
                        0.95, 0.95, 0.92, 0.98, 1.05, 1.15]   # sum ~12

SEASONAL_PROFILE_GAS = [1.95, 1.80, 1.40, 0.95, 0.55, 0.30,
                        0.25, 0.25, 0.40, 0.85, 1.40, 1.90]   # sum ~12

# ============================================================================
# 7. TARIFFS (€/yr subscription, €/MWh variable) — by commodity
# ============================================================================
# ELE: ~180-200 €/MWh customer-facing (excl. taxes/distribution)
# GAS: ~80-100 €/MWh customer-facing

TARIFFS = {
    "ELE": {
        "A1": {"subscription_yearly": 144, "variable_per_mwh": 195},
        "A2": {"subscription_yearly": 156, "variable_per_mwh": 188},
        "A3": {"subscription_yearly": 168, "variable_per_mwh": 185},
        "A4": {"subscription_yearly": 180, "variable_per_mwh": 182},
        "B1": {"subscription_yearly": 120, "variable_per_mwh": 175},
        "B2": {"subscription_yearly": 132, "variable_per_mwh": 172},
        "B3": {"subscription_yearly": 120, "variable_per_mwh": 178},
        "C1": {"subscription_yearly": 240, "variable_per_mwh": 215},
        "C2": {"subscription_yearly": 264, "variable_per_mwh": 218},
    },
    "GAS": {
        "A1": {"subscription_yearly":  96, "variable_per_mwh":  95},
        "A2": {"subscription_yearly": 108, "variable_per_mwh":  92},
        "A3": {"subscription_yearly": 120, "variable_per_mwh":  90},
        "A4": {"subscription_yearly": 132, "variable_per_mwh":  88},
        "B1": {"subscription_yearly":  84, "variable_per_mwh":  85},
        "B2": {"subscription_yearly":  96, "variable_per_mwh":  82},
        "B3": {"subscription_yearly":  84, "variable_per_mwh":  88},
        "C1": {"subscription_yearly": 180, "variable_per_mwh": 105},
        "C2": {"subscription_yearly": 192, "variable_per_mwh": 108},
    },
}

# ============================================================================
# 8. COSTS (by commodity)
# ============================================================================

SOURCING_COST_PER_MWH = {
    "ELE": 150,   # current reference (Apr 2026 forward)
    "GAS":  70,
}

# Historical forward prices at time of hedging — (year, month): €/MWh
# Fixed products (Family A, C) are hedged at signature → sourcing cost is locked
SOURCING_CURVE = {
    "ELE": {
        (2021, 4): 85,  (2021, 7): 92,  (2021, 10): 125,
        (2022, 1): 165, (2022, 4): 210, (2022, 7): 285, (2022, 10): 325,
        (2023, 1): 245, (2023, 4): 175, (2023, 7): 138, (2023, 10): 128,
        (2024, 1): 118, (2024, 4): 108, (2024, 7): 104, (2024, 10): 116,
        (2025, 1): 124, (2025, 4): 130, (2025, 7): 136, (2025, 10): 142,
        (2026, 1): 146, (2026, 4): 150,
    },
    "GAS": {
        (2021, 4): 25,  (2021, 7): 32,  (2021, 10): 58,
        (2022, 1): 88,  (2022, 4): 125, (2022, 7): 175, (2022, 10): 205,
        (2023, 1): 142, (2023, 4): 88,  (2023, 7): 68,  (2023, 10): 56,
        (2024, 1): 47,  (2024, 4): 44,  (2024, 7): 41,  (2024, 10): 47,
        (2025, 1): 52,  (2025, 4): 55,  (2025, 7): 59,  (2025, 10): 63,
        (2026, 1): 67,  (2026, 4): 70,
    },
}

# Family B (indexed) — retailer takes only a service spread, no price risk
SOURCING_SPREAD_INDEXED = {"ELE": 8, "GAS": 5}

# Volume tier thresholds (MWh/yr) — [low_bound, high_bound]
# Below low → Petit | Between → Moyen | Above high → Gros
VOLUME_THRESHOLDS = {
    "ELE": [1.5, 4.0],    # Low <1.5 | Medium 1.5-4 | High >4
    "GAS": [8.0, 18.0],   # Low <8   | Medium 8-18  | High >18
}

VOLUME_TIERS   = ["Low", "Medium", "High"]
TENURE_BUCKETS = ["New", "Mid", "Loyal"]    # 0-12m | 12-36m | >36m

# Cost-to-serve matrix (€/POD/yr) keyed by (commodity, volume_tier, tenure_bucket)
# New:    onboarding queries, first bills → higher cost
# Mid:    stable, moderate contact
# Loyal:  minimal contact, auto-pay
# Low:    fixed cost diluted over small revenue → relatively high per POD
# High:   complex billing but spread over high revenue
COST_TO_SERVE_MATRIX = {
    ("ELE", "Low",    "New"):   90, ("ELE", "Low",    "Mid"): 55, ("ELE", "Low",    "Loyal"): 40,
    ("ELE", "Medium", "New"):   75, ("ELE", "Medium", "Mid"): 48, ("ELE", "Medium", "Loyal"): 36,
    ("ELE", "High",   "New"):   65, ("ELE", "High",   "Mid"): 42, ("ELE", "High",   "Loyal"): 30,
    ("GAS", "Low",    "New"):   95, ("GAS", "Low",    "Mid"): 60, ("GAS", "Low",    "Loyal"): 45,
    ("GAS", "Medium", "New"):   80, ("GAS", "Medium", "Mid"): 52, ("GAS", "Medium", "Loyal"): 40,
    ("GAS", "High",   "New"):   70, ("GAS", "High",   "Mid"): 46, ("GAS", "High",   "Loyal"): 33,
}

# Backward-compat flat value (weighted avg across segments) — used for opex display only
COST_TO_SERVE_YEARLY = {"ELE": 52, "GAS": 57}

# Opex amortised (€/POD/yr)
OPEX_YEARLY = {
    "ELE": 25,
    "GAS": 25,
}

# ============================================================================
# 9. CHURN & RENEWAL
# ============================================================================

# NAIVE: uniform monthly rate across the whole portfolio
NAIVE_MONTHLY_CHURN = 0.020   # 2%/month

# GRANULAR: organic hazard during the contract
GRANULAR_BASE_HAZARD = 0.008

EARLY_TENURE_PENALTY = 0.010
EARLY_TENURE_MONTHS = 3

# Renewal rate by product family (binary decision at end-of-term)
RENEWAL_RATE = {
    "A": 0.60,
    "B": 0.50,
    "C": 0.85,
}

# ============================================================================
# 10. NEW SALES
# ============================================================================
# 1.0%/month = ~12%/yr gross acquisition → ~7.5k new sales/mo for 750k portfolio.

MONTHLY_ACQUISITION_RATE = 0.010

# Product mix for new sales (1.0 = neutral)
NEW_SALES_PRODUCT_MIX_SHIFT = {
    "A1": 1.0, "A2": 1.0, "A3": 1.0, "A4": 1.0,
    "B1": 1.2, "B2": 1.2, "B3": 1.2,
    "C1": 0.7, "C2": 0.7,
}
