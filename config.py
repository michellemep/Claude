import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ── Caminhos dos arquivos ──────────────────────────────────────────
PROJECTS_DIR = os.path.join(BASE_DIR, 'projetos')       # pasta raiz com as subpastas de projeto
CLIENTS_FILE = os.path.join(BASE_DIR, 'clientes.xlsx')  # planilha de clientes
EXPENSES_FILE = os.path.join(BASE_DIR, 'despesas.xlsx') # planilha de despesas
OUTPUT_DIR = os.path.join(BASE_DIR, 'notas_geradas')

# ── Dados da empresa emissora ──────────────────────────────────────
COMPANY = {
    'NAME': 'APSIS CONSULTORIA EMPRESARIAL LTDA',
    'CNPJ': '27.281.922/0001-70',
    'MUNIC_CODE': '0.380.652-9',
    'ADDRESS': 'Rua do Passeio, 62 - 6° andar - Centro - CEP: 20.021-290',
    'CITY_STATE': 'Rio de Janeiro - RJ',
    'PHONE': '+55 21 2212-6650',
    'LOGO_PATH': os.path.join(BASE_DIR, 'static', 'logo.png'),
}

# ── Dados bancários para pagamento ────────────────────────────────
PAYMENT = {
    'BANK_NAME': 'Banco Itaú',
    'BANK_CODE': '341',
    'AGENCY': '8310',
    'ACCOUNT': '66128-7',
    'PIX_KEY': '27.281.922/0001-70',
}

# ── Categorias de despesa (devem coincidir com os valores da coluna TIPO DE DESPESA)
# A última categoria captura tudo que não se encaixar nas anteriores
EXPENSE_CATEGORIES = ['Alimentação', 'Locomoção', 'Hospedagem', 'Despesas diversas']
