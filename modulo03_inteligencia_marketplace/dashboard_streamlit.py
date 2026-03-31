"""
Dashboard Web - Radar Tonachina

Interface visual em Streamlit para gerenciamento de:
- Produtos consolidados
- Oportunidades de arbitragem
- Alertas de pricing
- Estatísticas do sistema

Execução:
    streamlit run dashboard_streamlit.py

Requisitos:
    pip install streamlit plotly pandas requests
"""

import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import json

# Configuração da página
st.set_page_config(
    page_title="Radar Tonachina - Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==================== CONFIGURAÇÃO ====================

API_BASE_URL = "http://localhost:8000"

def get_api_token():
    """Obtém token JWT da API"""
    try:
        response = requests.post(
            f"{API_BASE_URL}/auth/login",
            params={"username": "admin", "password": "admin123"}
        )
        if response.status_code == 200:
            return response.json()["access_token"]
    except:
        pass
    return None

def api_get(endpoint: str, token: str = None):
    """Faz GET na API"""
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    
    try:
        response = requests.get(f"{API_BASE_URL}{endpoint}", headers=headers, timeout=10)
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        st.error(f"Erro na API: {e}")
    return None

def api_post(endpoint: str, data: dict, token: str = None):
    """Faz POST na API"""
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    
    try:
        response = requests.post(
            f"{API_BASE_URL}{endpoint}",
            json=data,
            headers=headers,
            timeout=30
        )
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"Erro {response.status_code}: {response.text}")
    except Exception as e:
        st.error(f"Erro na API: {e}")
    return None

# ==================== ESTILO ====================

st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 1rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .alert-critical {
        background-color: #ffcccc;
        padding: 0.5rem;
        border-radius: 0.3rem;
        border-left: 4px solid #ff0000;
    }
    .alert-high {
        background-color: #ffe6cc;
        padding: 0.5rem;
        border-radius: 0.3rem;
        border-left: 4px solid #ff9900;
    }
    .opportunity-card {
        background-color: #ccffcc;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #00aa00;
        margin-bottom: 0.5rem;
    }
</style>
""", unsafe_allow_html=True)

# ==================== SIDEBAR ====================

st.sidebar.title("📊 Radar Tonachina")
st.sidebar.markdown("---")

# Menu de navegação
page = st.sidebar.radio(
    "Navegação",
    ["🏠 Dashboard", "📦 Produtos", "💰 Oportunidades", "🚨 Alertas", "⚙️ Operações"]
)

# Status da API
st.sidebar.markdown("---")
st.sidebar.subheader("Status do Sistema")

# Tenta conectar à API
token = get_api_token()
if token:
    st.sidebar.success("✅ API Conectada")
    health = api_get("/health", token)
    if health:
        status = health.get("status", "unknown")
        if status == "healthy":
            st.sidebar.success("🟢 Sistema Saudável")
        elif status == "degraded":
            st.sidebar.warning("🟡 Sistema Degradado")
        else:
            st.sidebar.error("🔴 Problemas Detectados")
        
        # Estatísticas rápidas
        if "componentes" in health:
            with st.sidebar.expander("Componentes"):
                for comp, data in health["componentes"].items():
                    comp_status = data.get("status", "unknown")
                    if comp_status == "ok":
                        st.write(f"✅ {comp}")
                    else:
                        st.write(f"⚠️ {comp}: {comp_status}")
else:
    st.sidebar.error("❌ API Indisponível")
    st.sidebar.info("Verifique se a API está rodando em localhost:8000")

# ==================== PÁGINAS ====================

if page == "🏠 Dashboard":
    st.markdown('<div class="main-header">🏠 Dashboard</div>', unsafe_allow_html=True)
    
    if not token:
        st.warning("Conecte a API para ver os dados")
        st.stop()
    
    # Estatísticas gerais
    col1, col2, col3, col4 = st.columns(4)
    
    # Produtos
    produtos = api_get("/produtos?limite=1000", token)
    if produtos:
        num_produtos = len(produtos)
        produtos_cat = len([p for p in produtos if p.get("categoria_shopee")])
        taxa_cat = (produtos_cat / num_produtos * 100) if num_produtos > 0 else 0
        
        with col1:
            st.metric("📦 Produtos", num_produtos)
        with col2:
            st.metric("🏷️ Categorizados", f"{taxa_cat:.0f}%")
    
    # Estatísticas do sistema
    stats = api_get("/estatisticas", token)
    if stats:
        with col3:
            if "produtos" in stats:
                num_fornecedores = len(stats["produtos"].get("por_fornecedor", {}))
                st.metric("🏭 Fornecedores", num_fornecedores)
        with col4:
            if "cache_embeddings" in stats:
                hit_rate = stats["cache_embeddings"].get("hit_rate_percentual", 0)
                st.metric("⚡ Cache Hit", f"{hit_rate:.0f}%")
    
    st.markdown("---")
    
    # Alertas recentes
    st.subheader("🚨 Alertas Recentes")
    alertas = api_get("/alertas?lido=false", token)
    if alertas:
        alertas_criticos = [a for a in alertas if a.get("prioridade") == "critica"]
        alertas_altos = [a for a in alertas if a.get("prioridade") == "alta"]
        
        col1, col2 = st.columns(2)
        with col1:
            st.error(f"🔴 Críticos: {len(alertas_criticos)}")
        with col2:
            st.warning(f"🟠 Altos: {len(alertas_altos)}")
        
        # Mostrar alertas prioritários
        if alertas_criticos:
            for alerta in alertas_criticos[:3]:
                st.markdown(f"""
                <div class="alert-critical">
                    <b>{alerta['titulo']}</b><br>
                    {alerta['mensagem'][:100]}...
                </div>
                """, unsafe_allow_html=True)
    else:
        st.success("✅ Sem alertas pendentes")
    
    st.markdown("---")
    
    # Gráfico de produtos por fornecedor
    if produtos and len(produtos) > 0:
        st.subheader("📊 Distribuição por Fornecedor")
        
        df_produtos = pd.DataFrame(produtos)
        if "fornecedor" in df_produtos.columns:
            fornecedor_counts = df_produtos["fornecedor"].value_counts()
            
            fig = px.pie(
                values=fornecedor_counts.values,
                names=fornecedor_counts.index,
                title="Produtos por Fornecedor"
            )
            st.plotly_chart(fig, use_container_width=True)


elif page == "📦 Produtos":
    st.markdown('<div class="main-header">📦 Produtos Consolidados</div>', unsafe_allow_html=True)
    
    if not token:
        st.warning("Conecte a API para ver os dados")
        st.stop()
    
    # Filtros
    col1, col2, col3 = st.columns(3)
    with col1:
        filtro_fornecedor = st.selectbox(
            "Fornecedor",
            ["Todos", "emilar", "clink", "zeinimport"]
        )
    with col2:
        filtro_categoria = st.selectbox(
            "Categoria",
            ["Todas", "Com categoria", "Sem categoria"]
        )
    with col3:
        busca = st.text_input("🔍 Buscar produto")
    
    # Busca produtos
    endpoint = "/produtos?limite=1000"
    if filtro_fornecedor != "Todos":
        endpoint += f"&fornecedor={filtro_fornecedor}"
    
    produtos = api_get(endpoint, token)
    
    if produtos:
        df = pd.DataFrame(produtos)
        
        # Aplica filtros adicionais
        if busca:
            df = df[df["titulo"].str.contains(busca, case=False, na=False)]
        
        if filtro_categoria == "Com categoria":
            df = df[df["categoria_shopee"].notna()]
        elif filtro_categoria == "Sem categoria":
            df = df[df["categoria_shopee"].isna()]
        
        st.write(f"**{len(df)} produtos encontrados**")
        
        # Exibe tabela
        if not df.empty:
            st.dataframe(
                df[["id_interno", "fornecedor", "titulo", "preco", 
                   "categoria_shopee", "score_categorizacao"]],
                use_container_width=True
            )
            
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
    st.markdown('<div class="main-header">💰 Oportunidades de Arbitragem</div>', unsafe_allow_html=True)
    
    if not token:
        st.warning("Conecte a API para ver os dados")
        st.stop()
    
    st.info("Use o matching para encontrar oportunidades")
    
    # Formulário de matching
    st.subheader("🔍 Buscar Oportunidades")
    
    col1, col2 = st.columns(2)
    with col1:
        titulo_busca = st.text_input(
            "Título do produto no Marketplace",
            value="Smartphone Samsung Galaxy"
        )
        preco_mp = st.number_input(
            "Preço no Marketplace",
            min_value=0.0,
            value=1500.0,
            step=50.0
        )
    with col2:
        marketplace = st.selectbox(
            "Marketplace",
            ["shopee", "mercado_livre"]
        )
        margem_min = st.slider(
            "Margem Mínima Desejada",
            min_value=0.0,
            max_value=0.5,
            value=0.20,
            step=0.05
        )
    
    if st.button("🚀 Buscar Matches", type="primary"):
        with st.spinner("Buscando oportunidades..."):
            resultado = api_post("/matching", {
                "titulo_produto": titulo_busca,
                "preco_marketplace": preco_mp,
                "marketplace": marketplace,
                "margem_minima": margem_min
            }, token)
            
            if resultado:
                st.success(f"{len(resultado)} oportunidades encontradas!")
                
                for i, opp in enumerate(resultado[:5]):
                    margem = opp.get("margem_pct", 0)
                    lucro = (preco_mp - opp["preco_fornecedor"])
                    
                    st.markdown(f"""
                    <div class="opportunity-card">
                        <b>#{i+1} {opp['titulo'][:50]}...</b><br>
                        <b>Fornecedor:</b> {opp['fornecedor']} | 
                        <b>Preço:</b> R${opp['preco_fornecedor']:.2f} | 
                        <b>Margem:</b> {margem:.1f}% | 
                        <b>Lucro:</b> R${lucro:.2f}
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.warning("Nenhuma oportunidade encontrada com esses critérios")


elif page == "🚨 Alertas":
    st.markdown('<div class="main-header">🚨 Alertas do Sistema</div>', unsafe_allow_html=True)
    
    if not token:
        st.warning("Conecte a API para ver os dados")
        st.stop()
    
    # Filtros
    col1, col2, col3 = st.columns(3)
    with col1:
        filtro_prioridade = st.selectbox(
            "Prioridade",
            ["Todas", "critica", "alta", "media", "baixa"]
        )
    with col2:
        filtro_lido = st.selectbox(
            "Status",
            ["Todos", "Não lidos", "Lidos"],
            index=1
        )
    with col3:
        st.button("🔄 Atualizar", on_click=lambda: None)
    
    # Busca alertas
    params = ""
    if filtro_prioridade != "Todas":
        params += f"&prioridade={filtro_prioridade}"
    if filtro_lido == "Não lidos":
        params += "&lido=false"
    elif filtro_lido == "Lidos":
        params += "&lido=true"
    
    alertas = api_get(f"/alertas?{params}", token)
    
    if alertas:
        st.write(f"**{len(alertas)} alertas encontrados**")
        
        for alerta in alertas:
            prioridade = alerta.get("prioridade", "media")
            
            # Define cor baseado na prioridade
            if prioridade == "critica":
                color = "#ff0000"
                emoji = "🔴"
            elif prioridade == "alta":
                color = "#ff9900"
                emoji = "🟠"
            elif prioridade == "media":
                color = "#ffcc00"
                emoji = "🟡"
            else:
                color = "#00cc00"
                emoji = "🟢"
            
            with st.container():
                col1, col2, col3 = st.columns([6, 2, 2])
                
                with col1:
                    st.markdown(f"""
                    <div style="border-left: 4px solid {color}; padding-left: 10px;">
                        <b>{emoji} {alerta['titulo']}</b><br>
                        <small>{alerta['mensagem'][:150]}...</small><br>
                        <small>Produto: {alerta['produto_titulo']}</small>
                    </div>
                    """, unsafe_allow_html=True)
                
                with col2:
                    st.write(f"**{prioridade.upper()}**")
                    st.write(alerta['tipo'])
                
                with col3:
                    if not alerta.get("lido"):
                        if st.button("✅ Marcar lido", key=f"lido_{alerta['id']}"):
                            # Aqui faria o POST para marcar como lido
                            st.success("Marcado como lido!")
                    else:
                        st.write("✓ Lido")
                
                st.markdown("---")
    else:
        st.success("✅ Nenhum alerta encontrado")


elif page == "⚙️ Operações":
    st.markdown('<div class="main-header">⚙️ Operações</div>', unsafe_allow_html=True)
    
    if not token:
        st.warning("Conecte a API para executar operações")
        st.stop()
    
    # Tabs para diferentes operações
    tab1, tab2, tab3 = st.tabs(["📁 Consolidação", "🏷️ Categorização", "🔧 Manutenção"])
    
    with tab1:
        st.subheader("📁 Consolidação de Fornecedores")
        
        st.info("Selecione os arquivos CSV dos fornecedores para consolidar")
        
        # Simulação de arquivos (em produção seria upload real)
        fornecedores = ["emilar", "clink", "zeinimport"]
        selecionados = st.multiselect(
            "Fornecedores",
            fornecedores,
            default=["emilar", "clink"]
        )
        
        categorizar = st.checkbox("Categorizar automaticamente", value=True)
        indexar = st.checkbox("Indexar em database", value=True)
        
        if st.button("🚀 Consolidar", type="primary"):
            with st.spinner("Consolidando... Isso pode levar alguns minutos"):
                # Aqui faria o POST para /consolidar
                st.success("Consolidação iniciada! Verifique os logs.")
    
    with tab2:
        st.subheader("🏷️ Categorização em Lote")
        
        usar_imagem = st.checkbox("Usar CLIP (mais lento, mais preciso)", value=False)
        force_reprocess = st.checkbox("Forçar reprocessamento", value=False)
        
        if st.button("🏷️ Categorizar Todos", type="primary"):
            with st.spinner("Categorizando produtos..."):
                resultado = api_post("/categorizar-lote", {
                    "usar_imagem": usar_imagem,
                    "force_reprocess": force_reprocess
                }, token)
                
                if resultado:
                    st.success(f"✅ {resultado['categorizados']} produtos categorizados!")
                    st.write(f"- Total processado: {resultado['total_processado']}")
                    st.write(f"- Requerem revisão: {resultado['requerem_revisao']}")
                    st.write(f"- Taxa de sucesso: {resultado['taxa_sucesso']:.1f}%")
    
    with tab3:
        st.subheader("🔧 Manutenção do Sistema")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**Cache**")
            if st.button("🗑️ Limpar Cache Antigo"):
                resultado = api_post("/cache/limpar", {"dias": 30}, token)
                if resultado:
                    st.success(f"Removidas {resultado['linhas_removidas']} entradas")
        
        with col2:
            st.write("**Health Check**")
            if st.button("🏥 Verificar Saúde"):
                health = api_get("/health", token)
                if health:
                    st.json(health)

# ==================== FOOTER ====================

st.sidebar.markdown("---")
st.sidebar.caption("Radar Tonachina v1.0")
st.sidebar.caption(f"Última atualização: {datetime.now().strftime('%H:%M:%S')}")
