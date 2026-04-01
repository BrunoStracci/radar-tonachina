"""
Baixa arquivos do Google Drive usando gdown (mais simples)
"""
import subprocess
import sys
from pathlib import Path

# Tenta instalar gdown automaticamente
try:
    import gdown
except ImportError:
    print("Instalando gdown...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "gdown", "-q"])
    import gdown

# IDs das pastas (extraídos dos links)
PASTAS = {
    'clear_tech': '11i0_-kb-DcBREMo1p9KQfQUZ23YbMs2J',
    'flexgold': '1VCoX33rh_QGktmnvE6CKoqcdSuMBJUka', 
    'onyxtrade': '1RJtt3QHzUN30VbYvQg_nhTr2RQuvD1iY'
}

def baixar_pasta(folder_id, nome, destino):
    """Baixa pasta inteira do Drive"""
    url = f"https://drive.google.com/drive/folders/{folder_id}"
    pasta_destino = Path(destino) / nome
    
    print(f"\n📁 Baixando: {nome}")
    print(f"   URL: {url}")
    
    try:
        gdown.download_folder(url, output=str(pasta_destino), quiet=False)
        print(f"   ✅ Concluído: {pasta_destino}")
        return True
    except Exception as e:
        print(f"   ❌ Erro: {e}")
        return False

def main():
    print("="*60)
    print("DOWNLOADER GOOGLE DRIVE - RADAR TONACHINA")
    print("="*60)
    
    destino = Path("dados/fornecedores_novos")
    destino.mkdir(parents=True, exist_ok=True)
    
    print(f"\n📥 Destino: {destino.absolute()}")
    
    sucessos = []
    for nome, folder_id in PASTAS.items():
        if baixar_pasta(folder_id, nome, destino):
            sucessos.append(nome)
    
    print("\n" + "="*60)
    print(f"✅ Baixadas: {len(sucessos)}/{len(PASTAS)} pastas")
    
    if sucessos:
        print("\n📄 Arquivos baixados:")
        for pasta in destino.iterdir():
            if pasta.is_dir():
                arquivos = list(pasta.glob("*"))
                print(f"   {pasta.name}: {len(arquivos)} arquivo(s)")
        
        print("\n🚀 Próximo passo:")
        print("   python processar_catalogos_pdf.py")

if __name__ == "__main__":
    main()
