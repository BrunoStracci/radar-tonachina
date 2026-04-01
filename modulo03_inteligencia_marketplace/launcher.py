"""
Launcher para o Dashboard Radar Tonachina
Inicia o Streamlit automaticamente
"""

import subprocess
import sys
import webbrowser
import time
from pathlib import Path


def main():
    # Caminho para o dashboard
    dashboard_path = Path(__file__).parent / "dashboard_simples.py"

    print("🚀 Iniciando Radar Tonachina Dashboard...")
    print("📊 Abrindo em http://localhost:8501")
    print("⏳ Aguarde alguns segundos...")
    print()

    # Inicia o Streamlit em modo headless (sem mostrar o terminal)
    try:
        process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "streamlit",
                "run",
                str(dashboard_path),
                "--server.headless=true",
                "--server.runOnSave=false",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )

        # Aguarda 3 segundos para o servidor iniciar
        time.sleep(3)

        # Abre o navegador
        webbrowser.open("http://localhost:8501")

        print("✅ Dashboard iniciado com sucesso!")
        print("🌐 Navegador aberto em http://localhost:8501")
        print()
        print("💡 Para parar, feche esta janela")
        print()

        # Mantém o processo rodando
        process.wait()

    except Exception as e:
        print(f"❌ Erro ao iniciar: {e}")
        print()
        print("Tentando abrir manualmente...")
        webbrowser.open("http://localhost:8501")
        input("Pressione Enter para fechar...")


if __name__ == "__main__":
    main()
