import unicodedata
import pandas as pd


def _normalize(text):
    """Remove accents and uppercase for fuzzy column matching."""
    return unicodedata.normalize('NFD', str(text)).encode('ascii', 'ignore').decode('ascii').upper().strip()


def _find_col(df, *candidates):
    """Return the actual DataFrame column name that matches any candidate (accent-insensitive)."""
    norm_map = {_normalize(c): c for c in df.columns}
    for candidate in candidates:
        found = norm_map.get(_normalize(candidate))
        if found is not None:
            return found
    return None


def load_clients(filepath):
    df = pd.read_excel(filepath, dtype=str)
    df.columns = [str(c).strip() for c in df.columns]
    return df


def get_client(clients_df, project_num):
    proj_col = _find_col(clients_df, 'PROJETO', 'NÚMERO DO PROJETO', 'NUM PROJETO', 'NO PROJETO')
    if proj_col is None:
        raise ValueError("Coluna PROJETO não encontrada na planilha de clientes.")

    mask = clients_df[proj_col].astype(str).str.strip() == str(project_num).strip()
    rows = clients_df[mask]
    if rows.empty:
        raise ValueError(f"Projeto '{project_num}' não encontrado na planilha de clientes.")

    row = rows.iloc[0].to_dict()

    # Normalize expected keys
    razao_col = _find_col(clients_df, 'RAZÃO SOCIAL', 'RAZAO SOCIAL', 'NOME', 'CLIENTE')
    cnpj_col = _find_col(clients_df, 'CNPJ', 'CPF/CNPJ')
    end_col = _find_col(clients_df, 'ENDEREÇO', 'ENDERECO', 'ENDEREÇO COMPLETO')

    return {
        'RAZÃO SOCIAL': row.get(razao_col, '') if razao_col else '',
        'CNPJ': row.get(cnpj_col, '') if cnpj_col else '',
        'ENDEREÇO': row.get(end_col, '') if end_col else '',
    }


def load_expenses(filepath):
    df = pd.read_excel(filepath)
    df.columns = [str(c).strip() for c in df.columns]
    return df


def get_project_expenses(expenses_df, project_num):
    proj_col = _find_col(expenses_df, 'PROJETO', 'NÚMERO DO PROJETO', 'NUM PROJETO', 'NO PROJETO')
    if proj_col is None:
        raise ValueError("Coluna PROJETO não encontrada na planilha de despesas.")

    mask = expenses_df[proj_col].astype(str).str.strip() == str(project_num).strip()
    rows = expenses_df[mask].copy()
    if rows.empty:
        raise ValueError(f"Nenhuma despesa encontrada para o projeto '{project_num}'.")

    # Normalize column names to expected keys
    col_map = {
        'TÉCNICO': _find_col(rows, 'TÉCNICO', 'TECNICO', 'TÉCNICO(S)', 'NOME DO TÉCNICO'),
        'LOCALIDADE': _find_col(rows, 'LOCALIDADE', 'LOCAL', 'CIDADE'),
        'DATA': _find_col(rows, 'DATA', 'DATA DA DESPESA', 'DATE'),
        'TIPO DE DESPESA': _find_col(rows, 'TIPO DE DESPESA', 'TIPO', 'CATEGORIA'),
        'DESCRIÇÃO': _find_col(rows, 'DESCRIÇÃO', 'DESCRICAO', 'HISTÓRICO', 'HISTORICO', 'DESCRIÇÃO DA DESPESA'),
        'VALOR': _find_col(rows, 'VALOR', 'VALOR (R$)', 'VALOR R$', 'AMOUNT'),
    }

    # Rename to normalized keys for the rest of the app
    rename = {v: k for k, v in col_map.items() if v and v != k}
    if rename:
        rows = rows.rename(columns=rename)

    return rows
