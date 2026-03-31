# Configuração Google Drive API - Guia Passo a Passo

## Objetivo
Configurar acesso automatizado ao Google Drive para download e processamento de catálogos PDF sem intervenção manual.

---

## Opção 1: Service Account (Recomendado - Automação Total)

A Service Account é uma "conta de máquina" que acessa o Drive sem precisar de login manual seu.

### Passo 1: Criar Projeto no Google Cloud

1. Acesse: https://console.cloud.google.com/
2. Faça login com sua conta Google
3. Clique no seletor de projeto (topo) → "Novo Projeto"
4. Nomeie: "Tonachina Catalogos" (ou qualquer nome)
5. Clique "Criar"

### Passo 2: Ativar Google Drive API

1. No menu lateral: "APIs e Serviços" → "Biblioteca"
2. Pesquise: "Google Drive API"
3. Clique no resultado e depois "Ativar"

### Passo 3: Criar Service Account

1. Menu lateral: "APIs e Serviços" → "Credenciais"
2. Clique "Criar Credenciais" → "Conta de serviço"
3. Preencha:
   - Nome da conta de serviço: `tonachina-catalogos`
   - ID da conta: (deixe o padrão)
   - Descrição: "Acesso automático a catálogos PDF"
4. Clique "Criar e Continuar"
5. Em "Conceder acesso", selecione: "Leitor" (ou "Proprietário" se precisar modificar)
6. Clique "Continuar" → "Concluir"

### Passo 4: Gerar Chave JSON

1. Na lista de Contas de Serviço, clique em `tonachina-catalogos`
2. Vá na aba "Chaves"
3. Clique "Adicionar Chave" → "Criar nova chave"
4. Selecione tipo: "JSON"
5. Clique "Criar"
6. O arquivo JSON será baixado automaticamente (ex: `tonachina-123456-abcdef.json`)

### Passo 5: Configurar Localmente

1. Crie a pasta de credenciais:
   ```
   C:\Users\bruno\CascadeProjects\radar_tonachina\dados\credenciais
   ```

2. Renomeie o arquivo JSON baixado para:
   ```
   google_drive_credentials.json
   ```

3. Copie para:
   ```
   C:\Users\bruno\CascadeProjects\radar_tonachina\dados\credenciais\google_drive_credentials.json
   ```

### Passo 6: Compartilhar Pasta no Drive

1. Abra o Google Drive no navegador
2. Encontre a pasta "CATÁLOGOS FORNECEDORES"
3. Clique direito → "Compartilhar"
4. Adicione o email da Service Account:
   - O email está no arquivo JSON, campo `client_email`
   - Geralmente formato: `tonachina-catalogos@projeto-123456.iam.gserviceaccount.com`
5. Dê permissão: "Leitor" (pode ver e baixar)
6. Clique "Enviar"

---

## Opção 2: OAuth 2.0 (Login Manual na Primeira Vez)

Use se não quiser criar Service Account, mas requer login manual na primeira execução.

### Passos 1-2
Iguais à Opção 1 (criar projeto e ativar Drive API)

### Passo 3: Criar Credenciais OAuth

1. "APIs e Serviços" → "Credenciais"
2. "Criar Credenciais" → "ID do cliente OAuth"
3. Tipo de aplicativo: "Aplicativo de desktop"
4. Nome: "Tonachina Desktop"
5. Clique "Criar"
6. Clique "Fazer download do JSON"

### Passo 4: Configurar

1. Renomeie para `google_drive_credentials.json`
2. Copie para:
   ```
   C:\Users\bruno\CascadeProjects\radar_tonachina\dados\credenciais\google_drive_credentials.json
   ```

3. Na **primeira execução**, o navegador abrirá pedindo login
4. Após autorizar, um `token.pickle` será salvo automaticamente
5. Execuções futuras não precisam de login

---

## Testar a Configuração

Após configurar, teste com:

```bash
cd C:\Users\bruno\CascadeProjects\radar_tonachina\modulo02_motor_de_busca

# Apenas listar e baixar PDFs
python drive_catalogos.py --download-only

# Pipeline completo (baixa + processa tudo)
python drive_catalogos.py --auto-process
```

---

## Estrutura de Pastas Esperada

```
radar_tonachina/
├── dados/
│   ├── credenciais/
│   │   └── google_drive_credentials.json  ← COLOQUE AQUI
│   │   └── token.pickle                    ← Gerado automaticamente
│   ├── catalogos_drive/                   ← PDFs baixados
│   │   ├── FornecedorA-catalogo.pdf
│   │   └── FornecedorB-catalogo.pdf
│   ├── imagens_pdf/                       ← Imagens recortadas
│   │   └── FornecedorA-catalogo/
│   │       ├── p001_img01.png
│   │       └── p001_img02.png
│   └── cache/
│       └── cache_pdf.db
└── relatorios/
    ├── bmax_2026-03-31.csv
    ├── fornecedorA_2026-03-31.csv
    └── ...
```

---

## Solução de Problemas

### "Permission denied" ou "Access denied"
- Verifique se compartilhou a pasta com o email da Service Account
- Confirme que o email está correto (está no JSON em `client_email`)

### "File not found: google_drive_credentials.json"
- Verifique se o arquivo está no caminho correto
- Confirme o nome exato: `google_drive_credentials.json`

### "Google Drive API has not been used in project"
- No Console Cloud, vá em "APIs e Serviços" → "Biblioteca"
- Procure "Google Drive API" e clique "Ativar"

### Primeira execução OAuth pede login toda vez
- O arquivo `token.pickle` deve ser gerado após a primeira autorização
- Verifique se tem permissão de escrita na pasta `dados/credenciais/`

---

## Agendamento Automático (Windows Task Scheduler)

Para rodar sozinho diariamente/semanalmente:

1. Abra "Agendador de Tarefas" do Windows
2. Crie nova tarefa básica
3. Gatilho: "Diariamente" ou conforme necessidade
4. Ação: "Iniciar um programa"
5. Programa: `C:\Users\bruno\AppData\Local\Programs\Python\Python312\python.exe`
6. Argumentos: `drive_catalogos.py --auto-process`
7. Iniciar em: `C:\Users\bruno\CascadeProjects\radar_tonachina\modulo02_motor_de_busca`

---

## Segurança ⚠️

- **NUNCA** commite `google_drive_credentials.json` no git
- O arquivo está em `.gitignore` por padrão
- Mantenha backups da pasta `dados/credenciais/` em local seguro
- A Service Account tem acesso apenas ao que você compartilhar explicitamente

---

## Pronto!

Após esta configuração, o sistema rodará **100% automatizado**:
1. Conecta no Drive
2. Lista catálogos novos
3. Baixa PDFs
4. Extrai produtos + imagens
5. Gera CSVs prontos para análise

Sem precisar de intervenção manual sua!
