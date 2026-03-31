"""
Importação e gerenciamento de pedidos dos marketplaces
"""
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from tiny_client import TinyClient
from tiny_nfe import TinyNFe


class TinyPedidos:
    """Gerenciamento de pedidos de marketplaces no Tiny ERP"""
    
    def __init__(self):
        self.client = TinyClient()
        self.nfe = TinyNFe()
    
    def processar_novo_pedido(
        self,
        dados_pedido: Dict,
        emitir_nfe: bool = True
    ) -> Dict:
        """
        Processa um novo pedido do marketplace:
        1. Importa para o Tiny
        2. Emite NF-e (se solicitado)
        3. Retorna status completo
        
        Args:
            dados_pedido: Dados do pedido do marketplace
            emitir_nfe: Se deve emitir NF-e automaticamente
        
        Returns:
            Dict com status do processamento
        """
        resultado = {
            'sucesso': False,
            'pedido_importado': False,
            'nfe_emitida': False,
            'pedido_id': None,
            'nfe_id': None,
            'erros': []
        }
        
        try:
            # 1. Importa o pedido para o Tiny
            importacao = self.importar_pedido_marketplace(dados_pedido)
            
            if not importacao['sucesso']:
                resultado['erros'].append(f"Erro ao importar: {importacao.get('erro')}")
                return resultado
            
            resultado['pedido_importado'] = True
            resultado['pedido_id'] = importacao['pedido_id']
            
            # 2. Emite NF-e se solicitado
            if emitir_nfe and importacao.get('pedido_id'):
                nfe_sucesso, nfe_resultado = self.nfe.emitir_nfe_automatica(
                    pedido_id=importacao['pedido_id']
                )
                
                if nfe_sucesso:
                    resultado['nfe_emitida'] = True
                    resultado['nfe_id'] = nfe_resultado.get('nfe_id')
                    resultado['numero_nfe'] = nfe_resultado.get('numero')
                else:
                    resultado['erros'].append(f"Erro NF-e: {nfe_resultado.get('erro')}")
            
            resultado['sucesso'] = resultado['pedido_importado']
            
        except Exception as e:
            resultado['erros'].append(str(e))
        
        return resultado
    
    def importar_pedido_marketplace(self, dados_pedido: Dict) -> Dict:
        """
        Importa pedido do marketplace para o Tiny
        
        Formato esperado de dados_pedido:
        {
            'marketplace': 'shopee|mercadolivre',
            'marketplace_id': 'ID do pedido no marketplace',
            'data': '2024-01-15',
            'cliente': {
                'nome': 'Nome do Cliente',
                'cpf_cnpj': '123.456.789-00',
                'email': 'email@exemplo.com',
                'telefone': '(11) 98765-4321',
                'endereco': 'Rua Exemplo',
                'numero': '123',
                'bairro': 'Centro',
                'cidade': 'São Paulo',
                'uf': 'SP',
                'cep': '01000-000'
            },
            'itens': [
                {
                    'sku': 'COD123',
                    'nome': 'Nome do Produto',
                    'quantidade': 2,
                    'preco': 29.90
                }
            ],
            'total': 59.80,
            'frete': 10.00,
            'desconto': 0.00
        }
        """
        try:
            # Mapeia para formato Tiny
            pedido_tiny = {
                'pedido': {
                    'data_pedido': self._formatar_data(dados_pedido.get('data')),
                    'data_prevista': self._formatar_data(dados_pedido.get('data')),
                    'cliente': {
                        'nome': dados_pedido.get('cliente', {}).get('nome', 'Consumidor Final'),
                        'tipo_pessoa': 'F' if len(dados_pedido.get('cliente', {}).get('cpf_cnpj', '')) <= 14 else 'J',
                        'cpf_cnpj': dados_pedido.get('cliente', {}).get('cpf_cnpj', ''),
                        'email': dados_pedido.get('cliente', {}).get('email', ''),
                        'fone': dados_pedido.get('cliente', {}).get('telefone', ''),
                        'endereco': {
                            'cep': dados_pedido.get('cliente', {}).get('cep', ''),
                            'endereco': dados_pedido.get('cliente', {}).get('endereco', ''),
                            'numero': dados_pedido.get('cliente', {}).get('numero', ''),
                            'complemento': dados_pedido.get('cliente', {}).get('complemento', ''),
                            'bairro': dados_pedido.get('cliente', {}).get('bairro', ''),
                            'cidade': dados_pedido.get('cliente', {}).get('cidade', ''),
                            'uf': dados_pedido.get('cliente', {}).get('uf', ''),
                        }
                    },
                    'itens': [
                        {
                            'item': {
                                'codigo': item.get('sku', ''),
                                'descricao': item.get('nome', ''),
                                'unidade': 'UN',
                                'quantidade': item.get('quantidade', 1),
                                'valor_unitario': item.get('preco', 0),
                                'tipo': 'P',  # Produto
                            }
                        }
                        for item in dados_pedido.get('itens', [])
                    ],
                    'parcelas': [
                        {
                            'parcela': {
                                'dias': 1,
                                'data': self._formatar_data(dados_pedido.get('data')),
                                'valor': dados_pedido.get('total', 0),
                                'obs': f"Pedido {dados_pedido.get('marketplace', '')}"
                            }
                        }
                    ],
                    'obs': f"Pedido importado de {dados_pedido.get('marketplace', '')}: {dados_pedido.get('marketplace_id', '')}",
                    'obs_internas': f"ID original: {dados_pedido.get('marketplace_id', '')}"
                }
            }
            
            # Envia para API
            resultado = self.client.importar_pedido(pedido_tiny)
            retorno = resultado.get('retorno', {})
            
            if retorno.get('status_processamento') == '3':
                pedido_id = retorno.get('registros', [{}])[0].get('id', 0)
                return {
                    'sucesso': True,
                    'pedido_id': pedido_id,
                    'mensagem': 'Pedido importado com sucesso'
                }
            else:
                return {
                    'sucesso': False,
                    'erro': retorno.get('erros', ['Erro desconhecido na importação'])
                }
                
        except Exception as e:
            return {
                'sucesso': False,
                'erro': str(e)
            }
    
    def importar_pedido_shopee(self, pedido_shopee: Dict) -> Dict:
        """
        Importa pedido específico da Shopee
        Converte formato Shopee para formato Tiny
        """
        dados_convertidos = {
            'marketplace': 'shopee',
            'marketplace_id': pedido_shopee.get('order_sn', ''),
            'data': pedido_shopee.get('create_time', ''),
            'cliente': {
                'nome': pedido_shopee.get('recipient_address', {}).get('name', ''),
                'telefone': pedido_shopee.get('recipient_address', {}).get('phone', ''),
                'endereco': pedido_shopee.get('recipient_address', {}).get('full_address', ''),
                # Shopee não fornece CPF por API - usar genérico ou obter via outro meio
                'cpf_cnpj': '000.000.000-00'  # Placeholder
            },
            'itens': [
                {
                    'sku': item.get('item_sku', ''),
                    'nome': item.get('item_name', ''),
                    'quantidade': item.get('model_quantity_purchased', 1),
                    'preco': item.get('model_original_price', 0)
                }
                for item in pedido_shopee.get('item_list', [])
            ],
            'total': pedido_shopee.get('total_amount', 0),
            'frete': pedido_shopee.get('estimated_shipping_fee', 0)
        }
        
        return self.importar_pedido_marketplace(dados_convertidos)
    
    def importar_pedido_mercadolivre(self, pedido_ml: Dict) -> Dict:
        """
        Importa pedido específico do Mercado Livre
        Converte formato ML para formato Tiny
        """
        dados_convertidos = {
            'marketplace': 'mercadolivre',
            'marketplace_id': pedido_ml.get('id', ''),
            'data': pedido_ml.get('date_created', ''),
            'cliente': {
                'nome': f"{pedido_ml.get('buyer', {}).get('first_name', '')} {pedido_ml.get('buyer', {}).get('last_name', '')}".strip(),
                'cpf_cnpj': pedido_ml.get('buyer', {}).get('billing_info', {}).get('doc_number', ''),
                'email': pedido_ml.get('buyer', {}).get('email', ''),
                'telefone': pedido_ml.get('buyer', {}).get('phone', {}).get('number', ''),
                # ML fornece endereço em formato diferente
                'endereco': pedido_ml.get('shipping_address', {}).get('address_line', ''),
                'cidade': pedido_ml.get('shipping_address', {}).get('city', {}).get('name', ''),
                'uf': pedido_ml.get('shipping_address', {}).get('state', {}).get('id', ''),
                'cep': pedido_ml.get('shipping_address', {}).get('zip_code', '')
            },
            'itens': [
                {
                    'sku': item.get('item', {}).get('seller_sku', ''),
                    'nome': item.get('item', {}).get('title', ''),
                    'quantidade': item.get('quantity', 1),
                    'preco': item.get('unit_price', 0)
                }
                for item in pedido_ml.get('order_items', [])
            ],
            'total': pedido_ml.get('total_amount', 0),
            'frete': pedido_ml.get('shipping', {}).get('cost', 0)
        }
        
        return self.importar_pedido_marketplace(dados_convertidos)
    
    def listar_pedidos_pendentes_nfe(
        self,
        data_inicial: Optional[str] = None,
        data_final: Optional[str] = None
    ) -> List[Dict]:
        """
        Lista pedidos que ainda não têm NF-e emitida
        Útil para processamento em lote
        """
        try:
            # Busca pedidos no período
            resultado = self.client.buscar_pedidos(
                data_inicial=data_inicial,
                data_final=data_final,
                situacao='finalizado'  # Apenas pedidos finalizados/pagos
            )
            
            retorno = resultado.get('retorno', {})
            if retorno.get('status_processamento') != '3':
                return []
            
            pedidos = retorno.get('pedidos', [])
            pendentes = []
            
            for pedido in pedidos:
                pedido_id = pedido.get('pedido', {}).get('id', 0)
                
                # Verifica se já tem NF-e
                verificacao = self.nfe.verificar_nfe_pedido(pedido_id)
                
                if not verificacao.get('existe', False):
                    pendentes.append({
                        'pedido_id': pedido_id,
                        'numero': pedido.get('pedido', {}).get('numero', ''),
                        'cliente': pedido.get('pedido', {}).get('cliente', {}).get('nome', ''),
                        'valor': pedido.get('pedido', {}).get('total_pedido', 0),
                        'data': pedido.get('pedido', {}).get('data_pedido', '')
                    })
            
            return pendentes
            
        except Exception as e:
            print(f"Erro ao listar pedidos pendentes: {e}")
            return []
    
    def processar_lote_pedidos(
        self,
        pedidos: List[Dict],
        emitir_nfe: bool = True
    ) -> Dict:
        """
        Processa múltiplos pedidos em lote
        Retorna relatório de sucesso/falha
        """
        resultados = {
            'total': len(pedidos),
            'sucesso': 0,
            'falha': 0,
            'detalhes': []
        }
        
        for pedido in pedidos:
            resultado = self.processar_novo_pedido(pedido, emitir_nfe)
            
            if resultado['sucesso']:
                resultados['sucesso'] += 1
            else:
                resultados['falha'] += 1
            
            resultados['detalhes'].append({
                'marketplace_id': pedido.get('marketplace_id', ''),
                'sucesso': resultado['sucesso'],
                'pedido_id': resultado.get('pedido_id'),
                'nfe_id': resultado.get('nfe_id'),
                'erros': resultado.get('erros', [])
            })
        
        return resultados
    
    def _formatar_data(self, data: Optional[str]) -> str:
        """Formata data para padrão Tiny (DD/MM/YYYY)"""
        if not data:
            return datetime.now().strftime('%d/%m/%Y')
        
        try:
            # Tenta diferentes formatos
            for fmt in ['%Y-%m-%d', '%d/%m/%Y', '%Y-%m-%d %H:%M:%S']:
                try:
                    dt = datetime.strptime(data[:10], fmt)
                    return dt.strftime('%d/%m/%Y')
                except:
                    continue
            return datetime.now().strftime('%d/%m/%Y')
        except:
            return datetime.now().strftime('%d/%m/%Y')
