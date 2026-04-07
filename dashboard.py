"""Streamlit dashboard for viewing ad intelligence opportunities.

Run as standalone Streamlit app: streamlit run outputs/dashboard.py
"""

import json
from datetime import datetime, timedelta

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from streamlit_autorefresh import st_autorefresh

import config
from storage.database import Database, get_opportunities
from utils.logger import get_logger

logger = get_logger(__name__)


def load_opportunities() -> list[dict]:
    """Load opportunities from database."""
    try:
        return get_opportunities()
    except Exception as e:
        logger.error(f"Error loading opportunities: {e}")
        return []


def main():
    """Main dashboard application."""
    st.set_page_config(
        page_title="Ad Intelligence Dashboard",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Auto-refresh every 60 seconds
    st_autorefresh(interval=60 * 1000, key="datarefresh")
    
    st.title("🎯 Ad Intelligence Dashboard")
    
    # === SIDEBAR FILTERS ===
    with st.sidebar:
        st.header("Filtros")
        
        tiers = st.multiselect(
            "Tiers",
            options=["S", "A", "B", "C", "D"],
            default=["S", "A"],
            key="tiers_filter"
        )
        
        acoes = st.multiselect(
            "Ações Recomendadas",
            options=["replicar", "afiliado", "oferecer_servico", "monitorar"],
            default=["replicar", "afiliado"],
            key="acoes_filter"
        )
        
        min_days = st.slider(
            "Mínimo de Dias Rodando",
            min_value=0,
            max_value=90,
            value=20,
            step=5
        )
        
        date_picker = st.date_input(
            "Data para visualização histórica",
            value=datetime.now().date()
        )
        
        refresh_interval = st.number_input(
            "Atualizar a cada (segundos)",
            min_value=10,
            max_value=300,
            value=60,
            step=10
        )
        
        if st.button("🔄 Recarregar", use_container_width=True):
            st.rerun()
    
    # Load data
    all_opportunities = load_opportunities()
    
    # Filter by selections
    filtered = [
        o for o in all_opportunities
        if o.get("tier") in tiers
        and o.get("days_running", 0) >= min_days
    ]
    
    # === TOP METRICS ===
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        s_count = len([o for o in filtered if o.get("tier") == "S"])
        st.metric("Tier S", s_count, "🚨 Urgente")
    
    with col2:
        a_count = len([o for o in filtered if o.get("tier") == "A"])
        st.metric("Tier A", a_count, "🔥 Alto potencial")
    
    with col3:
        avg_score = (
            sum(o.get("score", 0) for o in filtered) / len(filtered)
            if filtered
            else 0
        )
        st.metric("Score Médio", f"{avg_score:.1f}", "📊 Oportunidade")
    
    with col4:
        affiliate_count = len([
            o for o in filtered
            if o.get("enrichment", {}).get("has_affiliate_program")
        ])
        st.metric("Com Afiliados", affiliate_count, "💰 Monetizável")
    
    st.divider()
    
    # === MAIN TABLE ===
    if filtered:
        st.subheader("Oportunidades Ranked")
        
        # Prepare dataframe
        df_data = []
        for opp in filtered:
            df_data.append({
                "Domain": opp.get("domain", "?"),
                "Página": opp.get("page_name", "?"),
                "Dias": opp.get("days_running", 0),
                "Criativas": opp.get("active_creatives", 0),
                "Tráfego": opp.get("traffic_trend", "?"),
                "Tier": opp.get("tier", "?"),
                "Score": opp.get("score", 0),
                "Ação": (
                    opp.get("acao_recomendada", "monitorar")
                    .replace("_", " ")
                    .title()
                ),
                "Nicho": opp.get("nicho", "?")[:20],
            })
        
        df = pd.DataFrame(df_data)
        
        # Display table
        st.dataframe(
            df.sort_values("Score", ascending=False),
            use_container_width=True,
            height=400
        )
    else:
        st.info("Nenhuma oportunidade encontrada com os filtros selecionados")
    
    st.divider()
    
    # === DETAIL VIEW ===
    if filtered:
        st.subheader("🔍 Análise Detalhada")
        
        domains = [o.get("domain") for o in filtered]
        selected_domain = st.selectbox(
            "Selecione um domínio para análise detalhada",
            options=domains
        )
        
        if selected_domain:
            opp = next(
                (o for o in filtered if o.get("domain") == selected_domain),
                None
            )
            
            if opp:
                col1, col2 = st.columns([2, 1])
                
                with col1:
                    st.write(f"### {selected_domain}")
                    st.write(f"**Página:** {opp.get('page_name')}")
                    st.write(f"**Nicho:** {opp.get('nicho')}")
                    st.write(f"**Modelo de Negócio:** {opp.get('modelo_negocio')}")
                    st.write(f"**Público Alvo:** {opp.get('publico_alvo')}")
                    st.write(f"**Proposta de Valor:** {opp.get('proposta_valor')}")
                
                with col2:
                    st.metric("Score Total", opp.get("score", 0), f"Tier {opp.get('tier')}")
                    st.metric("Dias Rodando", opp.get("days_running", 0))
                    st.metric("Criativas", opp.get("active_creatives", 0))
                
                # Score breakdown
                breakdown = opp.get("breakdown", {})
                if breakdown:
                    st.write("**Score Breakdown:**")
                    
                    breakdown_data = []
                    for key, val in breakdown.items():
                        breakdown_data.append({
                            "Dimensão": key.replace("_", " ").title(),
                            "Score": val.get("score", 0),
                            "Máximo": val.get("max", 0),
                            "Descrição": val.get("description", "")
                        })
                    
                    df_breakdown = pd.DataFrame(breakdown_data)
                    st.dataframe(df_breakdown, use_container_width=True, hide_index=True)
                    
                    # Chart
                    fig = px.bar(
                        df_breakdown,
                        x="Dimensão",
                        y="Score",
                        color="Score",
                        text="Score"
                    )
                    st.plotly_chart(fig, use_container_width=True)
                
                # Risks
                risks = opp.get("riscos", [])
                if risks:
                    st.write("**⚠️ Riscos:**")
                    for risk in risks:
                        st.write(f"  • {risk}")
                
                # Opportunities
                opportunities = opp.get("oportunidades", [])
                if opportunities:
                    st.write("**✨ Oportunidades:**")
                    for opps in opportunities:
                        st.write(f"  • {opps}")
                
                # Reasoning
                st.write("**💡 Raciocínio:**")
                st.write(opp.get("razao_monetizacao", "N/A"))
    
    st.divider()
    
    # === CHARTS ===
    col1, col2 = st.columns(2)
    
    with col1:
        if filtered:
            st.write("**Score Distribution**")
            scores = [o.get("score", 0) for o in filtered]
            fig = px.histogram(
                x=scores,
                nbins=20,
                labels={"x": "Score", "y": "Count"},
                title="Distribuição de Scores"
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Sem dados para gráfico")
    
    with col2:
        if filtered:
            st.write("**Tier Distribution**")
            tiers_count = {}
            for o in filtered:
                tier = o.get("tier")
                tiers_count[tier] = tiers_count.get(tier, 0) + 1
            
            if tiers_count:
                fig = px.pie(
                    values=list(tiers_count.values()),
                    names=list(tiers_count.keys()),
                    title="Distribuição por Tier"
                )
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Sem dados para gráfico")
    
    # Auto-refresh
    st.write("---")
    st.caption(f"Atualizado em {datetime.now().strftime('%H:%M:%S')}")
    
    # Schedule refresh using streamlit's built-in method
    import time
    if not st.session_state.get("refresh_scheduled"):
        st.session_state.refresh_scheduled = True
        time.sleep(refresh_interval)
        st.rerun()


if __name__ == "__main__":
    main()
