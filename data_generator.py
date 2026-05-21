"""
Génération d'un portefeuille B2C énergie italien synthétique.

Output : un DataFrame pandas avec une ligne par POD et les attributs suivants :
    pod_id, product, family, channel, segment, activation_date,
    contract_end_date, subscription_yearly, variable_per_mwh, annual_mwh

Usage :
    from data_generator import generate_portfolio
    df = generate_portfolio(seed=42)
"""

from __future__ import annotations

import numpy as np
import pandas as pd

import config as cfg


def _weighted_choice(rng: np.random.Generator, options: dict, key: str = "share") -> np.ndarray:
    """Helper : tirage pondéré sur un dict {label: {share: ...}}."""
    keys = list(options.keys())
    weights = np.array([options[k][key] for k in keys])
    weights = weights / weights.sum()
    return rng.choice(keys, size=cfg.DEMO_PORTFOLIO_SIZE, p=weights)


def generate_portfolio(seed: int = 42) -> pd.DataFrame:
    """
    Génère le portefeuille de PODs.

    Le mix produit/canal/segment respecte les parts définies en config.
    Les dates d'activation sont étalées sur HISTORY_MONTHS pour avoir
    un mélange réaliste de cohortes (récentes vs anciennes).
    """
    rng = np.random.default_rng(seed)
    n = cfg.DEMO_PORTFOLIO_SIZE

    # ---- Tirages catégoriels ----
    products = _weighted_choice(rng, cfg.PRODUCTS)
    channels = _weighted_choice(rng, cfg.CHANNELS)
    segments = _weighted_choice(rng, cfg.SEGMENTS)

    # ---- Dates d'activation : étalées sur HISTORY_MONTHS avant START_DATE ----
    start = pd.Timestamp(cfg.START_DATE)
    months_back = rng.integers(low=1, high=cfg.HISTORY_MONTHS, size=n)
    activation_dates = pd.to_datetime(
        [start - pd.DateOffset(months=int(m)) for m in months_back]
    )

    # ---- Construction du DataFrame ----
    df = pd.DataFrame({
        "pod_id": [f"POD_{i:07d}" for i in range(n)],
        "product": products,
        "channel": channels,
        "segment": segments,
        "activation_date": activation_dates,
    })

    # Enrichissement à partir de la config
    df["family"] = df["product"].map(lambda p: cfg.PRODUCTS[p]["family"])
    df["duration_months"] = df["product"].map(lambda p: cfg.PRODUCTS[p]["duration_months"])
    df["product_type"] = df["product"].map(lambda p: cfg.PRODUCTS[p]["type"])

    df["contract_end_date"] = df.apply(
        lambda r: r["activation_date"] + pd.DateOffset(months=int(r["duration_months"])),
        axis=1,
    )

    df["subscription_yearly"] = df["product"].map(lambda p: cfg.TARIFFS[p]["subscription_yearly"])
    df["variable_per_mwh"] = df["product"].map(lambda p: cfg.TARIFFS[p]["variable_per_mwh"])

    df["annual_mwh"] = df["segment"].map(lambda s: cfg.SEGMENTS[s]["annual_mwh"])
    # Légère variabilité individuelle (±15%) pour réalisme
    df["annual_mwh"] *= rng.normal(loc=1.0, scale=0.15, size=n).clip(0.5, 1.5)

    df["cac"] = df["channel"].map(lambda c: cfg.CHANNELS[c]["cac"])
    df["churn_24m"] = df["channel"].map(lambda c: cfg.CHANNELS[c]["churn_24m"])

    return df


def portfolio_summary(df: pd.DataFrame) -> dict:
    """KPIs résumés (extrapolés au portefeuille complet)."""
    n_demo = len(df)
    scale = cfg.SCALE_FACTOR

    avg_revenue = df["subscription_yearly"].mean() + df["variable_per_mwh"].mean() * df["annual_mwh"].mean()
    total_revenue_full = avg_revenue * n_demo * scale

    return {
        "pods_demo": n_demo,
        "pods_full": int(n_demo * scale),
        "avg_annual_revenue_per_pod": float(avg_revenue),
        "total_revenue_extrapolated": float(total_revenue_full),
    }


if __name__ == "__main__":
    # Smoke test
    df = generate_portfolio()
    print(df.head())
    print()
    print(f"Shape: {df.shape}")
    print()
    print("Mix produit :")
    print(df["product"].value_counts(normalize=True).sort_index())
    print()
    print("Summary KPIs :")
    for k, v in portfolio_summary(df).items():
        print(f"  {k}: {v:,.2f}" if isinstance(v, float) else f"  {k}: {v:,}")
