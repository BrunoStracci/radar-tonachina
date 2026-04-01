"""
Acessa e baixa arquivos de pastas compartilhadas do Google Drive
Autenticação via OAuth do usuário
"""

import os
import pickle
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
import io

# Escopo necessário
SCOPES = ['https://www.googleapis.com/auth/drive.readonly']

# IDs das pastas do usuário
PASTAS = {
    'clear_tech': '11i0_-kb-DcBREMo1p9KQfQUZ23YbMs2J',
    'flexgold': '1VCoX33rh_QGktmnvE6CKoqcdSuMBJUka',
    'onyxtrade': '1RJtt3QHzUN30VbYvQg_nhTr2RQuvD1iY'
}


def get_credentials():
    """Obtém ou cria credenciais do usuário"""
    creds = None
    token_file = 'token.pickle'
    
    # Carrega token existente
    if os.path.exists(token_file):
        with open(token_file, 'rb') as token:
            creds = pickle.load(token)
    
    # Se não há credenciais válidas, autentica
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            print("⚠️  Necessário arquivo 'credentials.json'")
            print("1. Acesse: https://console.cloud.google.com/")
            print("2. Crie projeto ou use existente")
            print("3. Ative Google Drive API")
            print("4. Crie credenciais OAuth 2.0 (Desktop app)")
            print("5. Baixe 'credentials.json' para esta pasta")
            return None
    
    return creds


def listar_arquivos_pasta(service, folder_id, nome_pasta):
    """Lista arquivos em uma pasta do Drive"""
    print(f"\n📁 {nome_pasta}")
    print("="*60)
    
    query = f"'{folder_id}' in parents and trashed = false"
    
    try:
        results = service.files().list(
            q=query,
            spaces='drive',
            fields='files(id, name, mimeType, size)'
        ).execute()
        
        arquivos = results.get('files', [])
        
        if not arquivos:
            print("   Pasta vazia ou sem acesso")
            return []
        
        pdfs = []
        for arquivo in arquivos:
            print(f"   📄 {arquivo['name']}")
            if arquivo['mimeType'] == 'application/pdf':
                pdfs.append({
                    'id': arquivo['id'],
                    'nome': arquivo['name'],
                    'pasta': nome_pasta
                })
        
        return pdfs
        
    except Exception as e:
        print(f"   ❌ Erro: {e}")
        return []


def baixar_arquivo(service, file_id, file_name, pasta_destino):
    """Baixa um arquivo do Drive"""
    try:
        request = service.files().get_media(fileId=file_id)
        
        caminho = Path(pasta_destino) / file_name
        caminho.parent.mkdir(parents=True, exist_ok=True)
        
        with io.FileIO(caminho, 'wb') as fh:
            downloader = MediaIoBaseDownload(fh, request)
            done = False
            while not done:
                status, done = downloader.next_chunk()
                print(f"   ⬇️  {int(status.progress() * 100)}%", end='\r')
        
        print(f"   ✅ {file_name} ({caminho.stat().st_size / 1024 / 1024:.1f} MB)")
        return str(caminho)
        
    except Exception as e:
        print(f"   ❌ Erro ao baixar {file_name}: {e}")
        return None


def main():
    print("="*60)
    print("ACESSO AO GOOGLE DRIVE - RADAR TONACHINA")
    print("="*60)
    
    # Obtém credenciais
    creds = get_credentials()
    
    if not creds:
        print("\n⚠️  Configure o credentials.json primeiro")
        return
    
    # Cria serviço
    service = build('drive', 'v3', credentials=creds)
    
    # Pasta destino
    pasta_destino = Path('dados/fornecedores_novos')
    pasta_destino.mkdir(parents=True, exist_ok=True)
    
    print(f"\n📥 Destino: {pasta_destino.absolute()}")
    
    # Processa cada pasta
    todos_pdfs = []
    
    for nome, folder_id in PASTAS.items():
        pdfs = listar_arquivos_pasta(service, folder_id, nome)
        todos_pdfs.extend(pdfs)
    
    if not todos_pdfs:
        print("\n⚠️  Nenhum PDF encontrado")
        return
    
    # Baixa os PDFs
    print(f"\n\n📥 Baixando {len(todos_pdfs)} PDF(s)...")
    print("="*60)
    
    baixados = []
    for pdf in todos_pdfs:
        caminho = baixar_arquivo(service, pdf['id'], pdf['nome'], pasta_destino)
        if caminho:
            baixados.append(caminho)
    
    print("\n" + "="*60)
    print(f"✅ Concluído! {len(baixados)} arquivo(s) baixado(s)")
    print("="*60)
    print(f"\nLocal: {pasta_destino.absolute()}")
    print("\nPróximo passo:")
    print("   python processar_catalogos_pdf.py")


if __name__ == '__main__':
    main()
