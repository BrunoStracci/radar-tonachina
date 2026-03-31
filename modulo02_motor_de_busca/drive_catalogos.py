#!/usr/bin/env python3
"""
Integração Google Drive para download automático de catálogos PDF.

Requisitos:
    pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib

Configuração:
    1. Acesse https://console.cloud.google.com/
    2. Crie um projeto ou use existente
    3. Ative a Google Drive API
    4. Crie credenciais (OAuth 2.0 ou Service Account)
    5. Baixe o JSON de credenciais para: dados/credenciais/google_drive_credentials.json
    6. Para Service Account, compartilhe a pasta do Drive com o email do service account

Uso:
    python drive_catalogos.py --folder-id 1-j2YxPip8k_ICsVuv2XKe2MmVeXgEBuV
    python drive_catalogos.py --auto-process  # Baixa e processa automaticamente
"""

import os
import json
import pickle
import io
from pathlib import Path
from typing import List, Optional, Dict
from dataclasses import dataclass
from datetime import datetime

# Google Drive imports
try:
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaIoBaseDownload
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.oauth2 import service_account
    _DRIVE_OK = True
except ImportError:
    _DRIVE_OK = False
    print("[ERRO] Instale: pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib")

# Importar pipeline PDF
import sys
sys.path.insert(0, str(Path(__file__).parent))
from coletor_pdf_v1 import CatalogoPDFColetor, PDFCacheStore, ROOT_DIR

# Configurações
SCOPES = ['https://www.googleapis.com/auth/drive.readonly']
CREDENTIALS_PATH = ROOT_DIR / "dados" / "credenciais" / "google_drive_credentials.json"
TOKEN_PATH = ROOT_DIR / "dados" / "credenciais" / "token.pickle"
DOWNLOAD_DIR = ROOT_DIR / "dados" / "catalogos_drive"


@dataclass
class CatalogoDrive:
    """Representa um catálogo encontrado no Drive."""
    id: str
    nome: str
    tamanho: int
    modificado: str
    extensao: str
    fornecedor: str = ""
    caminho_local: Optional[Path] = None
    processado: bool = False


class DriveCatalogosManager:
    """Gerencia integração com Google Drive para catálogos."""
    
    def __init__(self, usar_service_account: bool = True):
        self.service = None
        self.usar_service_account = usar_service_account
        self._autenticar()
    
    def _autenticar(self) -> None:
        """Autentica na Google Drive API."""
        if not _DRIVE_OK:
            raise ImportError("Bibliotecas Google não instaladas")
        
        creds = None
        
        # Tentar Service Account primeiro (automação sem intervenção)
        if self.usar_service_account and CREDENTIALS_PATH.exists():
            try:
                creds = service_account.Credentials.from_service_account_file(
                    str(CREDENTIALS_PATH), scopes=SCOPES
                )
                print("[Drive] Autenticado com Service Account (automação total)")
            except Exception as e:
                print(f"[Drive] Service Account falhou: {e}, tentando OAuth...")
                creds = None
        
        # Fallback para OAuth (requer login manual na primeira vez)
        if not creds:
            if TOKEN_PATH.exists():
                with open(TOKEN_PATH, 'rb') as token:
                    creds = pickle.load(token)
            
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                elif CREDENTIALS_PATH.exists():
                    flow = InstalledAppFlow.from_client_secrets_file(
                        str(CREDENTIALS_PATH), SCOPES
                    )
                    creds = flow.run_local_server(port=0)
                    # Salvar token para futuras execuções
                    TOKEN_PATH.parent.mkdir(parents=True, exist_ok=True)
                    with open(TOKEN_PATH, 'wb') as token:
                        pickle.dump(creds, token)
                    print(f"[Drive] Token salvo em: {TOKEN_PATH}")
                else:
                    raise FileNotFoundError(
                        f"Credenciais não encontradas em: {CREDENTIALS_PATH}\n"
                        "Baixe do Google Cloud Console e coloque neste caminho."
                    )
            print("[Drive] Autenticado com OAuth")
        
        self.service = build('drive', 'v3', credentials=creds, cache_discovery=False)
    
    def listar_pdfs(self, folder_id: str, recursivo: bool = True) -> List[CatalogoDrive]:
        """Lista todos os PDFs em uma pasta do Drive, buscando recursivamente em subpastas."""
        catalogos = []
        pastas_processadas = set()
        
        def buscar_na_pasta(pasta_id: str, profundidade: int = 0):
            """Função recursiva para buscar em pastas."""
            if pasta_id in pastas_processadas:
                return
            pastas_processadas.add(pasta_id)
            
            indent = "  " * profundidade
            print(f"[Drive] {indent}Buscando na pasta: {pasta_id[:20]}...")
            
            page_token = None
            # Busca todos os arquivos na pasta (não apenas PDFs, para debug)
            query = f"'{pasta_id}' in parents and trashed=false"
            
            while True:
                try:
                    results = self.service.files().list(
                        q=query,
                        pageSize=100,
                        fields="nextPageToken, files(id, name, mimeType, size, modifiedTime)",
                        pageToken=page_token
                    ).execute()
                    
                    items = results.get('files', [])
                    print(f"[Drive] {indent}  -> {len(items)} itens encontrados")
                    
                    for item in items:
                        mime = item.get('mimeType', '')
                        nome = item['name']
                        
                        # Se for pasta e recursivo estiver ativo, buscar dentro dela
                        if mime == 'application/vnd.google-apps.folder' and recursivo:
                            buscar_na_pasta(item['id'], profundidade + 1)
                        # Se for PDF, adicionar à lista
                        elif mime == 'application/pdf':
                            ext = Path(nome).suffix.lower()
                            fornecedor = self._extrair_fornecedor(nome)
                            
                            catalogo = CatalogoDrive(
                                id=item['id'],
                                nome=nome,
                                tamanho=int(item.get('size', 0)),
                                modificado=item.get('modifiedTime', ''),
                                extensao=ext,
                                fornecedor=fornecedor
                            )
                            catalogos.append(catalogo)
                            print(f"[Drive] {indent}    [OK] PDF: {nome[:50]}...")
                    
                    page_token = results.get('nextPageToken')
                    if not page_token:
                        break
                        
                except Exception as e:
                    print(f"[Drive] {indent}Erro ao buscar: {e}")
                    break
        
        # Iniciar busca recursiva
        buscar_na_pasta(folder_id)
        
        print(f"[Drive] Total: {len(catalogos)} catálogos PDF encontrados")
        return catalogos
    
    def _extrair_fornecedor(self, nome_arquivo: str) -> str:
        """Extrai nome do fornecedor do nome do arquivo."""
        nome = nome_arquivo.replace('.pdf', '').replace('.PDF', '')
        # Padrões comuns: "Fornecedor-Catalogo.pdf", "FORNECEDOR_catalogo_2024.pdf"
        import re
        
        # Tentar extrair primeiro componente antes de hífen ou underline
        match = re.match(r'^([A-Za-z]+)', nome)
        if match:
            return match.group(1).upper()
        
        # Fallback: usar nome do arquivo sem extensão
        return nome[:20].upper()
    
    def baixar_pdf(self, catalogo: CatalogoDrive) -> Path:
        """Baixa um PDF do Drive."""
        DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
        
        # Nome seguro para arquivo local (remove caracteres especiais)
        import unicodedata
        nome_seguro = unicodedata.normalize('NFKD', catalogo.nome)
        nome_seguro = nome_seguro.encode('ascii', 'ignore').decode('ascii')
        nome_seguro = "".join(c for c in nome_seguro if c.isalnum() or c in '-_. ').strip()
        nome_seguro = nome_seguro.replace(' ', '_')
        caminho_local = DOWNLOAD_DIR / nome_seguro
        
        # Verificar se já existe e está atualizado
        if caminho_local.exists():
            tamanho_local = caminho_local.stat().st_size
            if tamanho_local == catalogo.tamanho:
                print(f"[Drive] {catalogo.nome[:50]}... já existe (atualizado)")
                catalogo.caminho_local = caminho_local
                return caminho_local
        
        # Baixar arquivo
        print(f"[Drive] Baixando: {catalogo.nome[:50]}... ({catalogo.tamanho/1024/1024:.1f} MB)...")
        
        request = self.service.files().get_media(fileId=catalogo.id)
        fh = io.FileIO(str(caminho_local), 'wb')
        downloader = MediaIoBaseDownload(fh, request)
        
        done = False
        while done is False:
            status, done = downloader.next_chunk()
            if status:
                print(f"[Drive] {catalogo.nome[:30]}...: {int(status.progress() * 100)}%")
        
        fh.close()
        catalogo.caminho_local = caminho_local
        print(f"[Drive] [OK] Download concluido: {caminho_local.name}")
        
        return caminho_local
    
    def processar_catalogo(self, catalogo: CatalogoDrive, api_key: str = None) -> Path:
        """Processa um catálogo PDF e gera CSV."""
        if not catalogo.caminho_local:
            self.baixar_pdf(catalogo)
        
        if not catalogo.caminho_local.exists():
            raise FileNotFoundError(f"PDF não encontrado: {catalogo.caminho_local}")
        
        print(f"[Pipeline] Processando: {catalogo.fornecedor}...")
        
        # Criar coletor com perfil genérico ou específico
        perfil = self._identificar_perfil(catalogo.fornecedor)
        
        coletor = CatalogoPDFColetor(
            fornecedor=catalogo.fornecedor,
            perfil=perfil,
            api_key=api_key,
            pular_paginas_em_cache=False  # Sempre reprocessar para garantir imagens
        )
        
        # Processar PDF
        produtos = coletor.processar_pdf(catalogo.caminho_local)
        
        # Exportar CSV
        csv_path = coletor.exportar_csv()
        
        catalogo.processado = True
        print(f"[Pipeline] ✓ {len(produtos)} produtos -> {csv_path}")
        
        return csv_path
    
    def _identificar_perfil(self, fornecedor: str) -> str:
        """Identifica o perfil de extração baseado no fornecedor."""
        fornecedor_lower = fornecedor.lower()
        
        # Mapeamento de fornecedores conhecidos para perfis
        perfis_conhecidos = {
            'bmax': 'bmax',
            'clink': 'generico',
            'emilar': 'generico',
            'zein': 'generico',
        }
        
        for key, perfil in perfis_conhecidos.items():
            if key in fornecedor_lower:
                return perfil
        
        return 'generico'
    
    def executar_pipeline_completo(
        self, 
        folder_id: str, 
        api_key: str = None,
        processar_todos: bool = True
    ) -> Dict[str, Path]:
        """
        Pipeline completo: lista, baixa e processa todos os catálogos.
        
        Returns:
            Dict mapeando nome do fornecedor -> caminho do CSV gerado
        """
        resultados = {}
        
        # 1. Listar catálogos
        print(f"\n{'='*60}")
        print("[Pipeline] Etapa 1: Listando catálogos no Drive...")
        print(f"{'='*60}")
        catalogos = self.listar_pdfs(folder_id)
        
        if not catalogos:
            print("[Pipeline] Nenhum catálogo PDF encontrado!")
            return resultados
        
        # 2. Baixar e processar cada um
        print(f"\n{'='*60}")
        print("[Pipeline] Etapa 2: Download e processamento...")
        print(f"{'='*60}")
        
        for i, catalogo in enumerate(catalogos, 1):
            print(f"\n[{i}/{len(catalogos)}] {catalogo.nome}")
            print("-" * 40)
            
            try:
                # Baixar
                self.baixar_pdf(catalogo)
                
                # Processar se solicitado
                if processar_todos:
                    csv_path = self.processar_catalogo(catalogo, api_key)
                    resultados[catalogo.fornecedor] = csv_path
                
            except Exception as e:
                print(f"[ERRO] Falha em {catalogo.nome}: {e}")
                continue
        
        # 3. Resumo
        print(f"\n{'='*60}")
        print("[Pipeline] Resumo Final")
        print(f"{'='*60}")
        print(f"Total de catálogos: {len(catalogos)}")
        print(f"Processados com sucesso: {len(resultados)}")
        
        if resultados:
            print("\nCSVs gerados:")
            for fornecedor, csv_path in resultados.items():
                print(f"  • {fornecedor}: {csv_path}")
        
        return resultados


def main():
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Pipeline automático: Google Drive -> PDF -> CSV"
    )
    parser.add_argument(
        "--folder-id", 
        default="1-j2YxPip8k_ICsVuv2XKe2MmVeXgEBuV",
        help="ID da pasta no Google Drive"
    )
    parser.add_argument(
        "--api-key",
        default=os.environ.get("GOOGLE_API_KEY", ""),
        help="Google API Key para Vision (ou via env GOOGLE_API_KEY)"
    )
    parser.add_argument(
        "--download-only",
        action="store_true",
        help="Apenas baixa os PDFs, não processa"
    )
    parser.add_argument(
        "--oauth",
        action="store_true",
        help="Usar OAuth (interativo) em vez de Service Account"
    )
    
    args = parser.parse_args()
    
    # Verificar dependências
    if not _DRIVE_OK:
        print("[ERRO] Instale as dependências:")
        print("  pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib")
        return 1
    
    # Verificar credenciais
    if not CREDENTIALS_PATH.exists():
        print(f"[ERRO] Credenciais não encontradas em: {CREDENTIALS_PATH}")
        print("\nPara configurar:")
        print("1. Acesse https://console.cloud.google.com/")
        print("2. Crie um projeto e ative a Google Drive API")
        print("3. Crie credenciais (Service Account ou OAuth)")
        print("4. Baixe o JSON e salve em:")
        print(f"   {CREDENTIALS_PATH}")
        print("\nPara Service Account (recomendado para automação):")
        print("  - Compartilhe a pasta do Drive com o email do service account")
        return 1
    
    # Iniciar pipeline
    try:
        manager = DriveCatalogosManager(usar_service_account=not args.oauth)
        
        if args.download_only:
            # Apenas listar e baixar
            catalogos = manager.listar_pdfs(args.folder_id)
            for cat in catalogos:
                manager.baixar_pdf(cat)
            print(f"\n[OK] {len(catalogos)} PDFs baixados para: {DOWNLOAD_DIR}")
        else:
            # Pipeline completo
            resultados = manager.executar_pipeline_completo(
                args.folder_id,
                api_key=args.api_key,
                processar_todos=True
            )
            print(f"\n[OK] Pipeline concluído! {len(resultados)} catálogos processados.")
        
        return 0
        
    except Exception as e:
        print(f"[ERRO] {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit(main())
