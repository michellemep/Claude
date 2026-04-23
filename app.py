import io
import os
from datetime import date, datetime

from flask import Flask, render_template, request, send_file, flash, redirect, url_for

import config
from data_reader import load_clients, get_client, load_expenses, get_project_expenses
from pdf_generator import generate_nota_pdf
from merger import get_project_pdfs, merge_pdfs

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'apsis-reembolso-dev')

os.makedirs(config.OUTPUT_DIR, exist_ok=True)


@app.route('/')
def index():
    today = date.today().strftime('%Y-%m-%d')
    return render_template('index.html', today=today)


@app.route('/gerar', methods=['POST'])
def gerar():
    project_num = request.form.get('project_num', '').strip()
    nota_number = request.form.get('nota_number', '').strip()
    issue_date_raw = request.form.get('issue_date', '').strip()

    if not project_num:
        flash('Informe o número do projeto.', 'error')
        return redirect(url_for('index'))

    # Convert date from YYYY-MM-DD (HTML input) to DD/MM/YYYY
    try:
        issue_date = datetime.strptime(issue_date_raw, '%Y-%m-%d').strftime('%d/%m/%Y')
    except ValueError:
        issue_date = date.today().strftime('%d/%m/%Y')

    try:
        clients_df = load_clients(config.CLIENTS_FILE)
        client = get_client(clients_df, project_num)

        expenses_df = load_expenses(config.EXPENSES_FILE)
        expenses = get_project_expenses(expenses_df, project_num)

        nota_data = {
            'project_num': project_num,
            'nota_number': nota_number or '—',
            'issue_date': issue_date,
            'client': client,
            'expenses': expenses,
        }

        nota_pdf = generate_nota_pdf(nota_data, config.COMPANY, config.PAYMENT)

        project_dir = os.path.join(config.PROJECTS_DIR, str(project_num))
        attachments = get_project_pdfs(project_dir)

        if attachments:
            all_pdfs = [nota_pdf] + [pdf_bytes for _, pdf_bytes in attachments]
            final_pdf = merge_pdfs(all_pdfs)
        else:
            final_pdf = nota_pdf

        safe_nota = nota_number.replace('/', '-') if nota_number else 'sd'
        filename = f'nota_{project_num}_{safe_nota}.pdf'

        return send_file(
            io.BytesIO(final_pdf),
            mimetype='application/pdf',
            as_attachment=True,
            download_name=filename,
        )

    except FileNotFoundError as e:
        flash(f'Arquivo não encontrado: {e}', 'error')
    except ValueError as e:
        flash(str(e), 'error')
    except Exception as e:
        flash(f'Erro inesperado: {e}', 'error')

    return redirect(url_for('index'))


if __name__ == '__main__':
    app.run(debug=True, port=5000)
