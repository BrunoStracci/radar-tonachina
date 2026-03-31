"""
Emissão automática de Notas Fiscais Eletrônicas via Tiny ERP
"""
import json
from typing import Dict, Optional, Tuple
from datetime import datetime
from tiny_client import TinyClient
from tiny_config import TinyConfig


class TinyNFe:
    """Gerenciamento de Notas Fiscais Eletrônicas no Tiny ERP"""
    
    def __init__(self):
        self.client = TinyClient()
        self.config = TinyConfig()
    
    def emitir_nfe_automatica(
        self,
        pedido_id: Optional[int] = None,
        dados_pedido: Optional[Dict] = None
    ) -> Tuple[bool, Dict]:
        """
        Emite NF-e automaticamente para um pedido
        
        Args:
            pedido_id: ID do pedido no Tiny (se já importado)
            dados_pedido: Dados do pedido se ainda não importado
        
        Returns:
            (sucesso, resultado)
        """
        try:
            # Se temos dados do pedido mas não ID, importa primeiro
            if not pedido_id and dados_pedido:
                importado = self._importar_pedido_para_nfe(dados_pedido)
                if not importado['sucesso']:
                    return False, importado
                pedido_id = importado['pedido_id']
            
            # Prepara dados da NF-e
            dados_nfe = self._montar_dados_nfe(pedido_id, dados_pedido)
            
            # Emite a nota fiscal
            resultado = self.client.emitir_nfe(dados_nfe)
            
            # Verifica se foi bem-sucedido
            retorno = resultado.get('retorno', {})
            if retorno.get('status_processamento') == '3':
                nfe_id = retorno.get('registros', [{}])[0].get('id', 0)
                return True, {
                    'sucesso': True,
                    'nfe_id': nfe_id,
                    'mensagem': 'NF-e emitida com sucesso',
                    'numero': retorno.get('registros', [{}])[0].get('numero', '')
                }
            else:
                return False, {
                    'sucesso': False,
                    'erro': retorno.get('erros', ['Erro desconhecido'])
                }
                
        except Exception as e:
            return False, {
                'sucesso': False,
                'erro': str(e)
            }
    
    def _importar_pedido_para_nfe(self, dados_pedido: Dict) -> Dict:
        """Importa pedido do marketplace para o Tiny antes de emitir NF-e"""
        try:
            # Mapeia dados do marketplace para formato Tiny
            pedido_tiny = {
                'pedido': {
                    'data_pedido': datetime.now().strftime('%d/%m/%Y'),
                    'data_prevista': datetime.now().strftime('%d/%m/%Y'),
                    'cliente': {
                        'nome': dados_pedido.get('cliente', {}).get('nome', 'Consumidor Final'),
                        'cpf_cnpj': dados_pedido.get('cliente', {}).get('cpf_cnpj', ''),
                        'endereco': {
                            'cep': dados_pedido.get('cliente', {}).get('cep', ''),
                            'endereco': dados_pedido.get('cliente', {}).get('endereco', ''),
                            'numero': dados_pedido.get('cliente', {}).get('numero', ''),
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
                                'valor_unitario': item.get('preco', 0)
                            }
                        }
                        for item in dados_pedido.get('itens', [])
                    ],
                    'parcelas': [
                        {
                            'parcela': {
                                'dias': 1,
                                'data': datetime.now().strftime('%d/%m/%Y'),
                                'valor': dados_pedido.get('total', 0),
                                'obs': f"Pedido {dados_pedido.get('marketplace_id', '')}"
                            }
                        }
                    ],
                    'obs': f"Pedido importado automaticamente: {dados_pedido.get('marketplace', '')}"
                }
            }
            
            # Envia para API Tiny
            resultado = self.client.importar_pedido(pedido_tiny)
            
            retorno = resultado.get('retorno', {})
            if retorno.get('status_processamento') == '3':
                pedido_id = retorno.get('registros', [{}])[0].get('id', 0)
                return {'sucesso': True, 'pedido_id': pedido_id}
            else:
                return {'sucesso': False, 'erro': retorno.get('erros', [])}
                
        except Exception as e:
            return {'sucesso': False, 'erro': str(e)}
    
    def _montar_dados_nfe(self, pedido_id: int, dados_pedido: Optional[Dict] = None) -> Dict:
        """Monta estrutura de dados para emissão de NF-e"""
        return {
            'notaFiscal': {
                'tipo': 'N',
                'serie': self.config.SERIE_NFE,
                'numero': '',  # Tiny gera automaticamente
                'data_emissao': datetime.now().strftime('%d/%m/%Y'),
                'data_saida': datetime.now().strftime('%d/%m/%Y'),
                'hora_saida': datetime.now().strftime('%H:%M:%S'),
                'natureza_operacao': self.config.NATUREZA_OPERACAO,
                'finalidade_emissao': '1',  # Normal
                'indicador_inscricao_estadual_destinatario': '9',
                'pedido_id': pedido_id,
                'enviar_email': 'S',
                'observacoes': 'NF-e gerada automaticamente via sistema de arbitragem'
            }
        }
    
    def consultar_status_nfe(self, nfe_id: int) -> Dict:
        """Consulta status atual de uma NF-e emitida"""
        try:
            resultado = self.client.consultar_nfe(nfe_id)
            retorno = resultado.get('retorno', {})
            
            if retorno.get('status_processamento') == '3':
                nfe = retorno.get('nota_fiscal', {})
                return {
                    'sucesso': True,
                    'status': nfe.get('situacao', 'desconhecido'),
                    'numero': nfe.get('numero', ''),
                    'chave_acesso': nfe.get('chave_acesso', ''),
                    'data_emissao': nfe.get('data_emissao', ''),
                    'xml_disponivel': nfe.get('xml', '') != '',
                    'danfe_disponivel': nfe.get('danfe', '') != ''
                }
            else:
                return {
                    'sucesso': False,
                    'erro': retorno.get('erros', ['Não foi possível consultar'])
                }
        except Exception as e:
            return {'sucesso': False, 'erro': str(e)}
    
    def obter_xml_nfe(self, nfe_id: int) -> Tuple[bool, str]:
        """Obtém XML da NF-e para armazenamento"""
        try:
            resultado = self.client.download_xml_nfe(nfe_id)
            retorno = resultado.get('retorno', {})
            
            if retorno.get('status_processamento') == '3':
                xml = retorno.get('xml', '')
                return True, xml
            return False, ''
        except Exception as e:
            return False, str(e)
    
    def obter_danfe(self, nfe_id: int) -> Tuple[bool, bytes]:
        """Obtém PDF do DANFE para impressão/envio"""
        try:
            resultado = self.client.download_danfe(nfe_id)
            retorno = resultado.get('retorno', {})
            
            if retorno.get('status_processamento') == '3':
                pdf_base64 = retorno.get('danfe', '')
                import base64
                pdf = base64.b64decode(pdf_base64)
                return True, pdf
            return False, b''
        except Exception as e:
            return False, str(e).encode()
    
    def cancelar_nfe(self, nfe_id: int, motivo: str) -> Tuple[bool, Dict]:
        """Cancela uma NF-e emitida"""
        try:
            resultado = self.client.cancelar_nfe(nfe_id, motivo)
            retorno = resultado.get('retorno', {})
            
            if retorno.get('status_processamento') == '3':
                return True, {
                    'sucesso': True,
                    'mensagem': 'NF-e cancelada com sucesso'
                }
            else:
                return False, {
                    'sucesso': False,
                    'erro': retorno.get('erros', ['Erro ao cancelar'])
                }
        except Exception as e:
            return False, {'sucesso': False, 'erro': str(e)}
    
    def verificar_nfe_pedido(self, pedido_id: int) -> Optional[Dict]:
        """Verifica se já existe NF-e para um pedido"""
        try:
            resultado = self.client.buscar_nfe_por_pedido(pedido_id)
            retorno = resultado.get('retorno', {})
            
            if retorno.get('status_processamento') == '3':
                notas = retorno.get('notas_fiscais', [])
                if notas:
                    return {
                        'existe': True,
                        'nfe_id': notas[0].get('id'),
                        'numero': notas[0].get('numero'),
                        'status': notas[0].get('situacao')
                    }
            return {'existe': False}
        except:
            return {'existe': False}
