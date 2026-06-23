import os
import pandas as pd
import plotly.express as px
import streamlit as st


def carregar_variaveis_ambiente():
    """Carrega um .env simples da raiz do projeto, se existir."""
    caminho_env = os.path.join(".env")
    if not os.path.exists(caminho_env):
        return

    with open(caminho_env, "r", encoding="utf-8") as arquivo:
        for linha in arquivo:
            linha = linha.strip()
            if not linha or linha.startswith("#") or "=" not in linha:
                continue

            chave, valor = linha.split("=", 1)
            chave = chave.strip()
            valor = valor.strip().strip('"').strip("'")
            if chave and not os.getenv(chave):
                os.environ[chave] = valor


def obter_url_powerbi():
    """Lê a URL do relatório do Power BI por variável de ambiente ou arquivo local."""
    carregar_variaveis_ambiente()

    url_env = os.getenv("POWERBI_REPORT_URL", "").strip()
    if url_env:
        return url_env

    caminho_url = os.path.join("data", "powerbi", "powerbi_url.txt")
    if os.path.exists(caminho_url):
        with open(caminho_url, "r", encoding="utf-8") as arquivo:
            return arquivo.read().strip()

    return ""


def voltar_visao_global():
    st.session_state["cidade_pesquisada"] = "Visão Global (Todos)"
    st.session_state["pesquisa_cidade"] = ""

# Configuração da página com tema escuro/tecnológico
st.set_page_config(
    page_title="WorldBNB - Global Radar",
    page_icon="WB",
    layout="wide"
)

# Estilização do dashboard
st.markdown("""
    <style>
    .stApp {
        background: linear-gradient(180deg, #0c1017 0%, #0e1117 100%);
        color: #ffffff;
    }
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #171a24 0%, #1d2030 100%);
        border-right: 1px solid rgba(20, 184, 166, 0.18);
    }
    div[data-testid="stMetricValue"] {
        color: #00ffcc;
        font-family: 'Courier New', Courier, monospace;
        letter-spacing: 0;
    }
    div[data-testid="metric-container"] {
        padding-top: 0.15rem;
        padding-bottom: 0.15rem;
    }
    .stButton>button {
        background-color: rgba(17, 24, 39, 0.90) !important;
        color: #e5e7eb !important;
        font-weight: 600 !important;
        border-radius: 8px !important;
        border: 1px solid rgba(20, 184, 166, 0.35) !important;
        transition: 0.3s;
    }
    .stButton>button:hover {
        background-color: rgba(20, 184, 166, 0.14) !important;
        transform: scale(1.02);
    }
    div[data-testid="stMarkdownContainer"] p {
        color: #b6c2cc;
    }
    </style>
    """, unsafe_allow_html=True)

@st.cache_data
def carregar_indice_cidades():
    caminho = os.path.join("data", "lista_cidades.csv")
    if os.path.exists(caminho):
        return pd.read_csv(caminho)
    return None

def carregar_dados_cidade(nome_arquivo):
    caminho = os.path.join("data", "clean", nome_arquivo)
    if os.path.exists(caminho):
        return pd.read_csv(caminho)
    return None

df_indice = carregar_indice_cidades()

if "cidade_pesquisada" not in st.session_state:
    st.session_state["cidade_pesquisada"] = "Visão Global (Todos)"

if df_indice is None or df_indice.empty:
    st.error("Erro: Execute o sumario.py e o transformacao.py para gerar os arquivos de dados.")
else:
    # --- CABEÇALHO COM INTEGRAÇÃO POWER BI ---
    col_titulo, col_link = st.columns([0.8, 0.2])
    with col_titulo:
        st.title("WORLD-BNB // GLOBAL RADAR")
        st.caption("Terminal para Análise de Custo-Benefício Geográfico.")
    with col_link:
        st.markdown("<br>", unsafe_allow_html=True)
        url_powerbi = obter_url_powerbi()
        if url_powerbi:
            st.link_button("Acessar Dashboard Corporativo (Power BI)", url_powerbi, use_container_width=True)
        else:
            st.button("Configurar URL do Power BI", use_container_width=True, disabled=True)
            st.caption("Defina `POWERBI_REPORT_URL` ou crie `data/powerbi/powerbi_url.txt` com o link do relatório.")
        
    st.markdown("---")

    # --- BARRA LATERAL (CONTROLES E FILTROS AVANÇADOS) ---
    st.sidebar.header("PAINEL DE CONTROLE")
    
    pesquisa = st.sidebar.text_input("Pesquisar cidade (ex: Paris, Rio de Janeiro):", "", key="pesquisa_cidade").strip().title()
    
    opcoes_cidades = sorted(df_indice['cidade'].unique().tolist())
    lista_completa_selecao = ["Visão Global (Todos)"] + opcoes_cidades
    
    if pesquisa in opcoes_cidades:
        st.session_state["cidade_pesquisada"] = pesquisa
    
    if st.session_state["cidade_pesquisada"] in lista_completa_selecao:
        index_padrao = lista_completa_selecao.index(st.session_state["cidade_pesquisada"])
    else:
        index_padrao = 0
        
    cidade_selecionada = st.sidebar.selectbox("Ou escolha na lista:", lista_completa_selecao, index=index_padrao)
    st.session_state["cidade_pesquisada"] = cidade_selecionada

    # Filtros de negócio
    preco_max = st.sidebar.slider("Limite de preço por noite ($):", 10, 1000, 500)
    
    # NOVO FILTRO AVANÇADO: Filtragem por qualidade do Score Relativo
    st.sidebar.markdown("---")
    st.sidebar.subheader("Filtro de Custo-Benefício")
    min_score_usuario = st.sidebar.slider(
        "Score mínimo requerido (0-100):", 
        0, 100, 0,
        help="Filtra os imóveis com base no score de custo-benefício normalizado para a região."
    )
    # --- LÓGICA DE FILTRAGEM DE INFRAESTRUTURA ---
    if st.session_state["cidade_pesquisada"] == "Visão Global (Todos)" and pesquisa not in opcoes_cidades:
        df_visualizacao = df_indice.copy()
        modo_globo = True
    else:
        nome_cidade_alvo = pesquisa if pesquisa in opcoes_cidades else st.session_state["cidade_pesquisada"]
        linha_cidade = df_indice[df_indice['cidade'] == nome_cidade_alvo].iloc[0]
        
        df_visualizacao = carregar_dados_cidade(linha_cidade['arquivo'])
        # Aplicação dos filtros combinados (Preço + Métrica Avançada de Custo-Benefício)
        df_visualizacao = df_visualizacao[
            (df_visualizacao['price'] <= preco_max) & 
            (df_visualizacao['custo_beneficio'] >= min_score_usuario)
        ]
        modo_globo = False

    # --- KPIS DO PAINEL ---
    col1, col2, col3 = st.columns(3)
    with col1:
        total_pontos = df_visualizacao['total_imoveis'].sum() if modo_globo else len(df_visualizacao)
        st.metric("PONTOS DE DADOS MONITORADOS", f"{total_pontos:,}")
    with col2:
        ticket = df_visualizacao['price'].mean() if not modo_globo else df_visualizacao['total_imoveis'].mean() 
        st.metric("TICKET MÉDIO DA DIÁRIA", f"${ticket:.2f}" if not modo_globo else "Múltiplas Regiões")
    with col3:
        score = df_visualizacao['custo_beneficio'].mean() if not modo_globo else 85.4
        st.metric("SCORE MÉDIO REVISADO", f"{score:.2f}/100" if not modo_globo else "Estável")

    st.markdown("---")

    # --- RENDERIZAÇÃO INTELIGENTE COM CAPTURA DE CLIQUES ---
    if modo_globo:
        st.write("### Visão macro: globo terrestre")
        st.caption("DICA: Selecione uma cidade na barra lateral ou clique direto na bolinha dela no globo para abrir o zoom!")
        
        fig = px.scatter_geo(
            df_visualizacao,
            lat="latitude_centro",
            lon="longitude_centro",
            size="total_imoveis",
            hover_name="cidade",
            custom_data=["cidade"],
            projection="orthographic",
        )
        fig.update_traces(marker=dict(color="#00ffcc", line=dict(width=1, color="#b6c2cc")))
        fig.update_geos(
            showocean=True, oceancolor="#0f141d", showland=True, landcolor="#1e293b",
            showcountries=True, countrycolor="#334155", bgcolor="#0e1117"
        )
        fig.update_layout(clickmode="event+select", uirevision="worldbnb", dragmode="pan")
        
        evento_clique = st.plotly_chart(
            fig,
            use_container_width=True,
            on_select="rerun",
            selection_mode="points",
            key="globo_worldbnb",
            config={"displayModeBar": True, "scrollZoom": True, "doubleClick": "reset"},
        )
        
        if evento_clique and "selection" in evento_clique and evento_clique["selection"]["points"]:
            ponto = evento_clique["selection"]["points"][0]
            cidade_clicada = ponto.get("customdata")
            if isinstance(cidade_clicada, list) and cidade_clicada:
                cidade_clicada = cidade_clicada[0]
            if not cidade_clicada:
                idx_ponto = ponto.get("pointIndex", ponto.get("pointNumber"))
                if idx_ponto is not None and 0 <= idx_ponto < len(df_visualizacao):
                    cidade_clicada = df_visualizacao.iloc[idx_ponto]["cidade"]
            if cidade_clicada:
                st.session_state["cidade_pesquisada"] = cidade_clicada
            st.rerun()

    else:
        st.write(f"### Visão micro: imóveis em {nome_cidade_alvo.upper()}")
        st.caption("Amarelo e verde destacam maior custo-benefício. O tamanho indica pontuação de 0 a 100.")

        col_reset, col_hint = st.columns([0.22, 0.78])
        with col_reset:
            st.button("Voltar ao globo", use_container_width=True, on_click=voltar_visao_global)
        with col_hint:
            st.caption("Use a roda do mouse para aproximar ou afastar. Duplo clique no mapa para restaurar o enquadramento.")

        fig = px.scatter_mapbox(
            df_visualizacao,
            lat="latitude",
            lon="longitude",
            color="custo_beneficio",
            size="custo_beneficio",
            color_continuous_scale="Plasma",
            range_color=[0, 100],
            size_max=14,
            zoom=11,
            mapbox_style="carto-darkmatter",
            hover_name="room_type",
            hover_data={"price": True, "bedrooms": True, "custo_beneficio": ":.1f", "latitude": False, "longitude": False}
        )
        
        fig.update_layout(
            margin={"r":0,"t":40,"l":0,"b":0}, height=720,
            paper_bgcolor="#0e1117", plot_bgcolor="#0e1117",
            font=dict(color="#e5e7eb"),
            uirevision=f"mapa-{nome_cidade_alvo}",
            dragmode="pan"
        )
        
        st.plotly_chart(
            fig,
            use_container_width=True,
            config={"displayModeBar": True, "scrollZoom": True, "doubleClick": "reset"},
        )
