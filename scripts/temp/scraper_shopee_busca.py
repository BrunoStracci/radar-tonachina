#!/usr/bin/env python3
"""
Scraper Shopee - Última tentativa com busca/filtros
Tenta usar o campo de busca para encontrar mais categorias
"""

import asyncio
import csv
from pathlib import Path
from playwright.async_api import async_playwright, Page

OUTPUT_DIR = Path("dados")
CSV_PATH = OUTPUT_DIR / "shopee_categorias_busca.csv"

# Lista de termos para buscar - EXPANDIDA
TERMOS_BUSCA = [
    "Roupas", "Calçados", "Eletrônicos", "Casa", "Beleza", 
    "Esportes", "Infantil", "Automotivo", "Livros", "Alimentos",
    "Brinquedos", "Ferramentas", "Móveis", "Jóias", "Relógios",
    "Celulares", "Computadores", "Câmeras", "Games", "Áudio",
    # Mais termos - categorias principais
    "Saúde", "Fitness", "Papelaria", "Pet", "Mala", "Bolsa",
    "Maquiagem", "Perfume", "Cabelo", "Pele", "Unha",
    "Comida", "Bebida", "Vinho", "Cerveja", "Café",
    "Tablet", "Fone", "Carregador", "Cabo", "Capa",
    "Lâmpada", "Luminária", "Sofá", "Cama", "Mesa", "Cadeira",
    "Tapete", "Cortina", "Toalha", "Travesseiro", "Edredom",
    "Escova", "Secador", "Prancha", "Barbeador", "Depilador",
    "Suplemento", "Vitamina", "Whey", "Creatina", "BCAA",
    "Bicicleta", "Patinete", "Skate", "Patins", "Bola",
    "Raquete", "Rede", "Corda", "Halter", "Colchonete",
    "Fralda", "Lenço", "Mamadeira", "Chupeta", "Carrinho",
    "Andador", "Cadeirinha", "Brinquedo", "Pelúcia", "Quebra-cabeça",
    "Pneu", "Roda", "Óleo", "Bateria", "Farol", "Limpador",
    "Câmbio", "Freio", "Suspensão", "Escapamento", "Volante",
    "Tênis", "Sapato", "Bota", "Sandália", "Chinelo", "Sapatilha",
    "Camisa", "Camiseta", "Calça", "Short", "Saia", "Vestido",
    "Jaqueta", "Casaco", "Moletom", "Blazer", "Suéter", "Cardigã",
    "Roupa íntima", "Sutiã", "Calcinha", "Cueca", "Meia", "Pijama",
    # Categorias adicionais
    "Acessórios", "Bijuteria", "Óculos", "Corrente", "Pulseira",
    "Anel", "Brinco", "Colar", "Pingente", "Broche",
    "Carteira", "Cinto", "Gravata", "Laço", "Presilha",
    "Mochila", "Pasta", "Nécessaire", "Frasqueira", "Maleta",
    "Avental", "Luva", "Cachecol", "Gorro", "Chapéu", "Boné",
    "Protetor", "Guarda-chuva", "Óculos de sol", "Lente", "Relógio de pulso",
    "Despertador", "Cronômetro", "Termômetro", "Balança", "Medidor",
    # Casa e construção
    "Cimento", "Tijolo", "Areia", "Madeira", "Prego", "Parafuso",
    "Porca", "Arruela", "Hidráulica", "Elétrica", "Pintura",
    "Verniz", "Tinta", "Rolo", "Pincel", "Espátula", "Lixa",
    # Festas e eventos
    "Decoração", "Balão", "Vela", "Bolo", "Doces", "Salgados",
    "Convite", "Lembrancinha", "Fantasia", "Máscara", "Peruca",
    # Saúde e bem-estar
    "Medicamento", "Remédio", "Vacina", "Teste", "Máscara", "Álcool",
    "Gel", "Creme", "Pomada", "Adesivo", "Curativo", "Atadura",
    # Escritório
    "Caneta", "Lápis", "Borracha", "Apontador", "Régua", "Tesoura",
    "Cola", "Fita", "Papel", "Envelope", "Cartolina", "Caderno",
    "Agenda", "Planner", "Calculadora", "Grampeador", "Perforador",
    # Cozinha
    "Panela", "Frigideira", "Copo", "Prato", "Talher", "Faca",
    "Garfo", "Colher", "Tábua", "Ralador", "Escorredor", "Peneira",
    "Garrafa", "Squeeze", "Lancheira", "Marmita", "Pote", "Papel alumínio",
    # Jardinagem
    "Vaso", "Terra", "Adubo", "Semente", "Planta", "Flor", "Árvore",
    " Arbusto", "Grama", "Fertilizante", "Pá", "Enxada", "Regador",
    # Instrumentos musicais
    "Violão", "Guitarra", "Baixo", "Bateria", "Teclado", "Piano",
    "Flauta", "Saxofone", "Trompete", "Violino", "Violoncelo",
    # Artesanato
    "Linha", "Agulha", "Botão", "Ziíper", "Renda", "Bordado",
    "Patchwork", "Quilling", "Origami", "Papel scrapbook", "Carimbo"
]


class ScraperBusca:
    def __init__(self):
        self.todas_categorias = []
        self.vistos = set()
        self.url = "https://seller.shopee.com.br/edu/category-guide/"
        
    async def buscar_todos(self):
        print("=" * 70)
        print("SCRAPER SHOPEE - BUSCA POR TERMOS")
        print("=" * 70)
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)
            page = await browser.new_page(viewport={'width': 1920, 'height': 1080})
            
            try:
                await page.goto(self.url, wait_until="networkidle", timeout=60000)
                await page.wait_for_timeout(3000)
                
                for termo in TERMOS_BUSCA:
                    print(f"\n[BUSCANDO] '{termo}'...")
                    
                    # Limpa busca anterior e digita novo termo
                    await self._buscar(page, termo)
                    
                    # Extrai resultados
                    dados = await self._extrair(page)
                    novos = self._adicionar_novos(dados)
                    
                    print(f"[OK] {novos} novas categorias encontradas")
                    
                    await asyncio.sleep(2)
                
                self._salvar()
                
            except Exception as e:
                print(f"[ERRO] {e}")
            finally:
                await browser.close()
                self._salvar()
    
    async def _buscar(self, page: Page, termo: str):
        """Realiza busca por termo"""
        try:
            # Limpa campo existente
            await page.click('.search-input-wrapper input', timeout=5000)
            await page.keyboard.press('Control+a')
            await page.keyboard.press('Delete')
            
            # Digita novo termo
            await page.type('.search-input-wrapper input', termo, delay=50)
            await page.keyboard.press('Enter')
            await page.wait_for_timeout(3000)
            
        except Exception as e:
            print(f"[AVISO] Erro na busca: {e}")
    
    async def _extrair(self, page: Page):
        """Extrai dados da tabela"""
        try:
            return await page.evaluate("""
                () => {
                    const tabela = document.querySelector('.shopee-table__body') ||
                                   document.querySelectorAll('table')[1];
                    if (!tabela) return [];
                    
                    const resultado = [];
                    for (const linha of tabela.querySelectorAll('tr')) {
                        const celulas = linha.querySelectorAll('td');
                        if (celulas.length >= 6) {
                            resultado.push({
                                categoria: celulas[0]?.textContent?.trim() || '',
                                subcategoria: celulas[1]?.textContent?.trim() || '',
                                nivel3: celulas[2]?.textContent?.trim() || '',
                                nivel4: celulas[3]?.textContent?.trim() || '',
                                nivel5: celulas[4]?.textContent?.trim() || '',
                                categoria_id: celulas[5]?.textContent?.trim() || ''
                            });
                        }
                    }
                    return resultado;
                }
            """)
        except:
            return []
    
    def _adicionar_novos(self, dados):
        """Adiciona apenas categorias novas"""
        novos = 0
        for d in dados:
            chave = (d['categoria'], d['subcategoria'], d['nivel3'], 
                    d['nivel4'], d['nivel5'], d['categoria_id'])
            if chave not in self.vistos and d['categoria']:
                self.vistos.add(chave)
                self.todas_categorias.append(d)
                novos += 1
        return novos
    
    def _salvar(self):
        """Salva CSV"""
        if not self.todas_categorias:
            return
        
        with open(CSV_PATH, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['CATEGORIA', 'SUBCATEGORIA', '3O_NIVEL', '4O_NIVEL', '5O_NIVEL', 'ID_CATEGORIA'])
            for c in self.todas_categorias:
                writer.writerow([c['categoria'], c['subcategoria'], c['nivel3'], 
                               c['nivel4'], c['nivel5'], c['categoria_id']])
        
        print(f"\n{'='*70}")
        print("RESULTADO FINAL")
        print(f"{'='*70}")
        print(f"Total de categorias únicas: {len(self.todas_categorias)}")
        print(f"Arquivo: {CSV_PATH}")
        
        # Mostra categorias encontradas
        from collections import Counter
        cats = Counter(c['categoria'] for c in self.todas_categorias)
        print(f"\nCategorias principais:")
        for cat, count in cats.most_common():
            print(f"  - {cat}: {count}")


async def main():
    scraper = ScraperBusca()
    await scraper.buscar_todos()


if __name__ == "__main__":
    asyncio.run(main())
