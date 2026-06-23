import os
import pandas as pd
import glob

def limpar_e_transformar_dados():
    pasta_raw = os.path.join("data", "raw")
    pasta_clean = os.path.join("data", "clean")
    
    if not os.path.exists(pasta_clean):
        os.makedirs(pasta_clean)
        
    arquivos_brutos = glob.glob(os.path.join(pasta_raw, "*.csv.gz"))
    
    if not arquivos_brutos:
        print("Erro: Nenhuma base bruta encontrada em data/raw/. Rode o sumario.py primeiro.")
        return
        
    registros_resumo = []
    
    for i, caminho_arquivo in enumerate(arquivos_brutos, start=1):
        try:
            nome_base = os.path.basename(caminho_arquivo)
            print(f"[{i}/{len(arquivos_brutos)}] Transformando: {nome_base}")
            
            df = pd.read_csv(caminho_arquivo)
            
            # 1. Limpeza de Preço
            df['price'] = df['price'].astype(str).str.replace(r'[\$,]', '', regex=True)
            df['price'] = pd.to_numeric(df['price'], errors='coerce')
            df = df[df['price'] > 0]
            
            # 2. Tratamento de nulos
            df['bedrooms'] = df['bedrooms'].fillna(1)
            df = df.dropna(subset=['review_scores_rating'])
            
            if df.empty:
                continue
                
            # 3. Métrica de Custo-Benefício
            df['preco_por_quarto'] = df['price'] / df['bedrooms']
            score_bruto = (df['review_scores_rating'] / df['preco_por_quarto']) * 100
            
            # Normalização Relativa Avançada (Min-Max para Escala de 0 a 100)
            min_score = score_bruto.min()
            max_score = score_bruto.max()
            
            if max_score != min_score:
                df['custo_beneficio'] = ((score_bruto - min_score) / (max_score - min_score)) * 100
            else:
                df['custo_beneficio'] = 100.0
            
            # Salva a base da cidade com TODOS os seus imóveis individuais preservados
            caminho_saida = os.path.join(pasta_clean, nome_base)
            df.to_csv(caminho_saida, index=False, compression="gzip")
            
            # Alimenta nossa lista mestre (apenas 1 linha por cidade para carregar o menu do Streamlit rápido)
            registros_resumo.append({
                'arquivo': nome_base,
                'cidade': df['cidade'].iloc[0],
                'pais': df['pais'].iloc[0],
                'latitude_centro': df['latitude'].mean(),
                'longitude_centro': df['longitude'].mean(),
                'total_imoveis': len(df)
            })
            
        except Exception as e:
            print(f"Erro no arquivo {caminho_arquivo}: {e}")
            continue
            
    # Salva o arquivo de índice mestre que o app usará para carregar os menus
    df_lista = pd.DataFrame(registros_resumo)
    df_lista.to_csv(os.path.join("data", "lista_cidades.csv"), index=False)
    print("🚀 Fase de Transformação particionada concluída!")

if __name__ == "__main__":
    limpar_e_transformar_dados()