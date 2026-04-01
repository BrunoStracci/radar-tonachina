"""
Radar Tonachina - Dashboard Demo (VERSÃO ULTRA SIMPLES)

Este é um arquivo standalone que funciona sem GitHub, sem API, sem nada.
Basta ter Python + Streamlit instalados.

Como usar:
1. streamlit run dashboard_simples.py
2. Ou: python -m streamlit run dashboard_simples.py

Para deploy no Streamlit Cloud:
- Faça upload deste arquivo único em https://streamlit.io/cloud
- Pronto!
"""

import streamlit as st
import pandas as pd
import plotly.express as px

# Config
st.set_page_config(page_title="Radar Tonachina - Demo", page_icon="📊", layout="wide")

# ==================== DADOS MOCKADOS ====================

produtos = [
    {
        "id": "EML001",
        "fornecedor": "Emilar",
        "titulo": "Samsung Galaxy A54 128GB",
        "preco": 1299,
        "categoria": "Celulares",
        "score": 92,
    },
    {
        "id": "EML002",
        "fornecedor": "Emilar",
        "titulo": "JBL Tune 510BT",
        "preco": 199,
        "categoria": "Eletrônicos",
        "score": 88,
    },
    {
        "id": "EML003",
        "fornecedor": "Emilar",
        "titulo": "Dell Inspiron i5",
        "preco": 2899,
        "categoria": "Notebooks",
        "score": 95,
    },
    {
        "id": "CLK001",
        "fornecedor": "Clink",
        "titulo": "Samsung A54 128GB",
        "preco": 1249,
        "categoria": "Celulares",
        "score": 91,
    },
    {
        "id": "CLK002",
        "fornecedor": "Clink",
        "titulo": "JBL 510BT Wireless",
        "preco": 189,
        "categoria": "Eletrônicos",
        "score": 87,
    },
    {
        "id": "ZNI001",
        "fornecedor": "Zeinimport",
        "titulo": 'Monitor LG 24"',
        "preco": 899,
        "categoria": "Monitores",
        "score": 90,
    },
    {
        "id": "ZNI002",
        "fornecedor": "Zeinimport",
        "titulo": "Teclado Redragon",
        "preco": 249,
        "categoria": "Periféricos",
        "score": 86,
    },
    {
        "id": "ZNI003",
        "fornecedor": "Zeinimport",
        "titulo": "Webcam Logitech C920",
        "preco": 399,
        "categoria": "Periféricos",
        "score": 88,
    },
]

oportunidades = [
    {
        "titulo": "Samsung Galaxy A54",
        "fornecedor": "Clink",
        "preco_forn": 1249,
        "preco_mp": 1899,
        "margem": 34,
        "lucro": 650,
    },
    {
        "titulo": "JBL Tune 510BT",
        "fornecedor": "Clink",
        "preco_forn": 189,
        "preco_mp": 299,
        "margem": 37,
        "lucro": 110,
    },
    {
        "titulo": 'Monitor LG 24"',
        "fornecedor": "Zeinimport",
        "preco_forn": 899,
        "preco_mp": 1199,
        "margem": 25,
        "lucro": 300,
    },
    {
        "titulo": "Dell Inspiron i5",
        "fornecedor": "Emilar",
        "preco_forn": 2899,
        "preco_mp": 3499,
        "margem": 17,
        "lucro": 600,
    },
]

alertas = [
    {
        "tipo": "alta",
        "titulo": "💰 Preço pode aumentar 15%",
        "msg": "Preço 15% abaixo do mercado",
        "prod": "Samsung A54",
    },
    {
        "tipo": "media",
        "titulo": "⚠️ Margem baixa",
        "msg": "Margem 12% abaixo do mínimo",
        "prod": "JBL 510BT",
    },
    {
        "tipo": "alta",
        "titulo": "🔴 Preço muito alto",
        "msg": "25% acima da média",
        "prod": "Dell i5",
    },
]

# ==================== INTERFACE ====================

st.markdown(
    """
<style>
.banner { background: linear-gradient(90deg, #667eea, #764ba2); padding: 1rem; border-radius: 10px; color: white; text-align: center; margin-bottom: 1rem; }
.card { background: #f0f2f6; padding: 1rem; border-radius: 0.5rem; border-left: 4px solid #1f77b4; }
.opp-card { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 1rem; border-radius: 10px; margin-bottom: 0.5rem; }
</style>
""",
    unsafe_allow_html=True,
)

# Sidebar
st.sidebar.title("📊 Radar Tonachina")
st.sidebar.markdown('<div class="banner">🎮 MODO DEMONSTRAÇÃO</div>', unsafe_allow_html=True)

page = st.sidebar.radio("Menu", ["🏠 Dashboard", "📦 Produtos", "💰 Oportunidades", "🚨 Alertas"])

st.sidebar.markdown("---")
st.sidebar.info("Versão demo com dados simulados")

# Pages
if page == "🏠 Dashboard":
    st.markdown(
        '<div class="banner"><h1>🏠 Dashboard - Radar Tonachina</h1></div>', unsafe_allow_html=True
    )

    cols = st.columns(4)
    cols[0].metric("📦 Produtos", len(produtos))
    cols[1].metric("🏷️ Categorizados", "8/8")
    cols[2].metric("💰 Oportunidades", len(oportunidades))
    cols[3].metric("📊 Margem Média", "28%")

    st.markdown("---")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Fornecedores")
        forn_count = {"Emilar": 3, "Clink": 2, "Zeinimport": 3}
        fig = px.pie(
            values=list(forn_count.values()),
            names=list(forn_count.keys()),
            color_discrete_sequence=px.colors.sequential.Blues,
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Top Oportunidades")
        for i, opp in enumerate(oportunidades[:3], 1):
            st.markdown(
                f"""
            <div class="opp-card">
                <b>#{i} {opp['titulo'][:20]}...</b><br>
                💵 Lucro: R${opp['lucro']} | 📈 Margem: {opp['margem']}%
            </div>
            """,
                unsafe_allow_html=True,
            )

elif page == "📦 Produtos":
    st.header("📦 Produtos Consolidados")
    df = pd.DataFrame(produtos)

    filtro = st.selectbox("Fornecedor", ["Todos", "Emilar", "Clink", "Zeinimport"])
    if filtro != "Todos":
        df = df[df["fornecedor"] == filtro]

    st.dataframe(df, use_container_width=True)
    st.write(f"**{len(df)} produtos**")

elif page == "💰 Oportunidades":
    st.header("💰 Oportunidades de Arbitragem")

    for opp in oportunidades:
        with st.container():
            col1, col2, col3 = st.columns([3, 1, 1])
            col1.markdown(
                f"""
            <div class="opp-card">
                <b>{opp['titulo']}</b><br>
                🏭 {opp['fornecedor']} | 💵 R${opp['preco_forn']} → 🏪 R${opp['preco_mp']}
            </div>
            """,
                unsafe_allow_html=True,
            )
            col2.metric("Margem", f"{opp['margem']}%")
            col3.metric("Lucro", f"R${opp['lucro']}")

elif page == "🚨 Alertas":
    st.header("🚨 Alertas do Sistema")

    for alt in alertas:
        color = "#ff9900" if alt["tipo"] == "alta" else "#ffcc00"
        st.markdown(
            f"""
        <div style="border-left: 4px solid {color}; padding: 10px; margin-bottom: 10px; background: #f0f2f6;">
            <b>{alt['titulo']}</b><br>
            {alt['msg']}<br>
            <small>Produto: {alt['prod']}</small>
        </div>
        """,
            unsafe_allow_html=True,
        )

st.sidebar.markdown("---")
st.sidebar.caption("Radar Tonachina v1.0 - Demo")
