"""
Setup OAuth Shopee - Fluxo Interativo de Autorização

Execute este script UMA VEZ após receber as credenciais da Shopee Open Platform.
Ele vai:
1. Gerar a URL de autorização
2. Você abre no browser e faz login como seller
3. Copia o 'code' da URL de retorno
4. O script troca o code pelo access_token + refresh_token
5. Salva os tokens no arquivo .env automaticamente

Pré-requisitos:
    - Ter cadastrado app na Shopee Open Platform: https://open.shopee.com/
    - SHOPEE_PARTNER_ID, SHOPEE_PARTNER_KEY configurados no .env
    - SHOPEE_SHOP_ID configurado no .env (ID da sua loja de vendedor)
"""

import sys
import os
import re
from pathlib import Path
from urllib.parse import urlparse, parse_qs

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))

from dotenv import load_dotenv
load_dotenv(ROOT_DIR / ".env")

from modulo03_inteligencia_marketplace.adapters.marketplaces.shopee_auth import ShopeeAuth
from modulo03_inteligencia_marketplace.adapters.marketplaces.shopee_config import ShopeeConfig


def _atualizar_env(chave: str, valor: str, env_path: Path):
    """Atualiza ou adiciona uma variável no arquivo .env"""
    conteudo = env_path.read_text(encoding="utf-8") if env_path.exists() else ""

    padrao = re.compile(rf"^{re.escape(chave)}=.*$", re.MULTILINE)
    nova_linha = f"{chave}={valor}"

    if padrao.search(conteudo):
        conteudo = padrao.sub(nova_linha, conteudo)
    else:
        conteudo += f"\n{nova_linha}\n"

    env_path.write_text(conteudo, encoding="utf-8")
    print(f"  ✅ {chave} salvo no .env")


def main():
    print("=" * 70)
    print("🔐 SETUP OAuth Shopee Open Platform")
    print("=" * 70)

    # ── Carrega credenciais ──────────────────────────────────────────────────
    partner_id = os.getenv("SHOPEE_PARTNER_ID", "")
    partner_key = os.getenv("SHOPEE_PARTNER_KEY", "")
    shop_id_str = os.getenv("SHOPEE_SHOP_ID", "")
    base_url = os.getenv("SHOPEE_BASE_URL", "https://partner.shopeemobile.com")
    redirect_url = os.getenv("SHOPEE_REDIRECT_URL", "https://localhost:8000/callback")
    env_path = ROOT_DIR / ".env"

    if not partner_id or not partner_key:
        print("\n❌ SHOPEE_PARTNER_ID ou SHOPEE_PARTNER_KEY não configurados no .env")
        print("   1. Acesse: https://open.shopee.com/")
        print("   2. Crie seu app de parceiro")
        print("   3. Copie Partner ID e Partner Key para o .env")
        sys.exit(1)

    if not shop_id_str or shop_id_str == "0":
        print("\n⚠️  SHOPEE_SHOP_ID não configurado.")
        print("   O Shop ID é obtido durante o fluxo de autorização abaixo.")
        shop_id = 0
    else:
        shop_id = int(shop_id_str)
        print(f"\n✅ Shop ID configurado: {shop_id}")

    ambiente = "Sandbox/Teste" if "test" in base_url else "Produção"
    print(f"\n📋 Configuração:")
    print(f"   Partner ID : {partner_id}")
    print(f"   Partner Key: {'*' * 20} (oculto)")
    print(f"   Ambiente   : {ambiente} ({base_url})")
    print(f"   Redirect   : {redirect_url}")

    # ── Gera URL de autorização ──────────────────────────────────────────────
    auth = ShopeeAuth(
        partner_id=partner_id,
        partner_key=partner_key,
        redirect_url=redirect_url,
        base_url=base_url,
    )

    auth_url = auth.generate_auth_url()

    print("\n" + "=" * 70)
    print("PASSO 1: Autorize sua loja")
    print("=" * 70)
    print("\nAbra o link abaixo no browser e faça login como Seller Shopee:\n")
    print(f"  {auth_url}\n")
    print("Após autorizar, você será redirecionado para uma URL como:")
    print(f"  {redirect_url}?code=XXXX&shop_id=YYYY\n")

    # ── Coleta callback ──────────────────────────────────────────────────────
    print("=" * 70)
    print("PASSO 2: Cole a URL de retorno (ou apenas o 'code')")
    print("=" * 70)
    entrada = input("\nURL completa ou código: ").strip()

    # Extrai code e shop_id da URL ou do código direto
    if entrada.startswith("http"):
        parsed = urlparse(entrada)
        params = parse_qs(parsed.query)
        code = params.get("code", [None])[0]
        shop_id_from_url = params.get("shop_id", [None])[0]
        if shop_id_from_url:
            shop_id = int(shop_id_from_url)
    else:
        code = entrada
        shop_id_from_url = None

    if not code:
        print("\n❌ Código de autorização não encontrado. Tente novamente.")
        sys.exit(1)

    if not shop_id:
        shop_id_input = input("Shop ID não encontrado. Digite manualmente: ").strip()
        shop_id = int(shop_id_input)

    print(f"\n   Code    : {code[:20]}...")
    print(f"   Shop ID : {shop_id}")

    # ── Troca code por tokens ────────────────────────────────────────────────
    print("\n" + "=" * 70)
    print("PASSO 3: Obtendo access_token...")
    print("=" * 70)

    access_token, refresh_token, expires_in = auth.get_access_token(shop_id, code)

    if not access_token:
        print("\n❌ Falha ao obter access_token.")
        print("   Verifique se o code ainda é válido (expira em ~30 min)")
        print("   e se o Shop ID está correto.")
        sys.exit(1)

    print(f"\n✅ Tokens obtidos com sucesso!")
    print(f"   Access Token : {access_token[:30]}...")
    print(f"   Refresh Token: {refresh_token[:30] if refresh_token else 'N/A'}...")
    print(f"   Expira em    : {expires_in // 3600}h ({expires_in}s)")

    # ── Salva no .env ────────────────────────────────────────────────────────
    print("\n" + "=" * 70)
    print("PASSO 4: Salvando tokens no .env")
    print("=" * 70)

    _atualizar_env("SHOPEE_SHOP_ID", str(shop_id), env_path)
    _atualizar_env("SHOPEE_ACCESS_TOKEN", access_token, env_path)
    if refresh_token:
        _atualizar_env("SHOPEE_REFRESH_TOKEN", refresh_token, env_path)

    print("\n" + "=" * 70)
    print("✅ CONFIGURAÇÃO CONCLUÍDA!")
    print("=" * 70)
    print("\nAgora você pode executar o sistema de arbitragem:")
    print("  python modulo03_inteligencia_marketplace/main_arbitragem.py --fornecedor emilar")
    print("\nO access_token expira em ~4h. O sistema renova automaticamente usando o refresh_token.")
    print("=" * 70)


if __name__ == "__main__":
    main()
