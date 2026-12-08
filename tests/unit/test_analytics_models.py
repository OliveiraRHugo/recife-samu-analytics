import pandas as pd

from samu_platform.service_layer.analytics import (
    cluster_neighborhoods,
    compute_contingency_cramers_v,
    forecast_monthly_series,
)


def test_forecast_monthly_series_returns_horizon_points() -> None:
    dates = pd.date_range("2024-01-01", periods=12, freq="MS")
    serie = pd.DataFrame({"mes_referencia": dates, "total_ocorrencias": range(100, 220, 10)})

    combined, method = forecast_monthly_series(serie, horizon=4)

    assert len(combined[combined["serie"] == "Previsão"]) == 4
    assert "Regressão" in method


def test_contingency_and_clustering_run_cleanly() -> None:
    df = pd.DataFrame(
        {
            "bairro": ["BOA VIAGEM", "CASA AMARELA", "SANTO AMARO", "RECIFE"],
            "tipo_ocorrencia": ["CLINICO", "CAUSAS EXTERNAS", "CLINICO", "CAUSAS EXTERNAS"],
            "faixa_etaria": ["60+ ANOS", "18-29 ANOS", "60+ ANOS", "30-44 ANOS"],
            "motivo_desfecho": ["REMOCAO", "REMOCAO", "ORIENTACAO", "REMOCAO"],
            "total_ocorrencias": [500, 300, 150, 120],
            "soma_idades": [25000, 10500, 6000, 3600],
            "qtd_idades_validas": [500, 300, 150, 120],
        }
    )

    res = compute_contingency_cramers_v(df, "tipo_ocorrencia", "motivo_desfecho")
    cl_res = cluster_neighborhoods(df, n_clusters=2, min_calls=50, exclude_outliers=False)

    assert 0.0 <= res.cramers_v <= 1.0
    assert "%" in res.top_insight
    assert len(cl_res.clustered) == 4
    assert cl_res.clustered["cluster"].nunique() == 2
