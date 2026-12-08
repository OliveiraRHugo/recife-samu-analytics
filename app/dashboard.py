import json
from pathlib import Path

import altair as alt
import duckdb
import pandas as pd
import streamlit as st

from samu_platform.service_layer.analytics import (
    cluster_neighborhoods,
    compute_contingency_cramers_v,
    forecast_monthly_series,
)

GOLD_ANALITICO = Path("data/gold/mart_samu_analitico.parquet")
CATALOG_JSON = Path("docs/catalog_metadata.json")

st.set_page_config(
    page_title="SAMU-192 Recife | Analytics & Governance",
    page_icon="🚑",
    layout="wide",
)


@st.cache_data(ttl=300)
def load_gold_data() -> pd.DataFrame:
    return duckdb.sql(f"SELECT * FROM '{GOLD_ANALITICO.as_posix()}'").df()


def build_ranked_bar_chart(
    data: pd.DataFrame,
    category_col: str,
    value_col: str,
    title: str,
) -> alt.LayerChart:
    mean_val = float(data[value_col].mean())
    median_val = float(data[value_col].median())

    bars = (
        alt.Chart(data)
        .mark_bar(cornerRadiusEnd=4, color="#2563eb")
        .encode(
            x=alt.X(f"{value_col}:Q", title="Ocorrências"),
            y=alt.Y(f"{category_col}:N", sort="-x", title=None),
            tooltip=[
                alt.Tooltip(f"{category_col}:N", title=title),
                alt.Tooltip(f"{value_col}:Q", title="Ocorrências", format=","),
            ],
        )
    )

    ref_df = pd.DataFrame(
        [
            {"metrica": f"Média ({mean_val:,.0f})", "valor": mean_val},
            {"metrica": f"Mediana ({median_val:,.0f})", "valor": median_val},
        ]
    )
    rules = (
        alt.Chart(ref_df)
        .mark_rule(strokeWidth=2, strokeDash=[5, 4])
        .encode(
            x="valor:Q",
            color=alt.Color("metrica:N", scale=alt.Scale(range=["#dc2626", "#d97706"]), title=""),
            tooltip=[
                alt.Tooltip("metrica:N", title="Referência"),
                alt.Tooltip("valor:Q", title="Valor", format=",.1f"),
            ],
        )
    )
    return (bars + rules).properties(height=360).configure_legend(orient="top")


def build_forecast_line_chart(combined_df: pd.DataFrame) -> alt.LayerChart:
    hist = combined_df[combined_df["serie"] == "Realizado"]
    mean_val = float(hist["valor"].mean())
    median_val = float(hist["valor"].median())

    lines = (
        alt.Chart(combined_df)
        .mark_line(point=True, strokeWidth=2.5)
        .encode(
            x=alt.X("mes_referencia:T", title="Mês de Referência"),
            y=alt.Y("valor:Q", title="Ocorrências"),
            color=alt.Color(
                "serie:N",
                scale=alt.Scale(domain=["Realizado", "Previsão"], range=["#2563eb", "#10b981"]),
                title="",
            ),
            strokeDash=alt.StrokeDash(
                "serie:N",
                scale=alt.Scale(domain=["Realizado", "Previsão"], range=[[1, 0], [6, 4]]),
                legend=None,
            ),
            tooltip=[
                alt.Tooltip("mes_referencia:T", title="Mês", format="%Y-%m"),
                alt.Tooltip("serie:N", title="Série"),
                alt.Tooltip("valor:Q", title="Ocorrências", format=",.0f"),
            ],
        )
    )

    ref_df = pd.DataFrame(
        [
            {"ref": f"Média ({mean_val:,.0f})", "y": mean_val},
            {"ref": f"Mediana ({median_val:,.0f})", "y": median_val},
        ]
    )
    rules = (
        alt.Chart(ref_df)
        .mark_rule(strokeWidth=1.8, strokeDash=[4, 4])
        .encode(
            y="y:Q",
            color=alt.Color("ref:N", scale=alt.Scale(range=["#dc2626", "#d97706"]), title=""),
            tooltip=[
                alt.Tooltip("ref:N", title="Referência"),
                alt.Tooltip("y:Q", title="Valor", format=",.1f"),
            ],
        )
    )
    return (lines + rules).properties(height=380).configure_legend(orient="top")


def build_contingency_heatmap(
    pct_table: pd.DataFrame, row_col: str, col_col: str
) -> alt.LayerChart:
    melted = pct_table.reset_index().melt(id_vars=row_col, var_name=col_col, value_name="pct")
    base = alt.Chart(melted).encode(
        x=alt.X(f"{col_col}:N", title=col_col),
        y=alt.Y(f"{row_col}:N", title=row_col),
    )
    rects = base.mark_rect().encode(
        color=alt.Color("pct:Q", scale=alt.Scale(scheme="blues"), title="% na linha"),
        tooltip=[
            alt.Tooltip(f"{row_col}:N", title=row_col),
            alt.Tooltip(f"{col_col}:N", title=col_col),
            alt.Tooltip("pct:Q", title="% na linha", format=".1f"),
        ],
    )
    text = base.mark_text(fontSize=11).encode(
        text=alt.Text("pct:Q", format=".1f"),
        color=alt.condition(alt.datum.pct > 35, alt.value("white"), alt.value("#111827")),
    )
    return (rects + text).properties(height=360)


def format_yoy_delta(current: float, previous: float, prev_year: int) -> str | None:
    if previous <= 0:
        return None
    pct = ((current - previous) / previous) * 100.0
    return f"{pct:+.1f}% vs {prev_year}"


st.title("🚑 Plataforma Analítica e de Governança — SAMU-192 Recife")

if not GOLD_ANALITICO.exists():
    st.error("Arquivo mart_samu_analitico.parquet não encontrado. Execute o dbt build primeiro.")
    st.stop()

df_all = load_gold_data()

with st.sidebar:
    st.header("Filtros Analíticos")
    anos_disp = sorted(df_all["ano"].dropna().unique().tolist())
    anos_sel = st.multiselect("Anos", options=anos_disp, default=anos_disp)

    mun_disp = sorted(df_all["municipio"].dropna().unique().tolist())
    mun_sel = st.multiselect("Município", options=mun_disp, default=[])

    bairros_base = df_all[df_all["municipio"].isin(mun_sel)] if mun_sel else df_all
    bairros_disp = sorted(bairros_base["bairro"].dropna().unique().tolist())
    bairros_sel = st.multiselect("Bairro", options=bairros_disp, default=[])

    tipos_disp = sorted(df_all["tipo_ocorrencia"].dropna().unique().tolist())
    tipos_sel = st.multiselect("Categoria / Tipo", options=tipos_disp, default=[])

    faixas_disp = sorted(df_all["faixa_etaria"].dropna().unique().tolist())
    faixas_sel = st.multiselect("Faixa Etária", options=faixas_disp, default=[])

    sexos_disp = sorted(df_all["sexo"].dropna().unique().tolist())
    sexos_sel = st.multiselect("Sexo", options=sexos_disp, default=[])

    desf_disp = sorted(df_all["motivo_desfecho"].dropna().unique().tolist())
    desf_sel = st.multiselect("Desfecho", options=desf_disp, default=[])

mask_dim = pd.Series(True, index=df_all.index)
if mun_sel:
    mask_dim &= df_all["municipio"].isin(mun_sel)
if bairros_sel:
    mask_dim &= df_all["bairro"].isin(bairros_sel)
if tipos_sel:
    mask_dim &= df_all["tipo_ocorrencia"].isin(tipos_sel)
if faixas_sel:
    mask_dim &= df_all["faixa_etaria"].isin(faixas_sel)
if sexos_sel:
    mask_dim &= df_all["sexo"].isin(sexos_sel)
if desf_sel:
    mask_dim &= df_all["motivo_desfecho"].isin(desf_sel)

df_dim = df_all[mask_dim]
df_filtered = df_dim[df_dim["ano"].isin(anos_sel)] if anos_sel else df_dim

tab_home, tab_exec, tab_adv, tab_matriz, tab_gov = st.tabs(
    [
        "🏠 Início & Guia",
        "📊 Visão Executiva",
        "🔬 Previsão & Padrões",
        "📋 Tabela & Exportação",
        "🛡️ Governança & Linhagem",
    ]
)

with tab_home:
    st.subheader("Propósito e Objetivos do Painel")
    st.markdown(
        """
Esta plataforma transforma os microdados públicos do **SAMU-192 (Secretaria de Saúde da
Prefeitura do Recife)** em indicadores auditáveis para apoio à gestão de frota, priorização
territorial e monitoramento epidemiológico — seguindo práticas de **Data Governance (DMBOK)**,
**Data Quality** e **Analytics Engineering**.
        """
    )

    i1, i2, i3 = st.columns(3)
    i1.info(
        "**Fonte Oficial**\n\nPortal de Dados Abertos do Recife (API CKAN — Secretaria de Saúde, "
        "tag `samu`, série histórica 2016–2026)."
    )
    i2.info(
        "**Periodicidade (RNF-04)**\n\nVerificação automática no **último dia de cada mês** "
        "(`0 0 L * *`) via Apache Airflow, com *Short-Circuit* idempotente (*no-op*)."
    )
    i3.info(
        "**Privacidade & Contratos**\n\nColuna `endereco` removida na camada Silver (LGPD). "
        "Todos os marts possuem **Data Contracts** (`enforced: true`) e 25+ testes dbt."
    )

    st.subheader("Como Navegar e Interpretar os Dados")
    st.markdown(
        """
- **Filtros na barra lateral:** aplicam-se simultaneamente a todas as abas analíticas.
- **📊 Visão Executiva:** KPIs com variação anual (*YoY* do último ano selecionado vs ano anterior),
  evolução mensal com **Média, Mediana e projeção**, além dos rankings de bairros e desfechos.
- **🔬 Previsão & Padrões:** segmentação de bairros via **K-Means** (com tratamento de outliers
  extremos e perfil de demanda × % idosos × % causas externas) e **Mapa de Calor de Associação**
  (leitura percentual por linha + V de Cramér).
- **📋 Tabela & Exportação:** monte matrizes dinâmicas e exporte CSVs prontos para Excel.
- **🛡️ Governança & Linhagem:** consulte o grafo de linhagem Bronze → Silver → Gold, políticas LGPD,
  contratos ativos e o dicionário completo de colunas.
        """
    )

with tab_exec:
    if df_filtered.empty:
        st.warning("Nenhum registro encontrado para os filtros selecionados.")
    else:
        ano_ref = int(df_filtered["ano"].max())
        ano_ant = ano_ref - 1
        df_cur = df_dim[df_dim["ano"] == ano_ref]
        df_prev = df_dim[df_dim["ano"] == ano_ant]

        total_geral = int(df_filtered["total_ocorrencias"].sum())
        cur_chamados = float(df_cur["total_ocorrencias"].sum())
        prev_chamados = float(df_prev["total_ocorrencias"].sum())

        bairros_total = int(df_filtered["bairro"].nunique())
        cur_bairros = float(df_cur["bairro"].nunique())
        prev_bairros = float(df_prev["bairro"].nunique())

        qtd_id = float(df_filtered["qtd_idades_validas"].sum())
        idade_media = float(df_filtered["soma_idades"].sum()) / qtd_id if qtd_id > 0 else 0.0
        cur_id_qtd = float(df_cur["qtd_idades_validas"].sum())
        prev_id_qtd = float(df_prev["qtd_idades_validas"].sum())
        cur_id_med = float(df_cur["soma_idades"].sum()) / cur_id_qtd if cur_id_qtd > 0 else 0.0
        prev_id_med = float(df_prev["soma_idades"].sum()) / prev_id_qtd if prev_id_qtd > 0 else 0.0

        top_tipo_series = (
            df_filtered.groupby("tipo_ocorrencia")["total_ocorrencias"]
            .sum()
            .sort_values(ascending=False)
        )
        top_tipo = str(top_tipo_series.index[0]) if not top_tipo_series.empty else "-"

        st.caption(f"Comparativo YoY nos cartões: ano {ano_ref} vs {ano_ant} (mesmos filtros).")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric(
            "Total de Ocorrências",
            f"{total_geral:,}".replace(",", "."),
            delta=format_yoy_delta(cur_chamados, prev_chamados, ano_ant),
        )
        c2.metric(
            "Bairros Atendidos",
            f"{bairros_total:,}".replace(",", "."),
            delta=format_yoy_delta(cur_bairros, prev_bairros, ano_ant),
        )
        c3.metric(
            "Idade Média (anos)",
            f"{idade_media:.1f}",
            delta=format_yoy_delta(cur_id_med, prev_id_med, ano_ant),
        )
        c4.metric("Principal Categoria", top_tipo)

        serie_df = (
            df_filtered.groupby("mes_referencia", as_index=False)["total_ocorrencias"]
            .sum()
            .sort_values("mes_referencia")
        )
        horizonte = st.slider("Horizonte de previsão (meses)", min_value=3, max_value=12, value=6)
        combined_fcst, fcst_method = forecast_monthly_series(serie_df, horizon=horizonte)
        st.subheader(f"Evolução Mensal + Projeção ({fcst_method})")
        st.altair_chart(build_forecast_line_chart(combined_fcst), use_container_width=True)

        col_l, col_r = st.columns(2)
        with col_l:
            bairros_df = (
                df_filtered[df_filtered["bairro"] != "NAO INFORMADO"]
                .groupby("bairro", as_index=False)["total_ocorrencias"]
                .sum()
                .sort_values("total_ocorrencias", ascending=False)
                .head(10)
            )
            st.subheader("Top 10 Bairros (com Média e Mediana)")
            if not bairros_df.empty:
                st.altair_chart(
                    build_ranked_bar_chart(bairros_df, "bairro", "total_ocorrencias", "Bairro"),
                    use_container_width=True,
                )

        with col_r:
            desfecho_df = (
                df_filtered.groupby("motivo_desfecho", as_index=False)["total_ocorrencias"]
                .sum()
                .sort_values("total_ocorrencias", ascending=False)
                .head(10)
            )
            st.subheader("Principais Desfechos (com Média e Mediana)")
            if not desfecho_df.empty:
                st.altair_chart(
                    build_ranked_bar_chart(
                        desfecho_df, "motivo_desfecho", "total_ocorrencias", "Desfecho"
                    ),
                    use_container_width=True,
                )

with tab_adv:
    if df_filtered.empty:
        st.warning("Sem dados para análise avançada com os filtros atuais.")
    else:
        st.subheader("1. Segmentação Operacional de Bairros (K-Means)")
        st.caption(
            "Agrupa bairros por Volume (escala log), % de pacientes 60+ e % de Causas Externas."
        )
        s1, s2, s3 = st.columns(3)
        k_clusters = s1.slider("Quantidade de perfis (clusters)", 2, 5, 3)
        min_calls = s2.slider("Mínimo de chamados por bairro", 10, 500, 100, step=10)
        excluir_outliers = s3.checkbox("Isolar outliers extremos (IQR 3x)", value=True)

        cl_res = cluster_neighborhoods(
            df_filtered,
            n_clusters=k_clusters,
            min_calls=min_calls,
            exclude_outliers=excluir_outliers,
        )
        if not cl_res.outliers.empty:
            out_names = ", ".join(cl_res.outliers["bairro"].tolist())
            st.info(
                f"Outliers extremos isolados do gráfico para não distorcer os clusters: "
                f"**{out_names}** ({len(cl_res.outliers)} registro(s))."
            )

        if cl_res.clustered.empty:
            st.info("Aumente a seleção de bairros ou reduza o mínimo de chamados.")
        else:
            scatter = (
                alt.Chart(cl_res.clustered)
                .mark_circle(size=95, opacity=0.85)
                .encode(
                    x=alt.X("pct_idosos:Q", title="% de Chamados 60+ Anos"),
                    y=alt.Y("total_ocorrencias:Q", title="Volume Total de Chamados"),
                    size=alt.Size("pct_externas:Q", title="% Causas Externas"),
                    color=alt.Color("cluster:N", title="Perfil"),
                    tooltip=[
                        "bairro",
                        "cluster",
                        "total_ocorrencias",
                        "pct_idosos",
                        "pct_externas",
                        "idade_media",
                    ],
                )
                .properties(height=380)
            )
            st.altair_chart(scatter, use_container_width=True)
            st.dataframe(cl_res.clustered.head(15), use_container_width=True)

        st.subheader("2. Mapa de Calor de Associação (% por Linha + V de Cramér)")
        st.caption(
            "Cada célula mostra o % dentro da categoria da linha (as linhas somam 100%). "
            "Quanto mais escuro o azul, maior a concentração."
        )
        cat_opts = ["tipo_ocorrencia", "motivo_desfecho", "faixa_etaria", "sexo", "bairro"]
        cc1, cc2 = st.columns(2)
        var_a = cc1.selectbox("Categoria da Linha", options=cat_opts, index=0)
        var_b = cc2.selectbox("Categoria da Coluna", options=cat_opts, index=2)

        if var_a == var_b:
            st.info("Escolha duas categorias diferentes para calcular a associação.")
        else:
            res = compute_contingency_cramers_v(df_filtered, var_a, var_b)
            m1, m2, m3 = st.columns(3)
            m1.metric("V de Cramér (0 a 1)", f"{res.cramers_v:.3f}")
            m2.metric("Força da Associação", res.strength)
            m3.metric(
                "Significância (p-valor)",
                "< 0.001" if res.p_value < 0.001 else f"{res.p_value:.3f}",
            )
            st.success(res.top_insight)
            st.altair_chart(
                build_contingency_heatmap(res.pct_table, var_a, var_b),
                use_container_width=True,
            )
            with st.expander("Ver tabela com valores absolutos (contagem de chamados)"):
                st.dataframe(res.table, use_container_width=True)

with tab_matriz:
    st.subheader("Matriz Analítica e Exportação de Relatório")
    if df_filtered.empty:
        st.warning("Sem dados para exibir com os filtros atuais.")
    else:
        col_dim1, col_dim2 = st.columns(2)
        dim_opts = [
            "bairro",
            "tipo_ocorrencia",
            "motivo_desfecho",
            "faixa_etaria",
            "sexo",
            "municipio",
        ]
        row_dim = col_dim1.selectbox("Linhas da Matriz", options=dim_opts, index=0)
        col_dim = col_dim2.selectbox("Colunas da Matriz", options=["ano", *dim_opts], index=0)

        matriz = pd.pivot_table(
            df_filtered,
            values="total_ocorrencias",
            index=row_dim,
            columns=col_dim,
            aggfunc="sum",
            fill_value=0,
            margins=True,
            margins_name="Total",
        )
        st.dataframe(matriz, use_container_width=True)

        csv_matriz = matriz.to_csv(sep=";", encoding="utf-8-sig").encode("utf-8-sig")
        csv_detalhado = (
            df_filtered.drop(columns=["soma_idades", "qtd_idades_validas"])
            .to_csv(index=False, sep=";", encoding="utf-8-sig")
            .encode("utf-8-sig")
        )
        b1, b2 = st.columns(2)
        b1.download_button(
            label="📥 Exportar Matriz (CSV para Excel)",
            data=csv_matriz,
            file_name=f"samu_matriz_{row_dim}_x_{col_dim}.csv",
            mime="text/csv",
        )
        b2.download_button(
            label="📥 Exportar Base Filtrada (CSV para Excel)",
            data=csv_detalhado,
            file_name="samu_recife_filtrado.csv",
            mime="text/csv",
        )

with tab_gov:
    st.subheader("Linhagem de Dados (End-to-End)")
    st.graphviz_chart(
        """
        digraph lineage {
            rankdir=LR;
            node [shape=box, style="rounded,filled", fontname="Sans-Serif", fontsize=10];
            ckan [label="API CKAN Recife\\n(Dados Abertos)", fillcolor="#e2e8f0"];
            bronze [label="Bronze Parquet\\n(dlt + State JSON)", fillcolor="#fde68a"];
            silver [label="stg_samu_ocorrencias\\n(Silver + LGPD)", fillcolor="#bfdbfe"];
            g1 [label="mart_samu_mensal_bairro\\n(Gold Contract)", fillcolor="#bbf7d0"];
            g2 [label="mart_samu_desfecho_tipo\\n(Gold Contract)", fillcolor="#bbf7d0"];
            g3 [label="mart_samu_analitico\\n(Gold Contract)", fillcolor="#bbf7d0"];
            bi [label="Streamlit Dashboard\\n& Catálogo Docs", fillcolor="#ddd6fe"];
            ckan -> bronze -> silver;
            silver -> g1 -> bi;
            silver -> g2 -> bi;
            silver -> g3 -> bi;
        }
        """
    )

    st.subheader("Metadados, Data Contracts e Qualidade")
    if not CATALOG_JSON.exists():
        st.warning("Catálogo não encontrado. Execute o exportador de governança primeiro.")
    else:
        meta = json.loads(CATALOG_JSON.read_text(encoding="utf-8"))
        g1, g2, g3, g4 = st.columns(4)
        g1.metric("Modelos Governados", len(meta["models"]))
        g2.metric("Recursos Bronze (CKAN)", meta["bronze_resources_tracked"])
        g3.metric("Contratos Ativos", sum(1 for m in meta["models"] if m["contract_enforced"]))
        g4.metric("SLA Mensal (RNF-04)", "0 0 L * *")

        st.info(
            "**Nota de Data Quality (Origem):** o portal histórico usa grafias variantes como "
            "`EXTERNA` e `CAUSAS EXTERNAS` ou `GERAIS` e `GERAIS/OUTROS`. Mantemos os termos "
            "originais rastreáveis na Silver/Gold para transparência com a Secretaria de Saúde."
        )

        st.subheader("Papéis de Governança (DAMA-DMBOK)")
        if "governance_roles" in meta:
            st.dataframe(meta["governance_roles"], use_container_width=True, hide_index=True)

        st.subheader("Conformidade Legal e Regulatória")
        if "legal_framework" in meta:
            st.dataframe(meta["legal_framework"], use_container_width=True, hide_index=True)

        st.subheader("Dicionário de Dados e Contratos por Modelo")
        for model in meta["models"]:
            with st.expander(f"📦 {model['name']} — camada {model['layer']}", expanded=False):
                status = "Ativo (enforced: true)" if model["contract_enforced"] else "Inativo"
                st.write(f"**Descrição:** {model['description']}")
                st.write(f"**Data Contract:** {status}")
                st.write(f"**Política LGPD:** {model['pii_policy']}")
                st.dataframe(model["columns"], use_container_width=True)
