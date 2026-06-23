import os
import time
import re
import urllib.parse
import requests
import pandas as pd
from bs4 import BeautifulSoup

def extrair_links_globais():
    print("Acessando o Inside Airbnb para mapear todas as cidades...")
    url_central = "http://insideairbnb.com/get-the-data/"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    resposta = requests.get(url_central, headers=headers)
    resposta.encoding = 'utf-8'
    
    soup = BeautifulSoup(resposta.text, 'html.parser')
    links = soup.find_all('a', href=re.compile(r'listings\.csv\.gz'))
    
    return [link['href'] for link in links]

def construir_base_global():
    # Criando estrutura de pastas organizada
    pasta_raw = os.path.join("data", "raw")
    if not os.path.exists(pasta_raw):
        os.makedirs(pasta_raw)

    urls = extrair_links_globais()
    print(f"Mapeamento concluído! Encontrados {len(urls)} arquivos de dados pelo mundo.")
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    storage_options = {'User-Agent': headers['User-Agent']}
    
    for i, url in enumerate(urls, start=1):
        try:
            url_limpa = url.strip()
            partes_url = url_limpa.split('/')
            pais = partes_url[3]
            cidade = partes_url[5]
            
            # Nome padronizado para o arquivo (ex: brazil_rio_de_janeiro.csv.gz)
            nome_arquivo = f"{pais}_{cidade}.csv.gz".lower()
            caminho_salvamento = os.path.join(pasta_raw, nome_arquivo)
            
            # Pula se o arquivo bruto já tiver sido baixado para economizar tempo
            if os.path.exists(caminho_salvamento):
                continue
                
            print(f"[{i}/{len(urls)}] Baixando bruto: {cidade.upper()} ({pais.upper()})...")
            
            url_corrigida = urllib.parse.quote(url_limpa, safe=':/?=&#')
            colunas_essenciais = ['latitude', 'longitude', 'price', 'room_type', 'review_scores_rating', 'bedrooms']
            
            df_cidade = pd.read_csv(url_corrigida, usecols=colunas_essenciais, storage_options=storage_options)
            
            df_cidade['cidade'] = cidade.replace('-', ' ').title()
            df_cidade['pais'] = pais.replace('-', ' ').title()
            
            df_cidade.to_csv(caminho_salvamento, index=False, compression="gzip")
            time.sleep(1.2)
            
        except Exception as e:
            print(f"Erro ao processar a URL {url}: {e}")
            continue
    print("🚀 Ingestão de dados brutos concluída!")

if __name__ == "__main__":
    construir_base_global()