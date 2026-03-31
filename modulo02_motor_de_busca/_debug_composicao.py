"""Debug: analisa produtos para identificar padrões de composição e descrição"""
import asyncio, sys
sys.path.insert(0, r"C:\Users\bruno\CascadeProjects\radar_tonachina")
from playwright.async_api import async_playwright

PRODUTOS = [
    "https://www.utimix.com/produto/copo-termico-tipo-stanley-com-tampa-e-abridor-473ml-sem-estampa-preto/",
    "https://www.utimix.com/produto/luminaria-letreiro-de-cinema-light-box-led-a5-96-letras-numeros-icones/",
    "https://www.utimix.com/produto/mini-ventilador-de-mesa-portatil-usb-recarregavel-gatinho/",
]

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
        ctx = await browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
        page = await ctx.new_page()

        for url in PRODUTOS:
            print(f"\n{'='*70}")
            print(f"PRODUTO: {url.split('/')[-2][:55]}")
            print('='*70)
            
            await page.goto(url, wait_until="domcontentloaded", timeout=20000)
            await page.wait_for_timeout(3000)

            # Tenta múltiplos seletores para descrição
            desc = await page.evaluate("""() => {
                const sels = ['#tab-description', '.woocommerce-Tabs-panel--description', 
                              '.product-description', '[itemprop="description"]',
                              '.woocommerce-product-details__short-description',
                              '.entry-summary', '.product-summary', '.summary'];
                for (const s of sels) {
                    const el = document.querySelector(s);
                    if (el && el.innerText.trim().length > 30) return el.innerText.substring(0, 500);
                }
                return '(vazio)';
            }""")
            print(f"\n[DESCRICAO]\n{desc[:400]}...")

            # Verifica todas as tabelas
            tabelas = await page.evaluate("""() => {
                const result = [];
                document.querySelectorAll('table').forEach((t, i) => {
                    const txt = t.innerText.trim();
                    if (txt.length > 10 && txt.length < 500) {
                        result.push(txt.substring(0, 200));
                    }
                });
                return result;
            }""")
            if tabelas:
                print(f"\n[TABELAS] ({len(tabelas)}):")
                for t in tabelas[:3]:
                    print("  - " + t.replace("\n", " | "))

        await browser.close()

asyncio.run(main())
