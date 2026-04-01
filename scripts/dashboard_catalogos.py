#!/usr/bin/env python3
"""
Dashboard de tracking de catálogos - Radar Tonachina
"""
import csv
import json
from pathlib import Path
from datetime import datetime

def gerar_dashboard():
    root = Path(r'C:\Users\bruno\CascadeProjects\radar_tonachina')
    rel = root / 'relatorios'
    cat = root / 'dados/catalogos_drive'
    
    # Todos os fornecedores esperados
    fornecedores = [
        'STARTOOLS', 'REDAR', 'LUATEK', 'LEHMOX', 'LUATEK_CUTELARIA',
        'MADE_BASIC', 'DP_LUATEK', 'TABELA_FLASH', 'CATALOGO_LINE',
        'CATALOGO_LINE_VD', 'STARTOOLS_ELETRO', 'CATALOGO_CP25',
        'DOGGO', 'CATALOGO_ATUALIZADO', 'BEG_BAK', 'GPX', 'TOMATE',
        'CLEAR_TECH', 'IMPORIENTE', 'LELONG_ITBLUE', 'ECODA', 'FLASHGOODS'
    ]
    
    # Verificar PDFs na pasta
    pdfs = list(cat.glob('*.pdf'))
    
    # Verificar CSVs processados
    resultados = []
    total_produtos = 0
    
    print('\n' + '='*80)
    print('DASHBOARD DE CATÁLOGOS - RADAR TONACHINA'.center(80))
    print('='*80)
    print(f'Data: {datetime.now().strftime("%d/%m/%Y %H:%M")}')
    print('-'*80)
    
    for forn in fornecedores:
        # Procurar CSV correspondente
        csv_pattern = f'{forn.lower().replace("_", "")}_*.csv'
        csv_files = list(rel.glob(csv_pattern))
        
        if csv_files:
            csv_file = csv_files[0]
            with open(csv_file, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f, delimiter=';')
                produtos = list(reader)
                qtd = len(produtos)
                total_produtos += qtd
                
                if qtd > 0:
                    status = '✅ OK'
                else:
                    status = '❌ FALHA (API)'
                
                resultados.append({'fornecedor': forn, 'status': status, 'produtos': qtd})
                print(f'{status} {forn:25} {qtd:5} produtos')
        else:
            # Verificar se PDF existe
            pdf_match = [p for p in pdfs if forn.lower().replace('_', '') in p.name.lower().replace('_', '').replace('-', '')]
            if pdf_match:
                status = '⏳ PENDENTE (PDF disponível)'
            else:
                status = '⚠️  FALTANDO (sem PDF)'
            
            resultados.append({'fornecedor': forn, 'status': status, 'produtos': 0})
            print(f'{status} {forn:25}     -')
    
    # Resumo
    ok_count = len([r for r in resultados if 'OK' in r['status']])
    falha_count = len([r for r in resultados if 'FALHA' in r['status']])
    pendente_count = len([r for r in resultados if 'PENDENTE' in r['status']])
    faltando_count = len([r for r in resultados if 'FALTANDO' in r['status']])
    
    print('\n' + '='*80)
    print('RESUMO:')
    print(f'  ✅ Processados com sucesso: {ok_count}')
    print(f'  ❌ Falhas (API 429):        {falha_count}')
    print(f'  ⏳ Pendentes (PDF local):   {pendente_count}')
    print(f'  ⚠️  Faltando (sem PDF):     {faltando_count}')
    print(f'  📦 TOTAL DE PRODUTOS:       {total_produtos:,}'.replace(',', '.'))
    print('='*80)
    
    # Salvar JSON
    tracking_file = rel / 'tracking_catalogos.json'
    with open(tracking_file, 'w', encoding='utf-8') as f:
        json.dump({
            'data_atualizacao': datetime.now().isoformat(),
            'resumo': {
                'ok': ok_count,
                'falha': falha_count,
                'pendente': pendente_count,
                'faltando': faltando_count,
                'total_produtos': total_produtos
            },
            'fornecedores': resultados
        }, f, indent=2, ensure_ascii=False)
    
    print(f'\n📊 Tracking salvo: {tracking_file}')
    
    return resultados

if __name__ == '__main__':
    gerar_dashboard()
