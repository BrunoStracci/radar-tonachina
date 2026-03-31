"""Debug: verificar produtos sem quantidade"""
import asyncio, sys
sys.path.insert(0, r"C:\Users\bruno\CascadeProjects\radar_tonachina")
from playwright.async_api import async_playwright
from modulo01_configuracoes.senhas_e_acessos import Senhas

PRODUTOS_SEM_QTD = [
    "https://www.utimix.com/produto/umidificador-ultrassonico-usb-tipo-madeira-difusor/",
    "https://www.utimix.com/produto/espelho-de-mesa-fofo-para-maquiagem-com-orelinhas/",
]

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
        ctx = await browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
        page = await ctx.new_page()

        # Login
        senhas = Senhas()
        await page.goto("https://www.utimix.com/minha-conta/", wait_until="domcontentloaded")
        await page.wait_for_timeout(2000)
        try:
            await page.fill("input[name='username']", senhas.UTIMIX_USER)
            await page.fill("input[type='password']", senhas.UTIMIX_PASS)
            await page.click("button:has-text('Acessar')")
            await page.wait_for_timeout(3000)
            print("[LOGIN] OK")
        except Exception as e:
            print(f"[LOGIN] Erro: {e}")

        for url in PRODUTOS_SEM_QTD:
            print(f"\n{'='*60}")
            print(f"PRODUTO: {url.split('/')[-2][:50]}")
            print('='*60)
            
            await page.goto(url, wait_until="domcontentloaded", timeout=20000)
            await page.wait_for_timeout(3000)

            # Verifica tabelas de preço
            tabelas = await page.evaluate("""() => {
                const result = [];
                document.querySelectorAll('table').forEach(t => {
                    const headers = Array.from(t.querySelectorAll('th')).map(h => h.innerText.trim().toLowerCase());
                    const hasQtd = headers.some(h => h.includes('quantidade') || h.includes('qtd'));
                    const hasPreco = headers.some(h => h.includes('pre') || h.includes('price') || h.includes('unidade'));
                    if (hasQtd || hasPreco) {
                        result.push({
                            headers: headers,
                            text: t.innerText.trim().substring(0, 200)
                        });
                    }
                });
                return result;
            }""")
            
            if tabelas:
                print(f"\n[TABELAS PRECO] {len(tabelas)} encontradas:")
                for t in tabelas:
                    print(f"  Headers: {t['headers']}")
                    print(f"  Texto: {t['text'][:100]}...")
            else:
                print("\n[SEM TABELA DE PRECO]")
                
            # Verifica se tem preco simples
            preco = await page.evaluate("""() => {
                const el = document.querySelector('.woocommerce-Price-amount, .price, .product-price');
                return el ? el.innerText.trim() : '(nao encontrado)';
            }""")
            print(f"[PRECO] {preco}")

        await browser.close()

asyncio.run(main())
