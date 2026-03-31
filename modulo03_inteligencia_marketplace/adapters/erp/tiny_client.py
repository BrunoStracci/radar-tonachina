"""
Cliente HTTP para API Tiny ERP
"""
import requests
import time
from typing import Dict, Optional, Any
from tiny_config import TinyConfig


class TinyClient:
    """Cliente HTTP para integração com Tiny ERP API"""
    
    def __init__(self):
        self.config = TinyConfig()
        self.base_url = self.config.get_base_url()
        self.token = self.config.API_TOKEN
        self.session = requests.Session()
        
        # Headers padrão
        self.session.headers.update({
            'Content-Type': 'application/x-www-form-urlencoded',
            'Accept': 'application/json'
        })
    
    def _make_request(
        self, 
        method: str, 
        endpoint: str, 
        params: Optional[Dict] = None,
        data: Optional[Dict] = None,
        retries: int = 3
    ) -> Dict[str, Any]:
        """
        Faz requisição à API Tiny com retry automático
        
        Args:
            method: HTTP method (GET, POST, etc)
            endpoint: Endpoint da API (ex: 'produtos.pesquisa')
            params: Parâmetros da URL
            data: Dados do formulário
            retries: Número de tentativas em caso de erro
        
        Returns:
            Resposta JSON da API
        """
        url = f"{self.base_url}/{endpoint}"
        
        # Adiciona token aos parâmetros
        request_params = params or {}
        request_params['token'] = self.token
        request_params['formato'] = 'json'
        
        for attempt in range(retries):
            try:
                if method.upper() == 'GET':
                    response = self.session.get(url, params=request_params, timeout=30)
                else:
                    response = self.session.post(url, params=request_params, data=data, timeout=30)
                
                response.raise_for_status()
                return response.json()
                
            except requests.exceptions.RequestException as e:
                if attempt == retries - 1:
                    raise Exception(f"Erro na requisição Tiny API: {e}")
                time.sleep(2 ** attempt)  # Backoff exponencial
        
        return {}
    
    def testar_conexao(self) -> bool:
        """Testa se a conexão com a API está funcionando"""
        try:
            # Tenta buscar um produto (endpoint simples)
            resultado = self._make_request('GET', 'produtos.pesquisa', {'pesquisa': 'teste'})
            return resultado.get('retorno', {}).get('status_processamento') == '3'
        except Exception as e:
            print(f"❌ Erro de conexão: {e}")
            return False
    
    # ========== PRODUTOS ==========
    
    def buscar_produtos(self, pesquisa: str = "", limit: int = 100) -> Dict:
        """Busca produtos no Tiny"""
        return self._make_request('GET', 'produtos.pesquisa', {
            'pesquisa': pesquisa,
            'limite': limit
        })
    
    def obter_produto(self, id_produto: int) -> Dict:
        """Obtém detalhes de um produto específico"""
        return self._make_request('GET', 'produto.obter', {'id': id_produto})
    
    # ========== PEDIDOS ==========
    
    def buscar_pedidos(
        self, 
        data_inicial: Optional[str] = None,
        data_final: Optional[str] = None,
        situacao: Optional[str] = None,
        limit: int = 100
    ) -> Dict:
        """Busca pedidos/vendas no Tiny"""
        params = {'limite': limit}
        if data_inicial:
            params['dataInicial'] = data_inicial
        if data_final:
            params['dataFinal'] = data_final
        if situacao:
            params['situacao'] = situacao
        
        return self._make_request('GET', 'pedidos.pesquisa', params)
    
    def obter_pedido(self, id_pedido: int) -> Dict:
        """Obtém detalhes de um pedido"""
        return self._make_request('GET', 'pedido.obter', {'id': id_pedido})
    
    def importar_pedido(self, dados_pedido: Dict) -> Dict:
        """Importa um pedido para o Tiny (vinda de marketplace)"""
        return self._make_request('POST', 'pedido.incluir', data={
            'pedido': str(dados_pedido)
        })
    
    # ========== NOTAS FISCAIS ==========
    
    def emitir_nfe(self, dados_nfe: Dict) -> Dict:
        """Emite nota fiscal eletrônica"""
        return self._make_request('POST', 'nota.fiscal.incluir', data={
            'notaFiscal': str(dados_nfe)
        })
    
    def consultar_nfe(self, id_nota: int) -> Dict:
        """Consulta status de uma NF-e"""
        return self._make_request('GET', 'nota.fiscal.obter', {'id': id_nota})
    
    def buscar_nfe_por_pedido(self, id_pedido: int) -> Dict:
        """Busca NF-e associada a um pedido"""
        return self._make_request('GET', 'notas.fiscais.pesquisa', {
            'idPedido': id_pedido
        })
    
    def cancelar_nfe(self, id_nota: int, motivo: str) -> Dict:
        """Solicita cancelamento de NF-e"""
        return self._make_request('POST', 'nota.fiscal.cancelar', data={
            'id': id_nota,
            'motivo': motivo
        })
    
    def download_xml_nfe(self, id_nota: int) -> Dict:
        """Download do XML da NF-e"""
        return self._make_request('GET', 'nota.fiscal.xml', {'id': id_nota})
    
    def download_danfe(self, id_nota: int) -> Dict:
        """Download do DANFE (PDF)"""
        return self._make_request('GET', 'nota.fiscal.danfe', {'id': id_nota})
    
    # ========== CLIENTES ==========
    
    def buscar_clientes(self, pesquisa: str = "", limit: int = 100) -> Dict:
        """Busca clientes cadastrados"""
        return self._make_request('GET', 'contatos.pesquisa', {
            'pesquisa': pesquisa,
            'tipo': 'cliente',
            'limite': limit
        })
    
    def obter_cliente(self, id_cliente: int) -> Dict:
        """Obtém dados de um cliente"""
        return self._make_request('GET', 'contato.obter', {'id': id_cliente})
    
    def cadastrar_cliente(self, dados_cliente: Dict) -> Dict:
        """Cadastra novo cliente"""
        return self._make_request('POST', 'contato.incluir', data={
            'contato': str(dados_cliente)
        })
