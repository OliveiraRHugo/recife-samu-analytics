from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from statsmodels.tsa.holtwinters import ExponentialSmoothing


@dataclass(frozen=True)
class ContingencyResult:
    table: pd.DataFrame
    pct_table: pd.DataFrame
    chi2: float
    p_value: float
    cramers_v: float
    strength: str
    top_insight: str


@dataclass(frozen=True)
class ClusterResult:
    clustered: pd.DataFrame
    outliers: pd.DataFrame


def forecast_monthly_series(
    serie_df: pd.DataFrame,
    horizon: int = 6,
) -> tuple[pd.DataFrame, str]:
    df = serie_df.copy().sort_values("mes_referencia")
    df["mes_referencia"] = pd.to_datetime(df["mes_referencia"])
    ts = df.set_index("mes_referencia")["total_ocorrencias"].asfreq("MS").ffill()

    future_dates = pd.date_range(
        start=ts.index[-1] + pd.offsets.MonthBegin(1),
        periods=horizon,
        freq="MS",
    )

    method = "Regressão Linear"
    if len(ts) >= 24:
        try:
            model = ExponentialSmoothing(
                ts,
                trend="add",
                seasonal="add",
                seasonal_periods=12,
            ).fit(optimized=True)
            preds = np.maximum(model.forecast(horizon).to_numpy(dtype=float), 0.0)
            method = "Holt-Winters (Tendência + Sazonalidade)"
        except Exception:
            preds = _linear_projection(ts.to_numpy(dtype=float), horizon)
    else:
        preds = _linear_projection(ts.to_numpy(dtype=float), horizon)

    hist_out = pd.DataFrame(
        {
            "mes_referencia": ts.index,
            "valor": ts.to_numpy(dtype=float),
            "serie": "Realizado",
        }
    )
    fcst_out = pd.DataFrame(
        {
            "mes_referencia": future_dates,
            "valor": np.round(preds, 1),
            "serie": "Previsão",
        }
    )
    return pd.concat([hist_out, fcst_out], ignore_index=True), method


def _linear_projection(values: np.ndarray, horizon: int) -> np.ndarray:
    x = np.arange(len(values), dtype=float)
    if len(values) < 2:
        return np.full(horizon, float(values[-1]) if len(values) else 0.0)
    slope, intercept = np.polyfit(x, values, 1)
    future_x = np.arange(len(values), len(values) + horizon, dtype=float)
    return np.asarray(np.maximum(slope * future_x + intercept, 0.0), dtype=float)


def compute_contingency_cramers_v(
    df: pd.DataFrame,
    row_col: str,
    col_col: str,
    top_n: int = 8,
) -> ContingencyResult:
    top_rows = (
        df.groupby(row_col)["total_ocorrencias"]
        .sum()
        .sort_values(ascending=False)
        .head(top_n)
        .index
    )
    top_cols = (
        df.groupby(col_col)["total_ocorrencias"]
        .sum()
        .sort_values(ascending=False)
        .head(top_n)
        .index
    )
    sub = df[df[row_col].isin(top_rows) & df[col_col].isin(top_cols)]
    table = pd.pivot_table(
        sub,
        values="total_ocorrencias",
        index=row_col,
        columns=col_col,
        aggfunc="sum",
        fill_value=0,
    )
    row_totals = table.sum(axis=1).replace(0, 1)
    pct_table = table.div(row_totals, axis=0).mul(100.0).round(1)

    chi2, p_val, _, _ = chi2_contingency(table.to_numpy())
    n = float(table.to_numpy().sum())
    min_dim = min(table.shape) - 1
    cramers_v = float(np.sqrt(chi2 / (n * min_dim))) if n > 0 and min_dim > 0 else 0.0

    if cramers_v >= 0.30:
        strength = "Forte"
    elif cramers_v >= 0.15:
        strength = "Moderada"
    elif cramers_v >= 0.05:
        strength = "Fraca"
    else:
        strength = "Desprezível"

    stacked = pct_table.stack()
    top_pair = stacked.idxmax()
    top_pct = float(stacked.max())
    insight = (
        f"Maior concentração relativa: dentro de '{top_pair[0]}', "
        f"{top_pct:.1f}% dos chamados concentram-se em '{top_pair[1]}'."
    )

    return ContingencyResult(
        table=table,
        pct_table=pct_table,
        chi2=float(chi2),
        p_value=float(p_val),
        cramers_v=cramers_v,
        strength=strength,
        top_insight=insight,
    )


def cluster_neighborhoods(
    df: pd.DataFrame,
    n_clusters: int = 3,
    min_calls: int = 100,
    exclude_outliers: bool = True,
) -> ClusterResult:
    valid = df[df["bairro"] != "NAO INFORMADO"].copy()
    valid["is_idoso"] = np.where(valid["faixa_etaria"] == "60+ ANOS", valid["total_ocorrencias"], 0)
    valid["is_externa"] = np.where(
        valid["tipo_ocorrencia"].str.contains("EXTERNA", na=False),
        valid["total_ocorrencias"],
        0,
    )

    agg = valid.groupby("bairro", as_index=False).agg(
        total_ocorrencias=("total_ocorrencias", "sum"),
        soma_idades=("soma_idades", "sum"),
        qtd_idades=("qtd_idades_validas", "sum"),
        chamados_idosos=("is_idoso", "sum"),
        chamados_externas=("is_externa", "sum"),
    )
    agg = agg[(agg["total_ocorrencias"] >= min_calls) & (agg["qtd_idades"] > 0)].copy()
    if len(agg) < n_clusters:
        return ClusterResult(clustered=pd.DataFrame(), outliers=pd.DataFrame())

    agg["idade_media"] = (agg["soma_idades"] / agg["qtd_idades"]).round(1)
    agg["pct_idosos"] = (agg["chamados_idosos"] / agg["total_ocorrencias"] * 100.0).round(1)
    agg["pct_externas"] = (agg["chamados_externas"] / agg["total_ocorrencias"] * 100.0).round(1)

    out_cols = ["bairro", "total_ocorrencias", "pct_idosos", "pct_externas"]
    outliers = pd.DataFrame(columns=out_cols)
    work = agg.copy()
    if exclude_outliers and len(work) >= 10:
        q1 = float(work["total_ocorrencias"].quantile(0.25))
        q3 = float(work["total_ocorrencias"].quantile(0.75))
        upper_fence = q3 + 3.0 * (q3 - q1)
        outliers = work[work["total_ocorrencias"] > upper_fence].copy()
        work = work[work["total_ocorrencias"] <= upper_fence].copy()

    if len(work) < n_clusters:
        return ClusterResult(clustered=pd.DataFrame(), outliers=outliers)

    feat = np.column_stack(
        [
            np.log1p(work["total_ocorrencias"].to_numpy(dtype=float)),
            work["pct_idosos"].to_numpy(dtype=float),
            work["pct_externas"].to_numpy(dtype=float),
        ]
    )
    scaled = StandardScaler().fit_transform(feat)
    km = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    work["cluster_raw"] = km.fit_predict(scaled)

    order = (
        work.groupby("cluster_raw")["total_ocorrencias"]
        .mean()
        .sort_values(ascending=False)
        .index.tolist()
    )
    rank_map = {cid: f"Perfil {idx + 1}" for idx, cid in enumerate(order)}
    work["cluster"] = work["cluster_raw"].map(rank_map)

    cols = [
        "bairro",
        "cluster",
        "total_ocorrencias",
        "pct_idosos",
        "pct_externas",
        "idade_media",
    ]
    return ClusterResult(
        clustered=work[cols].sort_values("total_ocorrencias", ascending=False),
        outliers=outliers[out_cols],
    )
