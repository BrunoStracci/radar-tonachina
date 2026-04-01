"""
Dashboard Web - Radar Tonachina (VERSÃO DEMO)

Interface visual com dados de demonstração para Streamlit Cloud.
Funciona sem API backend - dados simulados para apresentação.

Acesso: https://radar-tonachina-USERNAME.streamlit.app
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

# Configuração da página
st.set_page_config(
    page_title="Radar Tonachina - Dashboard Demo",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ==================== DADOS DE DEMONSTRAÇÃO ====================


@st.cache_data
def get_produtos_demo():
    """Retorna produtos de demonstração"""
    return [
        {
            "id_interno": "EML001",
            "fornecedor": "Emilar",
            "titulo": "Smartphone Samsung Galaxy A54 128GB",
            "preco": 1299.00,
            "categoria_shopee": "Celulares > Smartphones",
            "score_categorizacao": 92.5,
        },
        {
            "id_interno": "EML002",
            "fornecedor": "Emilar",
            "titulo": "Fone Bluetooth JBL Tune 510BT",
            "preco": 199.00,
            "categoria_shopee": "Eletrônicos > Fones",
            "score_categorizacao": 88.3,
        },
        {
            "id_interno": "EML003",
            "fornecedor": "Emilar",
            "titulo": "Notebook Dell Inspiron 15 i5 8GB",
            "preco": 2899.00,
            "categoria_shopee": "Informática > Notebooks",
            "score_categorizacao": 95.1,
        },
        {
            "id_interno": "EML004",
            "fornecedor": "Emilar",
            "titulo": "Mouse Logitech MX Master 3S",
            "preco": 499.00,
            "categoria_shopee": "Informática > Periféricos",
            "score_categorizacao": 89.7,
        },
        {
            "id_interno": "CLK001",
            "fornecedor": "Clink",
            "titulo": "Smartphone Samsung A54 128GB Preto",
            "preco": 1249.00,
            "categoria_shopee": "Celulares > Smartphones",
            "score_categorizacao": 91.2,
        },
        {
            "id_interno": "CLK002",
            "fornecedor": "Clink",
            "titulo": "Headphone JBL 510BT Wireless",
            "preco": 189.00,
            "categoria_shopee": "Eletrônicos > Fones",
            "score_categorizacao": 87.5,
        },
        {
            "id_interno": "CLK003",
            "fornecedor": "Clink",
            "titulo": 'Laptop Dell Intel i5 15"',
            "preco": 2799.00,
            "categoria_shopee": "Informática > Notebooks",
            "score_categorizacao": 93.8,
        },
        {
            "id_interno": "ZNI001",
            "fornecedor": "Zeinimport",
            "titulo": 'Monitor LG 24" Full HD IPS',
            "preco": 899.00,
            "categoria_shopee": "Informática > Monitores",
            "score_categorizacao": 90.4,
        },
        {
            "id_interno": "ZNI002",
            "fornecedor": "Zeinimport",
            "titulo": "Teclado Mecânico Redragon",
            "preco": 249.00,
            "categoria_shopee": "Informática > Periféricos",
            "score_categorizacao": 86.9,
        },
        {
            "id_interno": "ZNI003",
            "fornecedor": "Zeinimport",
            "titulo": "Webcam Logitech C920 HD",
            "preco": 399.00,
            "categoria_shopee": "Informática > Periféricos",
            "score_categorizacao": 88.1,
        },
    ]


@st.cache_data
def get_oportunidades_demo():
    """Retorna oportunidades de demonstração"""
    return [
        {
            "titulo": "Smartphone Samsung Galaxy A54",
            "fornecedor": "Emilar",
            "preco_fornecedor": 1299.00,
            "preco_marketplace": 1899.00,
            "margem": 31.6,
            "lucro": 600.00,
        },
        {
            "titulo": "Fone JBL Tune 510BT",
            "fornecedor": "Clink",
            "preco_fornecedor": 189.00,
            "preco_marketplace": 299.00,
            "margem": 36.8,
            "lucro": 110.00,
        },
        {
            "titulo": "Notebook Dell i5",
            "fornecedor": "Emilar",
            "preco_fornecedor": 2899.00,
            "preco_marketplace": 3499.00,
            "margem": 17.1,
            "lucro": 600.00,
        },
        {
            "titulo": 'Monitor LG 24"',
            "fornecedor": "Zeinimport",
            "preco_fornecedor": 899.00,
            "preco_marketplace": 1199.00,
            "margem": 25.0,
            "lucro": 300.00,
        },
    ]


@st.cache_data
def get_alertas_demo():
    """Retorna alertas de demonstração"""
    return [
        {
            "id": "ALT001",
            "tipo": "oportunidade_preco",
            "prioridade": "alta",
            "titulo": "💰 Preço pode aumentar 15%",
            "mensagem": "Seu preço está 15% abaixo do mercado. Margem pode subir de 20% para 32%.",
            "produto": "Smartphone Samsung A54",
            "lido": False,
        },
        {
            "id": "ALT002",
            "tipo": "margem_baixa",
            "prioridade": "media",
            "titulo": "⚠️ Margem baixa no Fone JBL",
            "mensagem": "Margem atual de 12% está abaixo do mínimo recomendado de 15%.",
            "produto": "Fone JBL Tune 510BT",
            "lido": False,
        },
        {
            "id": "ALT003",
            "tipo": "risco_preco_alto",
            "prioridade": "alta",
            "titulo": "🔴 Preço muito acima da média",
            "mensagem": "Preço 25% acima da média do mercado. Risco de perder vendas.",
            "produto": "Notebook Dell i5",
            "lido": True,
        },
    ]


@st.cache_data
def get_estatisticas_demo():
    """Retorna estatísticas de demonstração"""
    return {
        "produtos": {
            "total": 42,
            "categorizados": 38,
            "por_fornecedor": {"Emilar": 15, "Clink": 12, "Zeinimport": 15},
        },
        "margem_media": 24.5,
        "oportunidades": 8,
        "alertas_pendentes": 2,
    }


@st.cache_data
def get_precos_mercado_demo():
    """Retorna preços de mercado de demonstração"""
    return {
        "titulo": "Smartphone Samsung Galaxy A54 128GB",
        "preco_minimo": 1249.00,
        "preco_maximo": 1899.00,
        "preco_medio": 1549.00,
        "numero_concorrentes": 12,
        "precos": [
            {"vendedor": "Magazine Luiza", "preco": 1899.00, "avaliacao": 4.8},
            {"vendedor": "Casas Bahia", "preco": 1799.00, "avaliacao": 4.6},
            {"vendedor": "Amazon", "preco": 1699.00, "avaliacao": 4.9},
            {"vendedor": "Mercado Livre", "preco": 1599.00, "avaliacao": 4.7},
            {"vendedor": "Clink (Você)", "preco": 1249.00, "avaliacao": 4.5},
        ],
    }


# ==================== ESTILO ====================

st.markdown(
    """
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 1rem;
    }
    .demo-banner {
        background: linear-gradient(90deg, #ff6b6b, #feca57);
        padding: 1rem;
        border-radius: 10px;
        text-align: center;
        color: white;
        font-weight: bold;
        margin-bottom: 1rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .opportunity-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 1rem;
        border-radius: 10px;
        margin-bottom: 0.5rem;
    }
    .alert-critical {
        background-color: #ffcccc;
        padding: 0.8rem;
        border-radius: 5px;
        border-left: 4px solid #ff0000;
    }
    .alert-high {
        background-color: #ffe6cc;
        padding: 0.8rem;
        border-radius: 5px;
        border-left: 4px solid #ff9900;
    }
    .alert-medium {
        background-color: #ffffcc;
        padding: 0.8rem;
        border-radius: 5px;
        border-left: 4px solid #ffcc00;
    }
</style>
""",
    unsafe_allow_html=True,
)

# ==================== SIDEBAR ====================

st.sidebar.title("📊 Radar Tonachina")
st.sidebar.markdown(
    '<div style="background: linear-gradient(90deg, #ff6b6b, #feca57); padding: 0.5rem; border-radius: 5px; text-align: center; color: white; font-size: 0.8rem;">🎮 MODO DEMONSTRAÇÃO</div>',
    unsafe_allow_html=True,
)
st.sidebar.markdown("---")

# Menu de navegação
page = st.sidebar.radio(
    "Navegação",
    ["🏠 Dashboard", "📦 Produtos", "💰 Oportunidades", "🚨 Alertas", "📈 Análise de Preços"],
)

st.sidebar.markdown("---")
st.sidebar.info("""
**Dados de Demonstração**

Este dashboard está rodando com dados simulados para demonstração.

Em produção, conecte com sua API local ou deployada.
""")

st.sidebar.markdown("---")
st.sidebar.caption(f"Última atualização: {datetime.now().strftime('%H:%M:%S')}")

# ==================== PÁGINAS ====================

if page == "🏠 Dashboard":
    st.markdown(
        '<div class="main-header">🏠 Dashboard - Radar Tonachina</div>', unsafe_allow_html=True
    )
    st.markdown(
        '<div class="demo-banner">🎮 MODO DEMONSTRAÇÃO - Dados simulados para apresentação</div>',
        unsafe_allow_html=True,
    )

    stats = get_estatisticas_demo()

    # Métricas principais
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("📦 Produtos", stats["produtos"]["total"])
    with col2:
        st.metric("🏷️ Categorizados", f"{stats['produtos']['categorizados']}")
    with col3:
        st.metric("💰 Oportunidades", stats["oportunidades"])
    with col4:
        st.metric("📊 Margem Média", f"{stats['margem_media']}%")

    st.markdown("---")

    # Gráficos
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("📊 Produtos por Fornecedor")
        fornecedores = stats["produtos"]["por_fornecedor"]
        fig = px.pie(
            values=list(fornecedores.values()),
            names=list(fornecedores.keys()),
            title="Distribuição",
            color_discrete_sequence=px.colors.sequential.Blues,
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("💰 Top Oportunidades")
        oportunidades = get_oportunidades_demo()[:3]
        for i, opp in enumerate(oportunidades, 1):
            st.markdown(
                f"""
            <div class="opportunity-card">
                <b>#{i} {opp['titulo'][:30]}...</b><br>
                💵 Lucro: R${opp['lucro']:.0f} | 📈 Margem: {opp['margem']:.1f}%
            </div>
            """,
                unsafe_allow_html=True,
            )

    st.markdown("---")

    # Alertas recentes
    st.subheader("🚨 Alertas Recentes")
    alertas = [a for a in get_alertas_demo() if not a["lido"]]
    if alertas:
        for alerta in alertas[:3]:
            if alerta["prioridade"] == "alta":
                css_class = "alert-high"
                emoji = "🟠"
            elif alerta["prioridade"] == "critica":
                css_class = "alert-critical"
                emoji = "🔴"
            else:
                css_class = "alert-medium"
                emoji = "🟡"

            st.markdown(
                f"""
            <div class="{css_class}">
                <b>{emoji} {alerta['titulo']}</b><br>
                <small>{alerta['mensagem'][:80]}...</small>
            </div>
            """,
                unsafe_allow_html=True,
            )
    else:
        st.success("✅ Sem alertas pendentes!")


elif page == "📦 Produtos":
    st.markdown('<div class="main-header">📦 Produtos Consolidados</div>', unsafe_allow_html=True)
    st.markdown('<div class="demo-banner">🎮 Dados de demonstração</div>', unsafe_allow_html=True)

    # Filtros
    col1, col2, col3 = st.columns(3)
    with col1:
        filtro_fornecedor = st.selectbox("Fornecedor", ["Todos", "Emilar", "Clink", "Zeinimport"])
    with col2:
        filtro_categoria = st.selectbox(
            "Categoria", ["Todas", "Celulares", "Eletrônicos", "Informática"]
        )
    with col3:
        busca = st.text_input("🔍 Buscar produto")

    # Busca produtos
    produtos = get_produtos_demo()
    df = pd.DataFrame(produtos)

    # Aplica filtros
    if filtro_fornecedor != "Todos":
        df = df[df["fornecedor"] == filtro_fornecedor]
    if busca:
        df = df[df["titulo"].str.contains(busca, case=False, na=False)]

    st.write(f"**{len(df)} produtos encontrados**")

    # Exibe tabela
    st.dataframe(df, use_container_width=True)

    # Estatísticas
    st.markdown("---")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Preço Médio", f"R${df['preco'].mean():.2f}")
    with col2:
        st.metric("Preço Mínimo", f"R${df['preco'].min():.2f}")
    with col3:
        st.metric("Preço Máximo", f"R${df['preco'].max():.2f}")


elif page == "💰 Oportunidades":
    st.markdown(
        '<div class="main-header">💰 Oportunidades de Arbitragem</div>', unsafe_allow_html=True
    )
    st.markdown(
        '<div class="demo-banner">🎮 Dados simulados - Matching de produtos</div>',
        unsafe_allow_html=True,
    )

    # Formulário de busca
    st.subheader("🔍 Simular Busca de Oportunidades")

    col1, col2 = st.columns(2)
    with col1:
        titulo_busca = st.text_input("Produto do Marketplace", value="Smartphone Samsung Galaxy")
        preco_mp = st.number_input("Preço no Marketplace", min_value=0.0, value=1899.0, step=50.0)
    with col2:
        margem_min = st.slider(
            "Margem Mínima Desejada", min_value=0.0, max_value=0.5, value=0.20, step=0.05
        )
        st.write(f"Margem mínima: **{margem_min*100:.0f}%**")

    if st.button("🚀 Buscar Matches", type="primary"):
        with st.spinner("Analisando oportunidades..."):
            oportunidades = get_oportunidades_demo()

            st.success(f"🎯 {len(oportunidades)} oportunidades encontradas!")

            for i, opp in enumerate(oportunidades, 1):
                if opp["margem"] >= margem_min * 100:
                    lucro = opp["lucro"]

                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.markdown(
                            f"""
                        <div class="opportunity-card">
                            <b>#{i} {opp['titulo']}</b><br>
                            🏭 Fornecedor: <b>{opp['fornecedor']}</b> | 
                            💵 Fornecedor: R${opp['preco_fornecedor']:.2f} | 
                            🏪 Marketplace: R${opp['preco_marketplace']:.2f}
                        </div>
                        """,
                            unsafe_allow_html=True,
                        )
                    with col2:
                        st.metric("Margem", f"{opp['margem']:.1f}%")
                        st.metric("Lucro", f"R${lucro:.0f}")


elif page == "🚨 Alertas":
    st.markdown('<div class="main-header">🚨 Alertas do Sistema</div>', unsafe_allow_html=True)
    st.markdown('<div class="demo-banner">🎮 Dados de demonstração</div>', unsafe_allow_html=True)

    # Filtros
    col1, col2 = st.columns(2)
    with col1:
        filtro_prioridade = st.selectbox("Prioridade", ["Todas", "alta", "media", "baixa"])
    with col2:
        filtro_lido = st.selectbox("Status", ["Todos", "Não lidos", "Lidos"])

    # Busca alertas
    alertas = get_alertas_demo()

    if filtro_prioridade != "Todas":
        alertas = [a for a in alertas if a["prioridade"] == filtro_prioridade]
    if filtro_lido == "Não lidos":
        alertas = [a for a in alertas if not a["lido"]]
    elif filtro_lido == "Lidos":
        alertas = [a for a in alertas if a["lido"]]

    st.write(f"**{len(alertas)} alertas encontrados**")

    for alerta in alertas:
        if alerta["prioridade"] == "alta":
            color = "#ff9900"
            emoji = "🟠"
        elif alerta["prioridade"] == "critica":
            color = "#ff0000"
            emoji = "🔴"
        else:
            color = "#ffcc00"
            emoji = "🟡"

        with st.container():
            col1, col2 = st.columns([6, 2])
            with col1:
                st.markdown(
                    f"""
                <div style="border-left: 4px solid {color}; padding-left: 10px; margin-bottom: 10px;">
                    <b>{emoji} {alerta['titulo']}</b><br>
                    {alerta['mensagem']}<br>
                    <small>Produto: {alerta['produto']}</small>
                </div>
                """,
                    unsafe_allow_html=True,
                )
            with col2:
                st.write(f"**{alerta['prioridade'].upper()}**")
                if not alerta["lido"]:
                    if st.button("✅ Marcar lido", key=f"lido_{alerta['id']}"):
                        st.success("Marcado!")
                else:
                    st.write("✓ Lido")


elif page == "📈 Análise de Preços":
    st.markdown(
        '<div class="main-header">📈 Análise de Preços de Mercado</div>', unsafe_allow_html=True
    )
    st.markdown(
        '<div class="demo-banner">🎮 Dados simulados de concorrentes</div>', unsafe_allow_html=True
    )

    st.subheader("Simular Análise de Preço")

    produto_analise = st.selectbox(
        "Selecione um produto",
        [
            "Smartphone Samsung Galaxy A54",
            "Fone JBL Tune 510BT",
            "Notebook Dell i5",
            'Monitor LG 24"',
        ],
    )

    meu_preco = st.number_input("Seu preço atual", min_value=0.0, value=1249.0, step=50.0)
    meu_custo = st.number_input("Seu custo", min_value=0.0, value=1000.0, step=50.0)

    if st.button("📊 Analisar Preço", type="primary"):
        dados_mercado = get_precos_mercado_demo()

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Preço Mínimo Mercado", f"R${dados_mercado['preco_minimo']:.2f}")
        with col2:
            st.metric("Preço Médio Mercado", f"R${dados_mercado['preco_medio']:.2f}")
        with col3:
            st.metric("Preço Máximo Mercado", f"R${dados_mercado['preco_maximo']:.2f}")

        st.markdown("---")

        # Posição relativa
        if meu_preco < dados_mercado["preco_medio"]:
            diferenca = (
                (dados_mercado["preco_medio"] - meu_preco) / dados_mercado["preco_medio"]
            ) * 100
            st.success(
                f"✅ Seu preço está **{diferenca:.1f}% abaixo da média** - Posição competitiva!"
            )
        elif meu_preco > dados_mercado["preco_maximo"]:
            st.error("🔴 Seu preço está **acima do máximo** do mercado!")
        else:
            st.info("ℹ️ Seu preço está **na faixa do mercado**")

        # Tabela de concorrentes
        st.subheader("💰 Preços dos Concorrentes")
        df_precos = pd.DataFrame(dados_mercado["precos"])
        st.dataframe(df_precos, use_container_width=True)

        # Gráfico
        fig = go.Figure()

        for _, row in df_precos.iterrows():
            color = "#ff6b6b" if row["vendedor"] == "Clink (Você)" else "#4ecdc4"
            fig.add_trace(
                go.Bar(
                    x=[row["vendedor"]],
                    y=[row["preco"]],
                    name=row["vendedor"],
                    marker_color=color,
                    text=f"R${row['preco']:.0f}",
                    textposition="auto",
                )
            )

        fig.update_layout(title="Comparação de Preços", yaxis_title="Preço (R$)", showlegend=False)

        st.plotly_chart(fig, use_container_width=True)

        # Sugestão
        margem_atual = ((meu_preco - meu_custo) / meu_preco) * 100
        preco_sugerido = dados_mercado["preco_medio"] * 0.98
        margem_sugerida = ((preco_sugerido - meu_custo) / preco_sugerido) * 100

        st.markdown("---")
        st.subheader("💡 Sugestão de Preço")

        col1, col2 = st.columns(2)
        with col1:
            st.metric("Preço Sugerido", f"R${preco_sugerido:.2f}")
        with col2:
            st.metric(
                "Margem Estimada",
                f"{margem_sugerida:.1f}%",
                f"{margem_sugerida - margem_atual:+.1f}%",
            )

# ==================== FOOTER ====================

st.sidebar.markdown("---")
st.sidebar.caption("Radar Tonachina v1.0 - Demo")
st.sidebar.caption(f"🕐 {datetime.now().strftime('%d/%m/%Y %H:%M')}")
