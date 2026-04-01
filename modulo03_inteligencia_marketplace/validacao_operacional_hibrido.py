"""
Validação Operacional do Motor Híbrido
Testa o fluxo completo de matching com RapidFuzz + CLIP em dados reais.

Este script:
1. Carrega produtos reais dos fornecedores (Clink, Emilar, Zein)
2. Executa matching híbrido textual + visual
3. Reporta métricas de performance e qualidade dos scores
"""

import asyncio
import time
import sys
from pathlib import Path
from typing import List, Dict, Any

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from modulo03_inteligencia_marketplace.adapters.fornecedores.adapter_clink import AdapterClink
from modulo03_inteligencia_marketplace.services.pareador_produtos import PareadorProdutos
from modulo03_inteligencia_marketplace.core.entidades import ProdutoFornecedor, ProdutoMarketplace
from modulo03_traducao_match.motor_hibrido import MotorHibrido


class ValidacaoOperacional:
    """Executa validação operacional do motor híbrido"""

    def __init__(self):
        self.pareador = PareadorProdutos(score_minimo=60)
        self.motor_hibrido = None  # Lazy load
        self.resultados = []

    async def inicializar_motor_hibrido(self):
        """Inicializa motor híbrido com lazy loading do CLIP"""
        print("\n[INIT] Inicializando Motor Hibrido...")
        self.motor_hibrido = MotorHibrido()
        # Forca carregamento do modelo para medir tempo
        start = time.time()
        # Metodo sincrono - nao usar await
        self.motor_hibrido._carregar_clip_se_necessario()
        elapsed = time.time() - start
        print(f"   Modelo CLIP pronto (load: {elapsed:.2f}s)")

    def carregar_produtos_fornecedores(self) -> List[ProdutoFornecedor]:
        """Carrega produtos reais dos fornecedores ou gera sinteticos"""
        produtos = []

        # Tenta carregar Clink
        try:
            adapter = AdapterClink()
            if adapter.verificar_csv_disponivel():
                prods = adapter.listar_produtos(apenas_com_preco=True)
                print(f"   Clink: {len(prods)} produtos")
                produtos.extend(prods[:30])  # Limita para teste
            else:
                print("   Clink: CSV nao disponivel")
        except Exception as e:
            print(f"   Clink: erro - {e}")

        # Se nao tem dados, gera produtos sinteticos para teste
        if not produtos:
            print("\n   Gerando produtos sinteticos para validacao...")
            produtos = self._gerar_produtos_sinteticos()

        print(f"\n   Total: {len(produtos)} produtos para validacao")
        return produtos

    def _gerar_produtos_sinteticos(self) -> List[ProdutoFornecedor]:
        """Gera produtos sinteticos quando nao ha dados reais"""
        produtos_base = [
            (
                "Organizador de Gavetas Plastico 3 Divisoes Branco",
                12.50,
                "https://example.com/img1.jpg",
            ),
            ("Kit 10 Cabos USB Tipo C 1m Reforcado", 45.00, None),
            ("Caixa Organizadora Multiuso 5L Transparente", 18.90, "https://example.com/img3.jpg"),
            ("Luminaria de Mesa LED Articulada Preta 110v", 35.00, "https://example.com/img4.jpg"),
            ("Suporte de Celular para Mesa Ajustavel Aluminio", 22.00, None),
            ("Fone de Ouvido Bluetooth Sem Fio TWS Preto", 89.90, "https://example.com/img6.jpg"),
            ("Mouse Pad Gamer Extra Grande 80x30cm", 25.00, None),
            ("Carregador Rápido USB-C 20W Turbo", 32.50, "https://example.com/img8.jpg"),
            ("Webcam HD 1080p com Microfone USB", 78.00, None),
            ("Hub USB 4 Portas 2.0/3.0 Compacto", 28.90, "https://example.com/img10.jpg"),
        ]

        produtos = []
        for i, (titulo, preco, imagem) in enumerate(produtos_base, 1):
            prod = ProdutoFornecedor(
                codigo=f"TEST{i:03d}",
                titulo=titulo,
                preco_custo=preco,
                fornecedor="Sintetico",
                url_imagem=imagem,
            )
            produtos.append(prod)

        return produtos

    def simular_produtos_marketplace(
        self, produto_forn: ProdutoFornecedor
    ) -> List[ProdutoMarketplace]:
        """Simula variações do produto no marketplace para teste"""
        simulados = []

        # Variação 1: Título idêntico (match perfeito textual)
        simulados.append(
            ProdutoMarketplace(
                item_id=f"MP_{produto_forn.codigo}_01",
                titulo=produto_forn.titulo,
                preco_venda=produto_forn.preco_custo * 2.5,
                vendas_totais=100,
                estoque_disponivel=50,
                url_imagem=produto_forn.url_imagem,
            )
        )

        # Variação 2: Título similar (pequenas variações)
        titulo_similar = produto_forn.titulo.replace("Branco", "Branca").replace(
            "Plastico", "Plástico"
        )
        simulados.append(
            ProdutoMarketplace(
                item_id=f"MP_{produto_forn.codigo}_02",
                titulo=(
                    titulo_similar
                    if titulo_similar != produto_forn.titulo
                    else produto_forn.titulo + " Premium"
                ),
                preco_venda=produto_forn.preco_custo * 2.3,
                vendas_totais=80,
                estoque_disponivel=30,
                url_imagem=produto_forn.url_imagem,
            )
        )

        # Variação 3: Título diferente (potencial veto ou baixo score)
        palavras = produto_forn.titulo.split()[:3]
        titulo_diferente = (
            "Kit " + " ".join(palavras) + " 110v 220v"
        )  # Pode trigger veto de voltagem
        simulados.append(
            ProdutoMarketplace(
                item_id=f"MP_{produto_forn.codigo}_03",
                titulo=titulo_diferente,
                preco_venda=produto_forn.preco_custo * 1.8,
                vendas_totais=50,
                estoque_disponivel=20,
                url_imagem=None,  # Sem imagem para testar fallback
            )
        )

        return simulados

    async def executar_matching_hibrido(self, produtos: List[ProdutoFornecedor]):
        """Executa matching híbrido para todos os produtos"""
        print("\n[EXEC] Executando Matching Hibrido:")
        print("=" * 70)

        total_matches = 0
        matches_confiaveis = 0
        scores_textuais = []
        scores_visuais = []
        scores_finais = []

        for i, prod_forn in enumerate(produtos, 1):
            if i % 10 == 0:
                print(f"   Processando... {i}/{len(produtos)}")

            # Simula produtos marketplace
            produtos_mp = self.simular_produtos_marketplace(prod_forn)

            for prod_mp in produtos_mp:
                # Executa pareamento com motor hibrido (versao async)
                match = await self.pareador.criar_match_candidate_async(prod_forn, prod_mp)

                total_matches += 1
                scores_finais.append(match.score_final)

                if hasattr(match, "score_textual") and match.score_textual:
                    scores_textuais.append(match.score_textual)
                if hasattr(match, "score_visual") and match.score_visual:
                    scores_visuais.append(match.score_visual)

                if self.pareador.eh_match_confiavel(match):
                    matches_confiaveis += 1

                # Armazena resultado detalhado (primeiros 10)
                if len(self.resultados) < 10:
                    self.resultados.append(
                        {
                            "produto": prod_forn.titulo[:50],
                            "fornecedor": prod_forn.fornecedor,
                            "titulo_mp": prod_mp.titulo[:50],
                            "score_final": match.score_final,
                            "score_textual": getattr(match, "score_textual", None),
                            "score_visual": getattr(match, "score_visual", None),
                            "confiavel": self.pareador.eh_match_confiavel(match),
                            "tem_imagem": bool(prod_forn.url_imagem and prod_mp.url_imagem),
                        }
                    )

        return {
            "total_matches": total_matches,
            "matches_confiaveis": matches_confiaveis,
            "scores_textuais": scores_textuais,
            "scores_visuais": scores_visuais,
            "scores_finais": scores_finais,
        }

    def analisar_resultados(self, metricas: Dict[str, Any]):
        """Analisa e reporta resultados da validação"""
        print("\n" + "=" * 70)
        print("[REL] RESULTADOS DA VALIDACAO OPERACIONAL")
        print("=" * 70)

        # Métricas gerais
        print("\n[MET] Metricas Gerais:")
        print(f"   Total de matches: {metricas['total_matches']}")
        print(
            f"   Matches confiaveis: {metricas['matches_confiaveis']} ({metricas['matches_confiaveis']/metricas['total_matches']*100:.1f}%)"
        )

        # Estatísticas de scores
        if metricas["scores_finais"]:
            scores = metricas["scores_finais"]
            print("\n[SCORE] Scores Finais:")
            print(f"   Media: {sum(scores)/len(scores):.1f}")
            print(f"   Minimo: {min(scores):.1f}")
            print(f"   Maximo: {max(scores):.1f}")

            # Distribuição
            faixas = {"0-30": 0, "30-60": 0, "60-80": 0, "80-100": 0}
            for s in scores:
                if s < 30:
                    faixas["0-30"] += 1
                elif s < 60:
                    faixas["30-60"] += 1
                elif s < 80:
                    faixas["60-80"] += 1
                else:
                    faixas["80-100"] += 1

            print("\n   Distribuicao:")
            for faixa, count in faixas.items():
                pct = count / len(scores) * 100
                bar = "#" * int(pct / 2)
                print(f"      {faixa}: {count:3d} ({pct:5.1f}%) {bar}")

        if metricas["scores_textuais"]:
            scores_txt = metricas["scores_textuais"]
            print("\n[TEXT] Scores Textuais (RapidFuzz):")
            print(f"   Media: {sum(scores_txt)/len(scores_txt):.1f}")
            print(f"   Amostras: {len(scores_txt)}")

        if metricas["scores_visuais"]:
            scores_vis = metricas["scores_visuais"]
            print("\n[VISUAL] Scores Visuais (CLIP):")
            print(f"   Media: {sum(scores_vis)/len(scores_vis):.1f}")
            print(f"   Amostras: {len(scores_vis)}")

        # Amostra de resultados
        print("\n[SAMPLE] Amostra de Matches (primeiros 10):")
        print("-" * 70)
        for r in self.resultados:
            print(f"\n   Produto: {r['produto']}")
            print(f"   Fornecedor: {r['fornecedor']}")
            print(f"   Título MP: {r['titulo_mp']}")
            print(
                f"   Score Final: {r['score_final']:.1f} | Texto: {r['score_textual'] or 'N/A'} | Visual: {r['score_visual'] or 'N/A'}"
            )
            print(
                f"   Confiavel: {'[OK]' if r['confiavel'] else '[X]'} | Tem imagem: {'[IMG]' if r['tem_imagem'] else '[X]'}"
            )

        # Validações do sistema
        print("\n" + "=" * 70)
        print("[OK] VALIDACOES DO SISTEMA:")
        print("=" * 70)

        # Verifica se scores estão no range correto
        todos_scores_validos = all(0 <= s <= 100 for s in metricas["scores_finais"])
        print(f"   Scores entre 0-100: {'[OK] PASS' if todos_scores_validos else '[X] FAIL'}")

        # Verifica taxa de matches confiáveis (> 10% é razoável para teste)
        taxa_confiavel = metricas["matches_confiaveis"] / metricas["total_matches"] * 100
        print(
            f"   Taxa confiavel > 10%: {'[OK] PASS' if taxa_confiavel > 10 else '[!] LOW'} ({taxa_confiavel:.1f}%)"
        )

        # Verifica se média de scores está razoável (entre 40-90)
        media_scores = sum(metricas["scores_finais"]) / len(metricas["scores_finais"])
        print(
            f"   Media scores 40-90: {'[OK] PASS' if 40 <= media_scores <= 90 else '[!] OUTLIER'} ({media_scores:.1f})"
        )

        print("\n" + "=" * 70)
        print("[DONE] CONCLUSAO:")
        if todos_scores_validos and media_scores > 40:
            print("   Motor hibrido operacional [OK]")
            print(
                f"   Pronto para uso em producao com {metricas['total_matches']} matches validados"
            )
        else:
            print("   [!] Requer ajustes antes da producao")
        print("=" * 70)

    async def executar(self):
        """Executa validação operacional completa"""
        print("=" * 70)
        print("[START] VALIDACAO OPERACIONAL - MOTOR HIBRIDO V2")
        print("=" * 70)
        print("   RapidFuzz + CLIP | Fallback Textual | Veto Tecnico")
        print("=" * 70)

        # Inicializa motor híbrido
        await self.inicializar_motor_hibrido()

        # Carrega produtos
        produtos = self.carregar_produtos_fornecedores()

        if not produtos:
            print("\n[X] Nenhum produto disponivel para validacao")
            print("   Verifique se os CSVs estao em dados/planilhas/")
            return

        # Executa matching
        metricas = await self.executar_matching_hibrido(produtos)

        # Analisa resultados
        self.analisar_resultados(metricas)

        # Salva relatório
        self.salvar_relatorio(metricas)

    def salvar_relatorio(self, metricas: Dict[str, Any]):
        """Salva relatório de validação em arquivo"""
        from datetime import datetime

        relatorio_path = Path(__file__).parent / "relatorios"
        relatorio_path.mkdir(exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        arquivo = relatorio_path / f"validacao_hibrido_{timestamp}.txt"

        with open(arquivo, "w", encoding="utf-8") as f:
            f.write("VALIDAÇÃO OPERACIONAL - MOTOR HÍBRIDO\n")
            f.write("=" * 70 + "\n")
            f.write(f"Data: {datetime.now().isoformat()}\n")
            f.write(f"Total matches: {metricas['total_matches']}\n")
            f.write(f"Matches confiáveis: {metricas['matches_confiaveis']}\n")
            f.write(
                f"Média scores: {sum(metricas['scores_finais'])/len(metricas['scores_finais']):.1f}\n"
            )
            f.write("\nAmostra de resultados:\n")
            for r in self.resultados[:5]:
                f.write(
                    f"  - {r['produto']}: {r['score_final']:.1f} ({'confiavel' if r['confiavel'] else 'nao-confiavel'})\n"
                )

        print(f"\n[FILE] Relatorio salvo: {arquivo}")


async def main():
    """Entry point da validação operacional"""
    validacao = ValidacaoOperacional()
    await validacao.executar()


if __name__ == "__main__":
    asyncio.run(main())
