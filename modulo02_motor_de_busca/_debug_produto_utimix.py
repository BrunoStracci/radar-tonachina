"""
Script de debug: abre um produto Utimix e mostra todos os atributos WooCommerce,
o texto da aba info adicional e a short description.
"""
import asyncio, sys, json
sys.path.insert(0, r"C:\Users\bruno\CascadeProjects\radar_tonachina")
from playwright.async_api import async_playwright
from modulo01_configuracoes.senhas_e_acessos import Senhas

URL_PRODUTO = "https://www.utimix.com/produto/planner-semanal-colorido-50-folhas/"

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=["--disable-blink-features=AutomationControlled"]
        )
        ctx = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        )
        page = await ctx.new_page()

        # Login
        senhas = Senhas()
        await page.goto("https://www.utimix.com/minha-conta/", wait_until="domcontentloaded")
        await page.wait_for_timeout(1500)
        await page.fill("input[name='username']", senhas.UTIMIX_USER)
        await page.fill("input[type='password']", senhas.UTIMIX_PASS)
        await page.click("button:has-text('Acessar')")
        await page.wait_for_timeout(3000)

        await page.goto(URL_PRODUTO, wait_until="domcontentloaded")
        await page.wait_for_timeout(3000)

        print("\n=== ATRIBUTOS WOOCOMMERCE ===")
        atribs = await page.evaluate("""() => {
            const result = {};
            document.querySelectorAll('.woocommerce-product-attributes tr').forEach(tr => {
                const th = tr.querySelector('th');
                const td = tr.querySelector('td');
                if (th && td) result[th.innerText.trim()] = td.innerText.trim();
            });
            return result;
        }""")
        for k, v in atribs.items():
            print(f"  [{k}] = {v}")

        print("\n=== SHORT DESCRIPTION ===")
        sd = await page.evaluate("""() => {
            const el = document.querySelector('.woocommerce-product-details__short-description');
            return el ? el.innerText : '(vazio)';
        }""")
        print(sd[:500])

        print("\n=== ABA INFO ADICIONAL ===")
        ai = await page.evaluate("""() => {
            const el = document.querySelector('#tab-additional_information, .woocommerce-Tabs-panel--additional_information');
            return el ? el.innerText : '(vazio)';
        }""")
        print(ai[:500])

        print("\n=== ABA DESCRIÇÃO ===")
        desc = await page.evaluate("""() => {
            const el = document.querySelector('#tab-description, .woocommerce-Tabs-panel--description');
            return el ? el.innerText : '(vazio)';
        }""")
        print(desc[:1000])

        print("\n=== TODOS OS TEXTOS DE TABELAS ===")
        tabs = await page.evaluate("""() => {
            const result = {};
            document.querySelectorAll('table').forEach((t, i) => {
                result['tabela_' + i] = t.innerText.substring(0, 300);
            });
            return result;
        }""")
        for k, v in tabs.items():
            print(f"  [{k}]: {v[:200]}")

        await browser.close()

asyncio.run(main())
