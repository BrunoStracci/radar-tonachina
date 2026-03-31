"""
Gerenciador de Banco de Dados SQLite para Sistema de Arbitragem
Armazena produtos, oportunidades e histórico de preços
"""
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any
import json


class DatabaseManager:
    """
    Gerencia conexão e operações com banco de dados SQLite
    
    Esquema:
    - produtos_fornecedor: Cache de produtos dos fornecedores
    - produtos_marketplace: Cache de produtos dos marketplaces
    - oportunidades: Oportunidades de arbitragem identificadas
    - historico_precos: Variação de preços ao longo do tempo
    - analises: Registro de análises realizadas
    """
    
    def __init__(self, db_path: Optional[str] = None):
        """
        Inicializa gerenciador de banco de dados
        
        Args:
            db_path: Caminho para o arquivo SQLite. Se None, usa padrão.
        """
        if db_path is None:
            # Diretório raiz do projeto
            root_dir = Path(__file__).resolve().parents[3]
            db_path = str(root_dir / "dados" / "cache" / "arbitragem.db")
        
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        self._init_database()
    
    def _get_connection(self) -> sqlite3.Connection:
        """Obtém conexão com o banco de dados"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Permite acesso por nome de coluna
        return conn
    
    def _init_database(self):
        """Inicializa esquema do banco de dados"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Tabela: Produtos dos fornecedores
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS produtos_fornecedor (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                codigo TEXT NOT NULL,
                fornecedor TEXT NOT NULL,
                titulo TEXT,
                preco_custo REAL,
                ean TEXT,
                mpn TEXT,
                marca TEXT,
                peso_kg REAL,
                largura_cm REAL,
                altura_cm REAL,
                profundidade_cm REAL,
                url_imagem TEXT,
                descricao TEXT,
                categoria TEXT,
                estoque_disponivel INTEGER DEFAULT 999,
                quantidade_minima INTEGER DEFAULT 1,
                data_extracao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                data_atualizacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                ativo INTEGER DEFAULT 1,
                UNIQUE(codigo, fornecedor)
            )
        """)
        
        # Tabela: Produtos dos marketplaces
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS produtos_marketplace (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id TEXT NOT NULL,
                marketplace TEXT NOT NULL,
                titulo TEXT,
                preco_venda REAL,
                vendas_totais INTEGER DEFAULT 0,
                estoque_disponivel INTEGER DEFAULT 0,
                avaliacao_media REAL,
                numero_avaliacoes INTEGER DEFAULT 0,
                url TEXT,
                url_imagem TEXT,
                categoria TEXT,
                vendedor_id TEXT,
                vendedor_nome TEXT,
                eh_loja_oficial INTEGER DEFAULT 0,
                data_extracao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                data_atualizacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(item_id, marketplace)
            )
        """)
        
        # Tabela: Oportunidades de arbitragem
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS oportunidades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                codigo_fornecedor TEXT NOT NULL,
                fornecedor TEXT NOT NULL,
                item_id_marketplace TEXT NOT NULL,
                marketplace TEXT NOT NULL,
                margem_bruta REAL,
                margem_liquida REAL,
                score_confianca REAL,
                classificacao TEXT,
                indice_tracao REAL,
                preco_sugerido REAL,
                roi_estimado REAL,
                risco_vazamento TEXT DEFAULT 'BAIXO',
                numero_concorrentes INTEGER DEFAULT 0,
                observacoes TEXT,  -- JSON array
                data_analise TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                viavel INTEGER DEFAULT 1,
                UNIQUE(codigo_fornecedor, fornecedor, item_id_marketplace, marketplace, data_analise)
            )
        """)
        
        # Tabela: Histórico de preços
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS historico_precos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                codigo_produto TEXT NOT NULL,
                fornecedor TEXT,
                tipo_preco TEXT NOT NULL,  -- 'custo' ou 'venda'
                preco REAL NOT NULL,
                marketplace TEXT,  -- NULL se for preço de custo
                data_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Tabela: Análises realizadas
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS analises (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                data_inicio TIMESTAMP,
                data_fim TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                fornecedor TEXT,
                marketplace TEXT,
                total_produtos_analisados INTEGER DEFAULT 0,
                oportunidades_encontradas INTEGER DEFAULT 0,
                margem_media REAL,
                tempo_execucao_segundos REAL,
                parametros TEXT,  -- JSON
                status TEXT DEFAULT 'concluida'
            )
        """)
        
        # Índices para otimização
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_prod_forn_codigo 
            ON produtos_fornecedor(codigo, fornecedor)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_prod_forn_preco 
            ON produtos_fornecedor(preco_custo)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_prod_mp_item 
            ON produtos_marketplace(item_id, marketplace)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_oport_data 
            ON oportunidades(data_analise)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_oport_margem 
            ON oportunidades(margem_liquida)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_historico_produto 
            ON historico_precos(codigo_produto, fornecedor, data_registro)
        """)
        
        conn.commit()
        conn.close()
        print(f"✅ Banco de dados inicializado: {self.db_path}")
    
    # ========== OPERAÇÕES: PRODUTOS FORNECEDOR ==========
    
    def salvar_produto_fornecedor(self, produto: Dict[str, Any]) -> bool:
        """
        Salva ou atualiza produto do fornecedor
        
        Args:
            produto: Dict com dados do produto
        
        Returns:
            True se sucesso
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                INSERT INTO produtos_fornecedor (
                    codigo, fornecedor, titulo, preco_custo, ean, mpn, marca,
                    peso_kg, largura_cm, altura_cm, profundidade_cm,
                    url_imagem, descricao, categoria, estoque_disponivel,
                    quantidade_minima, data_atualizacao
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(codigo, fornecedor) DO UPDATE SET
                    titulo = excluded.titulo,
                    preco_custo = excluded.preco_custo,
                    ean = excluded.ean,
                    mpn = excluded.mpn,
                    marca = excluded.marca,
                    peso_kg = excluded.peso_kg,
                    largura_cm = excluded.largura_cm,
                    altura_cm = excluded.altura_cm,
                    profundidade_cm = excluded.profundidade_cm,
                    url_imagem = excluded.url_imagem,
                    descricao = excluded.descricao,
                    categoria = excluded.categoria,
                    estoque_disponivel = excluded.estoque_disponivel,
                    quantidade_minima = excluded.quantidade_minima,
                    data_atualizacao = excluded.data_atualizacao,
                    ativo = 1
            """, (
                produto.get('codigo'),
                produto.get('fornecedor', 'desconhecido'),
                produto.get('titulo'),
                produto.get('preco_custo', 0),
                produto.get('ean'),
                produto.get('mpn'),
                produto.get('marca'),
                produto.get('peso_kg'),
                produto.get('largura_cm'),
                produto.get('altura_cm'),
                produto.get('profundidade_cm'),
                produto.get('url_imagem'),
                produto.get('descricao'),
                produto.get('categoria'),
                produto.get('estoque_disponivel', 999),
                produto.get('quantidade_minima', 1),
                datetime.now()
            ))
            
            conn.commit()
            return True
            
        except Exception as e:
            print(f"❌ Erro ao salvar produto: {e}")
            return False
        finally:
            conn.close()
    
    def buscar_produto_fornecedor(self, codigo: str, fornecedor: str) -> Optional[Dict]:
        """Busca produto do fornecedor por código"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM produtos_fornecedor
            WHERE codigo = ? AND fornecedor = ? AND ativo = 1
        """, (codigo, fornecedor))
        
        row = cursor.fetchone()
        conn.close()
        
        return dict(row) if row else None
    
    def listar_produtos_fornecedor(
        self, 
        fornecedor: Optional[str] = None,
        categoria: Optional[str] = None,
        min_preco: Optional[float] = None,
        max_preco: Optional[float] = None,
        limit: int = 1000
    ) -> List[Dict]:
        """Lista produtos do fornecedor com filtros"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        query = "SELECT * FROM produtos_fornecedor WHERE ativo = 1"
        params = []
        
        if fornecedor:
            query += " AND fornecedor = ?"
            params.append(fornecedor)
        if categoria:
            query += " AND categoria LIKE ?"
            params.append(f"%{categoria}%")
        if min_preco:
            query += " AND preco_custo >= ?"
            params.append(min_preco)
        if max_preco:
            query += " AND preco_custo <= ?"
            params.append(max_preco)
        
        query += f" ORDER BY data_atualizacao DESC LIMIT {limit}"
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    
    # ========== OPERAÇÕES: OPORTUNIDADES ==========
    
    def salvar_oportunidade(self, oportunidade: Dict[str, Any]) -> bool:
        """Salva oportunidade de arbitragem"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                INSERT INTO oportunidades (
                    codigo_fornecedor, fornecedor, item_id_marketplace, marketplace,
                    margem_bruta, margem_liquida, score_confianca, classificacao,
                    indice_tracao, preco_sugerido, roi_estimado, risco_vazamento,
                    numero_concorrentes, observacoes, viavel
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(codigo_fornecedor, fornecedor, item_id_marketplace, marketplace, data_analise)
                DO UPDATE SET
                    margem_bruta = excluded.margem_bruta,
                    margem_liquida = excluded.margem_liquida,
                    preco_sugerido = excluded.preco_sugerido,
                    roi_estimado = excluded.roi_estimado,
                    observacoes = excluded.observacoes,
                    viavel = excluded.viavel
            """, (
                oportunidade.get('codigo_fornecedor'),
                oportunidade.get('fornecedor'),
                oportunidade.get('item_id_marketplace'),
                oportunidade.get('marketplace'),
                oportunidade.get('margem_bruta'),
                oportunidade.get('margem_liquida'),
                oportunidade.get('score_confianca'),
                oportunidade.get('classificacao'),
                oportunidade.get('indice_tracao'),
                oportunidade.get('preco_sugerido'),
                oportunidade.get('roi_estimado'),
                oportunidade.get('risco_vazamento', 'BAIXO'),
                oportunidade.get('numero_concorrentes', 0),
                json.dumps(oportunidade.get('observacoes', [])),
                1 if oportunidade.get('viavel', True) else 0
            ))
            
            conn.commit()
            return True
            
        except Exception as e:
            print(f"❌ Erro ao salvar oportunidade: {e}")
            return False
        finally:
            conn.close()
    
    def buscar_oportunidades(
        self,
        data_inicio: Optional[str] = None,
        data_fim: Optional[str] = None,
        fornecedor: Optional[str] = None,
        marketplace: Optional[str] = None,
        classificacao: Optional[str] = None,
        margem_minima: Optional[float] = None,
        viavel_only: bool = True,
        limit: int = 1000
    ) -> List[Dict]:
        """Busca oportunidades com filtros"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        query = "SELECT * FROM oportunidades WHERE 1=1"
        params = []
        
        if viavel_only:
            query += " AND viavel = 1"
        if data_inicio:
            query += " AND date(data_analise) >= date(?)"
            params.append(data_inicio)
        if data_fim:
            query += " AND date(data_analise) <= date(?)"
            params.append(data_fim)
        if fornecedor:
            query += " AND fornecedor = ?"
            params.append(fornecedor)
        if marketplace:
            query += " AND marketplace = ?"
            params.append(marketplace)
        if classificacao:
            query += " AND classificacao = ?"
            params.append(classificacao)
        if margem_minima:
            query += " AND margem_liquida >= ?"
            params.append(margem_minima)
        
        query += f" ORDER BY margem_liquida DESC LIMIT {limit}"
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        
        resultados = []
        for row in rows:
            d = dict(row)
            d['observacoes'] = json.loads(d['observacoes']) if d['observacoes'] else []
            resultados.append(d)
        
        return resultados
    
    def estatisticas_oportunidades(self, dias: int = 30) -> Dict:
        """Retorna estatísticas das oportunidades dos últimos N dias"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT 
                COUNT(*) as total,
                AVG(margem_liquida) as margem_media,
                AVG(roi_estimado) as roi_medio,
                COUNT(DISTINCT fornecedor) as fornecedores,
                COUNT(DISTINCT marketplace) as marketplaces,
                COUNT(DISTINCT classificacao) as classificacoes_distintas
            FROM oportunidades
            WHERE date(data_analise) >= date('now', '-{} days')
            AND viavel = 1
        """.format(dias))
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return {
                'total_oportunidades': row['total'] or 0,
                'margem_media': round(row['margem_media'] or 0, 4),
                'roi_medio': round(row['roi_medio'] or 0, 2),
                'fornecedores_unicos': row['fornecedores'] or 0,
                'marketplaces_unicos': row['marketplaces'] or 0,
                'periodo_dias': dias
            }
        return {}
    
    # ========== OPERAÇÕES: HISTÓRICO DE PREÇOS ==========
    
    def registrar_preco(self, codigo: str, preco: float, tipo: str, 
                      fornecedor: Optional[str] = None,
                      marketplace: Optional[str] = None) -> bool:
        """Registra preço no histórico"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                INSERT INTO historico_precos
                (codigo_produto, fornecedor, tipo_preco, preco, marketplace)
                VALUES (?, ?, ?, ?, ?)
            """, (codigo, fornecedor, tipo, preco, marketplace))
            
            conn.commit()
            return True
            
        except Exception as e:
            print(f"❌ Erro ao registrar preço: {e}")
            return False
        finally:
            conn.close()
    
    def obter_variacao_preco(self, codigo: str, fornecedor: str, 
                            dias: int = 30) -> List[Dict]:
        """Obtém histórico de variação de preço de um produto"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM historico_precos
            WHERE codigo_produto = ? AND fornecedor = ?
            AND date(data_registro) >= date('now', '-{} days')
            ORDER BY data_registro ASC
        """.format(dias), (codigo, fornecedor))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    
    def verificar_necessidade_analise(
        self,
        codigo_produto: str,
        fornecedor: str,
        preco_atual: float,
        dias_validade_cache: int = 1
    ) -> tuple[bool, str]:
        """
        Verifica se produto precisa ser reanalisado
        
        Regras:
        1. Se nunca foi analisado → analisar (retorna True)
        2. Se foi analisado hoje E preço não mudou → pular (retorna False)
        3. Se foi analisado hoje E preço mudou → reanalisar (retorna True)
        4. Se última análise tem mais de N dias → reanalisar (retorna True)
        
        Args:
            codigo_produto: Código/SKU do produto
            fornecedor: Nome do fornecedor
            preco_atual: Preço atual do fornecedor
            dias_validade_cache: Quantos dias a análise é válida (padrão: 1 = 1 dia)
        
        Returns:
            Tuple (necessita_analise, motivo)
            - necessita_analise: True se precisa analisar
            - motivo: Explicação da decisão
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Busca última análise deste produto
        cursor.execute("""
            SELECT o.*, pf.preco_custo as preco_ultima_analise
            FROM oportunidades o
            LEFT JOIN produtos_fornecedor pf ON o.codigo_fornecedor = pf.codigo 
                AND o.fornecedor = pf.fornecedor
            WHERE o.codigo_fornecedor = ? AND o.fornecedor = ?
            ORDER BY o.data_analise DESC
            LIMIT 1
        """, (codigo_produto, fornecedor))
        
        ultima_analise = cursor.fetchone()
        
        if not ultima_analise:
            conn.close()
            return True, "Produto nunca analisado"
        
        # Verifica idade da análise
        data_ultima_analise = datetime.fromisoformat(ultima_analise['data_analise'].replace('Z', '+00:00').replace('+00:00', ''))
        dias_desde_analise = (datetime.now() - data_ultima_analise).days
        
        if dias_desde_analise >= dias_validade_cache:
            conn.close()
            return True, f"Última análise há {dias_desde_analise} dias (limite: {dias_validade_cache})"
        
        # Verifica se preço mudou significativamente (> 1% de variação)
        preco_ultima_analise = ultima_analise.get('preco_ultima_analise') or ultima_analise.get('preco_custo', 0)
        
        if preco_ultima_analise and preco_ultima_analise > 0:
            variacao_percentual = abs(preco_atual - preco_ultima_analise) / preco_ultima_analise
            
            if variacao_percentual > 0.01:  # Mais de 1% de variação
                conn.close()
                return True, f"Preço alterado: {preco_ultima_analise:.2f} → {preco_atual:.2f} ({variacao_percentual*100:.1f}%)"
        
        conn.close()
        return False, f"Análise de hoje válida (preço estável em R$ {preco_atual:.2f})"
    
    def analisar_tendencia_preco(self, codigo: str, fornecedor: str,
                                  dias: int = 30) -> Dict:
        """
        Analisa tendência de preço (subindo, descendo, estável)
        
        Returns:
            Dict com tendência, variação percentual, etc.
        """
        historico = self.obter_variacao_preco(codigo, fornecedor, dias)
        
        if len(historico) < 2:
            return {
                'tendencia': 'insuficiente_dados',
                'variacao_percentual': 0,
                'preco_inicial': historico[0]['preco'] if historico else 0,
                'preco_atual': historico[-1]['preco'] if historico else 0,
                'dados_coletados': len(historico)
            }
        
        preco_inicial = historico[0]['preco']
        preco_atual = historico[-1]['preco']
        
        if preco_inicial == 0:
            variacao = 0
        else:
            variacao = (preco_atual - preco_inicial) / preco_inicial
        
        if variacao > 0.05:
            tendencia = 'subindo'
        elif variacao < -0.05:
            tendencia = 'descendo'
        else:
            tendencia = 'estavel'
        
        return {
            'tendencia': tendencia,
            'variacao_percentual': round(variacao * 100, 2),
            'preco_inicial': preco_inicial,
            'preco_atual': preco_atual,
            'dados_coletados': len(historico),
            'preco_minimo': min(h['preco'] for h in historico),
            'preco_maximo': max(h['preco'] for h in historico),
            'melhor_momento_compra': 'agora' if tendencia == 'descendo' else 'aguardar'
        }
    
    # ========== OPERAÇÕES: ANÁLISES ==========
    
    def registrar_analise(self, parametros: Dict[str, Any]) -> int:
        """Registra início de uma análise"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO analises (data_inicio, fornecedor, marketplace, parametros)
            VALUES (?, ?, ?, ?)
        """, (
            datetime.now(),
            parametros.get('fornecedor'),
            parametros.get('marketplace'),
            json.dumps(parametros)
        ))
        
        analise_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return analise_id
    
    def finalizar_analise(self, analise_id: int, resultados: Dict[str, Any]):
        """Atualiza análise com resultados"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE analises SET
                data_fim = ?,
                total_produtos_analisados = ?,
                oportunidades_encontradas = ?,
                margem_media = ?,
                tempo_execucao_segundos = ?,
                status = 'concluida'
            WHERE id = ?
        """, (
            datetime.now(),
            resultados.get('total_produtos', 0),
            resultados.get('oportunidades', 0),
            resultados.get('margem_media', 0),
            resultados.get('tempo_execucao', 0),
            analise_id
        ))
        
        conn.commit()
        conn.close()
    
    # ========== UTILITÁRIOS ==========
    
    def obter_estatisticas_gerais(self) -> Dict:
        """Retorna estatísticas gerais do banco de dados"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        stats = {}
        
        # Total de produtos por fornecedor
        cursor.execute("""
            SELECT fornecedor, COUNT(*) as total 
            FROM produtos_fornecedor 
            WHERE ativo = 1 
            GROUP BY fornecedor
        """)
        stats['produtos_por_fornecedor'] = {row['fornecedor']: row['total'] for row in cursor.fetchall()}
        
        # Total de oportunidades
        cursor.execute("SELECT COUNT(*) as total FROM oportunidades WHERE viavel = 1")
        stats['total_oportunidades'] = cursor.fetchone()['total']
        
        # Total de registros de preço
        cursor.execute("SELECT COUNT(*) as total FROM historico_precos")
        stats['total_registros_preco'] = cursor.fetchone()['total']
        
        # Oportunidades por classificação
        cursor.execute("""
            SELECT classificacao, COUNT(*) as total 
            FROM oportunidades 
            WHERE viavel = 1 
            GROUP BY classificacao
        """)
        stats['oportunidades_por_classificacao'] = {row['classificacao']: row['total'] for row in cursor.fetchall()}
        
        conn.close()
        return stats
    
    def limpar_dados_antigos(self, dias: int = 90):
        """Remove dados antigos para manter banco enxuto"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Marca produtos inativos
        cursor.execute("""
            UPDATE produtos_fornecedor 
            SET ativo = 0 
            WHERE date(data_atualizacao) < date('now', '-{} days')
        """.format(dias))
        
        # Remove histórico de preços antigo
        cursor.execute("""
            DELETE FROM historico_precos 
            WHERE date(data_registro) < date('now', '-{} days')
        """.format(dias))
        
        conn.commit()
        conn.close()
        print(f"🧹 Dados antigos (> {dias} dias) removidos")
