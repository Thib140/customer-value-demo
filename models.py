"""
Moteurs de forecasting : NAÏF vs GRANULAIRE.

Deux approches comparées pour les mêmes phénomènes :

    SURVIVAL (churn)
        naïf      : taux mensuel uniforme (2%/mois sur tout le portefeuille)
        granulaire: hazard par POD = base × canal × tenure × spike_fin_engagement

    VOLUME
        naïf      : MWh moyen plat par POD, sans saisonnalité
        granulaire: MWh segmenté + profil saisonnier mensuel

    REVENUE
        naïf      : revenu moyen × nb PODs actifs
        granulaire: subscription_yearly/12 + variable * volume mensuel par POD

    COST
        sourcing : volume × prix marché (modulable par scénario)
        + cost-to-serve + opex (par POD actif)

L'écart cumulé NAÏF - GRANULAIRE sur 24 mois = la "valeur du backbone".
"""

from __future__ import annotations

import numpy as np
import pandas as pd

import config as cfg


# ============================================================================
# AXE TEMPOREL
# ============================================================================

def build_horizon() -> pd.DatetimeIndex:
    """Liste des mois M+1 à M+HORIZON_MONTHS depuis START_DATE."""
    start = pd.Timestamp(cfg.START_DATE)
    return pd.date_range(start=start, periods=cfg.HORIZON_MONTHS, freq="MS")


# ============================================================================
# MODÈLE 1 — SURVIVAL / CHURN
# ============================================================================

def naive_survival(df: pd.DataFrame, horizon: pd.DatetimeIndex) -> np.ndarray:
    """
    Modèle naïf : tout le portefeuille décroît au même rythme constant.
    Retourne une matrice (n_pods, n_months) de probabilités de survie.
    """
    n_pods = len(df)
    n_months = len(horizon)
    months = np.arange(1, n_months + 1)
    survival_curve = (1 - cfg.NAIVE_MONTHLY_CHURN) ** months  # shape (n_months,)
    # Broadcast à tous les PODs
    return np.tile(survival_curve, (n_pods, 1))


def granular_survival(df: pd.DataFrame, horizon: pd.DatetimeIndex) -> np.ndarray:
    """
    Modèle granulaire : hazard mensuel calculé par POD.

        hazard(pod, mois) = base_hazard
                          × channel_quality_multiplier
                          + early_tenure_penalty (si tenure < 3 mois)
                          + end_of_term_spike    (si on est à ±1 mois de fin engagement)

    Survie cumulée = produit des (1 - hazard) sur les mois.
    """
    n_pods = len(df)
    n_months = len(horizon)

    # Hazard mensuel dérivé du churn 24m par canal : h = 1 - (1 - churn_24m)^(1/24)
    monthly_hazard = 1 - (1 - df["churn_24m"].values.clip(0, 0.999)) ** (1 / 24)
    base = np.tile(monthly_hazard[:, None], (1, n_months))          # (n_pods, n_months)

    # Tenure (en mois) à chaque mois de l'horizon
    activation_months = (df["activation_date"].values.astype("datetime64[M]")
                         .astype(int))
    horizon_months = horizon.values.astype("datetime64[M]").astype(int)
    tenure = horizon_months[None, :] - activation_months[:, None]   # (n_pods, n_months)

    # Pénalité tenure précoce
    early_penalty = np.where(tenure < cfg.EARLY_TENURE_MONTHS,
                             cfg.EARLY_TENURE_PENALTY, 0.0)

    # Spike fin d'engagement (fenêtre ±1 mois autour de contract_end_date)
    contract_end_months = (df["contract_end_date"].values.astype("datetime64[M]")
                           .astype(int))
    months_to_end = horizon_months[None, :] - contract_end_months[:, None]
    in_end_window = np.abs(months_to_end) <= 1                      # (n_pods, n_months)

    spike_per_family = df["family"].map(cfg.END_OF_TERM_SPIKE).values
    end_spike = in_end_window * spike_per_family[:, None]

    # Hazard total (clip pour éviter > 1)
    hazard = np.clip(base + early_penalty + end_spike, 0.0, 0.95)

    # Survie cumulée
    survival = np.cumprod(1.0 - hazard, axis=1)
    return survival


# ============================================================================
# MODÈLE 2 — VOLUME
# ============================================================================

def naive_volume(df: pd.DataFrame, horizon: pd.DatetimeIndex) -> np.ndarray:
    """Volume mensuel = annual_mwh moyen / 12, plat. Identique pour tous."""
    n_pods = len(df)
    n_months = len(horizon)
    avg_monthly = df["annual_mwh"].mean() / 12
    return np.full((n_pods, n_months), avg_monthly)


def granular_volume(df: pd.DataFrame, horizon: pd.DatetimeIndex) -> np.ndarray:
    """
    Volume mensuel par POD = (annual_mwh / 12) × profil saisonnier du mois.
    Capture l'hétérogénéité de consommation entre segments.
    """
    monthly_base = (df["annual_mwh"].values / 12)[:, None]           # (n_pods, 1)
    seasonal = np.array([cfg.SEASONAL_PROFILE[m.month - 1] for m in horizon])
    return monthly_base * seasonal[None, :]                          # (n_pods, n_months)


# ============================================================================
# MODÈLE 3 — REVENUE & MARGIN
# ============================================================================

def compute_pnl(
    df: pd.DataFrame,
    horizon: pd.DatetimeIndex,
    survival: np.ndarray,
    volume: np.ndarray,
    market_index: float = 1.0,
) -> pd.DataFrame:
    """
    Reconstitue le P&L mensuel à partir des matrices survival × volume.

    market_index : multiplicateur sur le coût de sourcing (1.0 = baseline,
                   1.20 = +20% volatilité marché, etc.)

    Retourne un DataFrame indexé par mois avec :
        active_pods, volume_mwh, revenue, sourcing_cost, cost_to_serve,
        opex, gross_margin, net_margin
    """
    n_months = len(horizon)

    # Volume effectif (pondéré par probabilité de survie)
    effective_volume = survival * volume                              # (n_pods, n_months)
    monthly_volume_total = effective_volume.sum(axis=0)               # (n_months,)

    # Revenue : abonnement (mensualisé) + part variable
    monthly_subscription = (df["subscription_yearly"].values / 12)[:, None]
    monthly_variable_per_mwh = df["variable_per_mwh"].values[:, None]

    revenue_subscription = (survival * monthly_subscription).sum(axis=0)
    revenue_variable = (effective_volume * monthly_variable_per_mwh).sum(axis=0)
    revenue_total = revenue_subscription + revenue_variable

    # Coûts
    sourcing_cost = monthly_volume_total * cfg.SOURCING_COST_PER_MWH * market_index
    active_pods = survival.sum(axis=0)
    cost_to_serve = active_pods * (cfg.COST_TO_SERVE_YEARLY / 12)
    opex = active_pods * (cfg.OPEX_YEARLY / 12)

    gross_margin = revenue_total - sourcing_cost
    net_margin = gross_margin - cost_to_serve - opex

    pnl = pd.DataFrame({
        "month": horizon,
        "active_pods": active_pods,
        "volume_mwh": monthly_volume_total,
        "revenue": revenue_total,
        "sourcing_cost": sourcing_cost,
        "cost_to_serve": cost_to_serve,
        "opex": opex,
        "gross_margin": gross_margin,
        "net_margin": net_margin,
    }).set_index("month")

    # Extrapolation au portefeuille complet
    money_cols = ["revenue", "sourcing_cost", "cost_to_serve", "opex",
                  "gross_margin", "net_margin"]
    volume_cols = ["volume_mwh", "active_pods"]
    for col in money_cols + volume_cols:
        pnl[col] = pnl[col] * cfg.SCALE_FACTOR

    return pnl


# ============================================================================
# ORCHESTRATION
# ============================================================================

def run_both_models(df: pd.DataFrame, market_index: float = 1.0) -> dict:
    """
    Lance les deux modèles en parallèle et retourne tous les artefacts.

    Returns:
        {
            'horizon': DatetimeIndex,
            'naive':   {'survival', 'volume', 'pnl'},
            'granular':{'survival', 'volume', 'pnl'},
            'gap':     DataFrame (granular - naive sur tous les KPIs €)
        }
    """
    horizon = build_horizon()

    surv_n = naive_survival(df, horizon)
    surv_g = granular_survival(df, horizon)
    vol_n = naive_volume(df, horizon)
    vol_g = granular_volume(df, horizon)

    pnl_n = compute_pnl(df, horizon, surv_n, vol_n, market_index)
    pnl_g = compute_pnl(df, horizon, surv_g, vol_g, market_index)

    gap = pnl_g - pnl_n

    return {
        "horizon": horizon,
        "naive":    {"survival": surv_n, "volume": vol_n, "pnl": pnl_n},
        "granular": {"survival": surv_g, "volume": vol_g, "pnl": pnl_g},
        "gap": gap,
    }


if __name__ == "__main__":
    # Smoke test
    from data_generator import generate_portfolio

    df = generate_portfolio()
    results = run_both_models(df, market_index=1.0)

    print("=" * 70)
    print("PROJECTION 24 MOIS — Italie pilote (extrapolé au portefeuille complet)")
    print("=" * 70)

    for label in ("naive", "granular"):
        pnl = results[label]["pnl"]
        total_gm = pnl["gross_margin"].sum() / 1e6
        total_nm = pnl["net_margin"].sum() / 1e6
        end_pods = pnl["active_pods"].iloc[-1] / 1e3
        print(f"\n  Modèle {label.upper():9s}")
        print(f"    Marge brute cumulée 24M : {total_gm:>8.1f} M€")
        print(f"    Marge nette cumulée 24M : {total_nm:>8.1f} M€")
        print(f"    PODs actifs M+24        : {end_pods:>8.1f} k")

    gap_gm = results["gap"]["gross_margin"].sum() / 1e6
    gap_nm = results["gap"]["net_margin"].sum() / 1e6
    print()
    print("=" * 70)
    print(f"  GAP cumulé (granulaire - naïf)")
    print(f"    sur marge brute : {gap_gm:>+8.1f} M€")
    print(f"    sur marge nette : {gap_nm:>+8.1f} M€")
    print("=" * 70)
