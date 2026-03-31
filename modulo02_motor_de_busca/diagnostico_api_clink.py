# diagnostico_api_clink.py - Investigacao temporaria de API JSON
# NAO ALTERA O COLETOR ORIGINAL

import asyncio
from playwright.async_api import async_playwright
from datetime import datetime

URL_TESTE = "https://clinkimport.com/produto/acucareiro-colher-aco-inox-300-ml-ck4081-303"

async def investigar():
    print(f"[{datetime.now()}] Iniciando diagnostico...")
    print(f"[{datetime.now()}] URL de teste: {URL_TESTE}")
    print("=" * 60)
    
    requisicoes_api = []
    jsons_encontrados = []
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()
        page = await context.new_page()
        
        # Intercepta todas as requisicoes
        async def handle_route(route, request):
            url = request.url
            method = request.method
            
            # Detecta possiveis endpoints de API
            keywords = ['api', 'json', 'produto', 'product', 'data', 'graphql', 'rest', 'ajax']
            if any(k in url.lower() for k in keywords):
                print(f"\n[API DETECTADA] {method} {url}")
                requisicoes_api.append({'url': url, 'method': method})
            
            await route.continue_()
        
        await page.route("**/*", handle_route)
        
        # Intercepta respostas
        async def handle_response(response):
            try:
                content_type = response.headers.get('content-type', '')
                url = response.url
                
                if 'json' in content_type.lower():
                    print(f"\n[JSON RESPONSE] {url[:80]}")
                    try:
                        body = await response.json()
                        preview = str(body)[:200]
                        print(f"  Preview: {preview}...")
                        jsons_encontrados.append({'url': url, 'dados': body})
                    except:
                        pass
                        
            except Exception as e:
                pass
        
        page.on("response", lambda r: asyncio.create_task(handle_response(r)))
        
        print(f"\n[{datetime.now()}] Navegando para pagina de produto...")
        await page.goto(URL_TESTE, wait_until="networkidle", timeout=30000)
        await asyncio.sleep(2)
        
        # Procura JSON embutido no HTML
        print(f"\n[{datetime.now()}] Procurando dados embutidos em scripts...")
        scripts = await page.locator("script").all()
        scripts_com_dados = 0
        
        for i, script in enumerate(scripts):
            try:
                texto = await script.inner_text()
                keywords_script = ['window.__', '__INITIAL', '__DATA', 'productData', 'initialState', 'JSON.parse']
                
                if any(k in texto for k in keywords_script):
                    scripts_com_dados += 1
                    print(f"\n[SCRIPT {i}] Possiveis dados embutidos:")
                    # Mostra primeiros 400 chars
                    preview = texto[:400].replace('\n', ' ')
                    print(f"  {preview}...")
                    
                    # Tenta extrair JSON
                    try:
                        import re
                        # Procura por JSON entre chaves
                        json_matches = re.findall(r'\{[^{}]*"[^"]+"[^{}]*\}', texto[:1000])
                        if json_matches:
                            print(f"  -> JSON candidato encontrado: {json_matches[0][:100]}...")
                    except:
                        pass
                        
            except:
                pass
        
        await browser.close()
    
    # RESUMO
    print("\n" + "=" * 60)
    print(f"[{datetime.now()}] RESUMO DA INVESTIGACAO")
    print("=" * 60)
    print(f"Requisicoes API detectadas: {len(requisicoes_api)}")
    print(f"JSONs em respostas: {len(jsons_encontrados)}")
    print(f"Scripts com dados embutidos: {scripts_com_dados}")
    
    if requisicoes_api:
        print("\n[URLs de API encontradas:]")
        for req in requisicoes_api:
            print(f"  - {req['method']} {req['url']}")
    
    if jsons_encontrados:
        print("\n[JSONs com dados estruturados:]")
        for j in jsons_encontrados[:3]:  # Primeiros 3
            print(f"  - {j['url'][:70]}")
            dados = j['dados']
            if isinstance(dados, dict):
                print(f"    Chaves: {list(dados.keys())[:10]}")
    
    print("\n" + "=" * 60)
    if requisicoes_api or jsons_encontrados:
        print("RESULTADO: APIs/JSONs ENCONTRADOS!")
        print("E possivel refatorar para usar API ao inves de scraping HTML.")
    else:
        print("RESULTADO: Nenhuma API obvia detectada.")
        print("Manter estrategia atual de scraping HTML.")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(investigar())
