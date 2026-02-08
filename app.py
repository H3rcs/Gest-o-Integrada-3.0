import os
import json
import gspread
from functools import wraps
from oauth2client.service_account import ServiceAccountCredentials
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash

app = Flask(__name__)
app.secret_key = 'chave_super_secreta_gestao_3_0'

# --- CONEXÃO COM GOOGLE SHEETS ---
def conectar_planilha():
    scope = ["https://spreadsheets.google.com/feeds", 'https://www.googleapis.com/auth/spreadsheets',
             "https://www.googleapis.com/auth/drive.file", "https://www.googleapis.com/auth/drive"]
    
    json_creds = os.environ.get("GOOGLE_CREDENTIALS")
    
    if json_creds:
        creds = ServiceAccountCredentials.from_json_keyfile_dict(json.loads(json_creds), scope)
    else:
        creds = ServiceAccountCredentials.from_json_keyfile_name("credentials.json", scope)
        
    client = gspread.authorize(creds)
    return client.open("ALIMENTACAO DASH")

def get_next_id(ws):
    col = ws.col_values(1)
    if len(col) <= 1: return 1
    ids = [int(x) for x in col[1:] if str(x).isdigit()]
    return max(ids) + 1 if ids else 1

# --- DECORATORS DE SEGURANÇA ---
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            if request.path.startswith('/api/'):
                return jsonify({"error": "Unauthorized"}), 401
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            return jsonify({"error": "Unauthorized"}), 401
        if session.get('role') != 'admin':
            return jsonify({"error": "Forbidden - Admin only"}), 403
        return f(*args, **kwargs)
    return decorated_function

# --- PARSER INTELIGENTE ---
def parse_sheet_data(rows, tipo_atividade):
    if not rows: return []
    
    header_idx = -1
    for i, row in enumerate(rows[:20]):
        row_norm = [str(c).strip().upper() for c in row]
        if 'MUNICÍPIO' in row_norm or 'MUNICIPIO' in row_norm:
            header_idx = i
            break
    
    if header_idx == -1: return []

    headers = [str(c).strip().upper() for c in rows[header_idx]]
    data = []

    map_cols = {
        'MUNICÍPIO': 'municipio', 'MUNICIPIO': 'municipio',
        'STATUS': 'status',
        'QTD. ALVOS': 'qtd', 'QTD. PONTOS': 'qtd', 'PONTOS PREVISTOS': 'qtd',
        'QTD. PONTOS REAL': 'qtd_real', 'QTD. ALVOS REAL': 'qtd_real', 'PONTOS EXECUTADOS': 'qtd_real',
        'LÂMPADAS ENCONTRADAS (ESTIMADA)': 'lamp_est', 'LAMPADAS ENCONTRADAS (ESTIMADA)': 'lamp_est',
        'LÂMPADAS ENCONTRADAS (MEDIDAS)': 'lamp_med', 'LAMPADAS ENCONTRADAS (MEDIDAS)': 'lamp_med',
        'PERCENTUAL': 'percentual',
        'QTD. ALVOS FATURAMENTO': 'qtd_fat',
        'FATURADO?': 'faturado', 'FATURADO': 'faturado', 
        'DATA DE INICÍO': 'inicio', 'DATA DE INICIO': 'inicio',
        'DATA DE CONCLUSÃO': 'fim', 'DATA DE CONCLUSAO': 'fim',
        'COLABORADOR(ES)': 'colaborador'
    }

    col_indices = {}
    for k, v in map_cols.items():
        if k in headers: col_indices[v] = headers.index(k)
    
    for row_num, row in enumerate(rows[header_idx+1:], start=header_idx+2):
        idx_mun = col_indices.get('municipio')
        if idx_mun is None or len(row) <= idx_mun or not row[idx_mun]: continue

        item = {'type': tipo_atividade, 'row_number': row_num}
        for key, idx in col_indices.items():
            val = row[idx] if len(row) > idx else ''
            
            if key in ['qtd', 'qtd_real', 'qtd_fat', 'lamp_est', 'lamp_med']:
                try: 
                    clean_val = str(val).replace('.', '').strip()
                    item[key] = int(clean_val) if clean_val else 0
                except: 
                    item[key] = 0
            else:
                item[key] = val
        
        if 'status' not in item or not item['status']: item['status'] = 'A INICIAR'
        if 'qtd' not in item: item['qtd'] = 0
        if 'lamp_est' not in item: item['lamp_est'] = 0
        if 'lamp_med' not in item: item['lamp_med'] = 0
        
        data.append(item)
    return data

# --- ROTAS DE AUTENTICAÇÃO ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user' in session: 
        if session.get('role') in ['user_pi', 'user_ma', 'user_al']: 
            return redirect(url_for('atividades_2026'))
        return redirect(url_for('menu'))

    if request.method == 'POST':
        u = request.form['username']
        p = request.form['password']
        try:
            ws = conectar_planilha().worksheet("Usuarios")
            users = ws.get_all_records()
            user = next((x for x in users if x['username'] == u and str(x['password']) == p), None)
            
            if user:
                session.permanent = True
                session['user'] = user['username']
                session['role'] = user['role'] 
                session['name'] = user['name']
                if user['role'] in ['user_pi', 'user_ma', 'user_al']: 
                    return redirect(url_for('atividades_2026'))
                return redirect(url_for('menu'))
            else:
                flash('Usuário ou senha incorretos!')
        except Exception as e:
            flash(f'Erro no login: {str(e)}')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/')
def home():
    if 'user' not in session: return redirect(url_for('login'))
    if session.get('role') in ['user_pi', 'user_ma', 'user_al']: 
        return redirect(url_for('atividades_2026'))
    return redirect(url_for('menu'))

# --- ROTAS DE PÁGINAS ---
@app.route('/menu')
@login_required
def menu(): 
    if session.get('role') in ['user_pi', 'user_ma', 'user_al']: 
        return redirect(url_for('atividades_2026'))
    return render_template('menu.html')

@app.route('/atividades_2026')
@login_required
def atividades_2026():
    role = session.get('role')
    if role == 'supervisor': return redirect(url_for('menu'))
    return render_template('atividades_2026.html')

@app.route('/dashboard')
@login_required
def dashboard():
    if session.get('role') in ['user_pi', 'user_ma', 'user_al']: 
        return redirect(url_for('atividades_2026'))
    return render_template('dashboard.html')

@app.route('/producao_analistas')
@login_required
def producao(): 
    if session.get('role') in ['user_pi', 'user_ma', 'user_al']: 
        return redirect(url_for('atividades_2026'))
    return render_template('producao.html')

@app.route('/qualidade')
@login_required
def qualidade(): 
    if session.get('role') in ['user_pi', 'user_ma', 'user_al']: 
        return redirect(url_for('atividades_2026'))
    return render_template('qualidade.html')

@app.route('/admin')
@login_required
def admin(): 
    if session.get('role') != 'admin': return redirect(url_for('menu'))
    return render_template('admin.html')

@app.route('/usuarios')
@login_required
def usuarios_page(): 
    if session.get('role') != 'admin': return redirect(url_for('menu'))
    return render_template('usuarios.html')

# --- API: DADOS 2026 ---
@app.route('/api/data_2026')
@login_required
def get_data_2026():
    role = session.get('role')
    if role == 'supervisor': return jsonify({"error": "Forbidden"}), 403
    try:
        sh = conectar_planilha()
        def get_safe(sheet_name, tipo):
            try: return parse_sheet_data(sh.worksheet(sheet_name).get_all_values(), tipo)
            except: return []
        
        payload = {
            "piaui": { 
                "fiscalizacao": get_safe("2026_Piaui_Fisc", "Fiscalização"), 
                "recontagem": get_safe("2026_Piaui_Rec", "Recontagem") 
            },
            "maranhao": { 
                "fiscalizacao": get_safe("2026_Maranhao_Fisc", "Fiscalização") 
            },
            "alagoas": { 
                "recontagem": get_safe("2026_Alagoas_Rec", "Recontagem") 
            }
        }
        
        if role == 'user_pi': payload['maranhao'] = {}; payload['alagoas'] = {}
        elif role == 'user_ma': payload['piaui'] = {}; payload['alagoas'] = {}
        elif role == 'user_al': payload['piaui'] = {}; payload['maranhao'] = {}
        
        return jsonify(payload)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ============================================
# NOVAS APIS DE EDIÇÃO PARA ADMINISTRADORES
# ============================================

@app.route('/api/admin/sheets')
@admin_required
def get_available_sheets():
    """Lista todas as abas disponíveis na planilha"""
    try:
        sh = conectar_planilha()
        sheets = [ws.title for ws in sh.worksheets()]
        return jsonify({"sheets": sheets})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/admin/sheet/<sheet_name>')
@admin_required
def get_sheet_data(sheet_name):
    """Retorna todos os dados de uma aba específica"""
    try:
        sh = conectar_planilha()
        ws = sh.worksheet(sheet_name)
        data = ws.get_all_values()
        return jsonify({
            "sheet_name": sheet_name,
            "headers": data[0] if data else [],
            "rows": data[1:] if len(data) > 1 else [],
            "total_rows": len(data) - 1 if data else 0
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/admin/sheet/<sheet_name>/row/<int:row_num>', methods=['PUT'])
@admin_required
def update_sheet_row(sheet_name, row_num):
    """Atualiza uma linha específica de uma aba"""
    try:
        data = request.json
        sh = conectar_planilha()
        ws = sh.worksheet(sheet_name)
        
        # data deve ser um array com os valores da linha
        if 'values' not in data:
            return jsonify({"error": "Campo 'values' é obrigatório"}), 400
        
        values = data['values']
        
        # Atualiza a linha inteira
        for col_idx, value in enumerate(values, start=1):
            ws.update_cell(row_num, col_idx, value)
        
        return jsonify({
            "status": "success",
            "message": f"Linha {row_num} atualizada com sucesso",
            "sheet": sheet_name
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/admin/sheet/<sheet_name>/cell', methods=['PUT'])
@admin_required
def update_sheet_cell(sheet_name):
    """Atualiza uma célula específica"""
    try:
        data = request.json
        row = data.get('row')
        col = data.get('col')
        value = data.get('value')
        
        if not all([row, col, value is not None]):
            return jsonify({"error": "Campos row, col e value são obrigatórios"}), 400
        
        sh = conectar_planilha()
        ws = sh.worksheet(sheet_name)
        ws.update_cell(row, col, value)
        
        return jsonify({
            "status": "success",
            "message": f"Célula [{row},{col}] atualizada",
            "new_value": value
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/admin/sheet/<sheet_name>/row', methods=['POST'])
@admin_required
def add_sheet_row(sheet_name):
    """Adiciona uma nova linha em uma aba"""
    try:
        data = request.json
        if 'values' not in data:
            return jsonify({"error": "Campo 'values' é obrigatório"}), 400
        
        sh = conectar_planilha()
        ws = sh.worksheet(sheet_name)
        ws.append_row(data['values'])
        
        return jsonify({
            "status": "success",
            "message": "Linha adicionada com sucesso"
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/admin/sheet/<sheet_name>/row/<int:row_num>', methods=['DELETE'])
@admin_required
def delete_sheet_row(sheet_name, row_num):
    """Remove uma linha de uma aba"""
    try:
        sh = conectar_planilha()
        ws = sh.worksheet(sheet_name)
        ws.delete_rows(row_num)
        
        return jsonify({
            "status": "success",
            "message": f"Linha {row_num} removida com sucesso"
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# --- API: EDIÇÃO DE CRONOGRAMA 2026 (Específica) ---
@app.route('/api/admin/cronograma/<estado>/<tipo>/update', methods=['PUT'])
@admin_required
def update_cronograma_item(estado, tipo):
    """Atualiza um item específico do cronograma 2026"""
    try:
        data = request.json
        row_number = data.get('row_number')
        
        if not row_number:
            return jsonify({"error": "row_number é obrigatório"}), 400
        
        # Mapeamento de abas
        sheet_map = {
            'piaui': {
                'fiscalizacao': '2026_Piaui_Fisc',
                'recontagem': '2026_Piaui_Rec'
            },
            'maranhao': {
                'fiscalizacao': '2026_Maranhao_Fisc'
            },
            'alagoas': {
                'recontagem': '2026_Alagoas_Rec'
            }
        }
        
        sheet_name = sheet_map.get(estado, {}).get(tipo)
        if not sheet_name:
            return jsonify({"error": "Estado ou tipo inválido"}), 400
        
        sh = conectar_planilha()
        ws = sh.worksheet(sheet_name)
        
        # Obtém os headers para mapear os campos
        headers = ws.row_values(1)
        headers_upper = [h.strip().upper() for h in headers]
        
        # Mapeamento reverso de campos
        field_to_col = {
            'municipio': ['MUNICÍPIO', 'MUNICIPIO'],
            'status': ['STATUS'],
            'qtd': ['QTD. ALVOS', 'QTD. PONTOS', 'PONTOS PREVISTOS'],
            'qtd_real': ['QTD. PONTOS REAL', 'QTD. ALVOS REAL', 'PONTOS EXECUTADOS'],
            'lamp_est': ['LÂMPADAS ENCONTRADAS (ESTIMADA)', 'LAMPADAS ENCONTRADAS (ESTIMADA)'],
            'lamp_med': ['LÂMPADAS ENCONTRADAS (MEDIDAS)', 'LAMPADAS ENCONTRADAS (MEDIDAS)'],
            'percentual': ['PERCENTUAL'],
            'qtd_fat': ['QTD. ALVOS FATURAMENTO'],
            'faturado': ['FATURADO?', 'FATURADO'],
            'inicio': ['DATA DE INICÍO', 'DATA DE INICIO'],
            'fim': ['DATA DE CONCLUSÃO', 'DATA DE CONCLUSAO'],
            'colaborador': ['COLABORADOR(ES)']
        }
        
        updates = []
        for field, value in data.items():
            if field == 'row_number':
                continue
            
            col_names = field_to_col.get(field, [])
            for col_name in col_names:
                if col_name in headers_upper:
                    col_idx = headers_upper.index(col_name) + 1
                    updates.append((row_number, col_idx, value))
                    break
        
        # Aplica as atualizações
        for row, col, val in updates:
            ws.update_cell(row, col, val)
        
        return jsonify({
            "status": "success",
            "message": f"Item atualizado com sucesso",
            "updates_count": len(updates)
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# --- APIs EXISTENTES (Mantidas) ---
@app.route('/api/qualidade_bi', methods=['GET'])
@login_required
def get_qualidade_bi():
    try:
        sh = conectar_planilha()
        data_censo = []
        data_fisc = []
        try: data_censo = sh.worksheet("Base_Erros").get_all_values()
        except: pass
        try: data_fisc = sh.worksheet("Base_Erros_Fiscalizacao").get_all_values()
        except: pass
        return jsonify({ "censo": data_censo, "fiscalizacao": data_fisc })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/data', methods=['GET'])
@login_required
def get_dashboard_data():
    try:
        sh = conectar_planilha()
        ws_geral = sh.worksheet("Geral")
        records = ws_geral.get_all_values()
        kv = {row[0]: int(row[1]) if row[1].isdigit() else 0 for row in records if len(row) >= 2}
        try: municipios = sh.worksheet("Municipios").get_all_records()
        except: municipios = []

        return jsonify({
            "maranhao": {
                "levantados": kv.get('maranhao_levantados', 0),
                "processados": kv.get('maranhao_processados', 0),
                "segundaInvestidaTotal": kv.get('ma_inv2_total', 0),
                "segundaInvestidaLevantados": kv.get('ma_inv2_lev', 0),
                "segundaInvestidaProcessados": kv.get('ma_inv2_proc', 0),
                "terceiraInvestidaTotal": kv.get('ma_inv3_total', 0),
                "terceiraInvestidaLevantados": kv.get('ma_inv3_lev', 0),
                "terceiraInvestidaProcessados": kv.get('ma_inv3_proc', 0),
                "balsasTotal": kv.get('ma_balsas_total', 0),
                "balsasLevantados": kv.get('ma_balsas_lev', 0),
                "balsasProcessados": kv.get('ma_balsas_proc', 0),
                "imperatrizTotal": kv.get('ma_imp_total', 0),
                "imperatrizLevantados": kv.get('ma_imp_lev', 0),
                "imperatrizProcessados": kv.get('ma_imp_proc', 0),
            },
            "alagoas": {
                "arapiraca": {
                    "total": kv.get('al_ara_total', 0),
                    "totalAntigo": kv.get('al_ara_total_antigo', 0),
                    "levantados": kv.get('al_ara_lev', 0),
                    "processados": kv.get('al_ara_proc', 0)
                },
                "maceio": {
                    "total": kv.get('al_mac_total', 0),
                    "totalAntigo": kv.get('al_mac_total_antigo', 0),
                    "levantados": kv.get('al_mac_lev', 0),
                    "processados": kv.get('al_mac_proc', 0)
                }
            },
            "demanda": {
                "maMetaSetembro": kv.get('dem_ma_meta_set', 0),
                "capacidadeMensalRecontagem": kv.get('dem_cap_rec', 0)
            },
            "meta_recontagem": kv.get('meta_recontagem', 0),
            "recontagem_municipios": municipios
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/data', methods=['POST'])
@login_required
def update_dashboard_data():
    if session.get('role') == 'viewer': return jsonify({"error": "Forbidden"}), 403
    data = request.json
    try:
        sh = conectar_planilha()
        ws = sh.worksheet("Geral")
        updates = [
            ['maranhao_levantados', data['maranhao']['levantados']],
            ['maranhao_processados', data['maranhao']['processados']],
            ['ma_inv2_total', data['maranhao']['segundaInvestidaTotal']],
            ['ma_inv2_lev', data['maranhao']['segundaInvestidaLevantados']],
            ['ma_inv2_proc', data['maranhao']['segundaInvestidaProcessados']],
            ['ma_inv3_total', data['maranhao']['terceiraInvestidaTotal']],
            ['ma_inv3_lev', data['maranhao']['terceiraInvestidaLevantados']],
            ['ma_inv3_proc', data['maranhao']['terceiraInvestidaProcessados']],
            ['ma_balsas_total', data['maranhao']['balsasTotal']],
            ['ma_balsas_lev', data['maranhao']['balsasLevantados']],
            ['ma_balsas_proc', data['maranhao']['balsasProcessados']],
            ['ma_imp_total', data['maranhao']['imperatrizTotal']],
            ['ma_imp_lev', data['maranhao']['imperatrizLevantados']],
            ['ma_imp_proc', data['maranhao']['imperatrizProcessados']],
            ['al_ara_total', data['alagoas']['arapiraca']['total']],
            ['al_ara_total_antigo', data['alagoas']['arapiraca']['totalAntigo']],
            ['al_ara_lev', data['alagoas']['arapiraca']['levantados']],
            ['al_ara_proc', data['alagoas']['arapiraca']['processados']],
            ['al_mac_total', data['alagoas']['maceio']['total']],
            ['al_mac_total_antigo', data['alagoas']['maceio']['totalAntigo']],
            ['al_mac_lev', data['alagoas']['maceio']['levantados']],
            ['al_mac_proc', data['alagoas']['maceio']['processados']],
            ['dem_ma_meta_set', data['demanda']['maMetaSetembro']],
            ['dem_cap_rec', data['demanda']['capacidadeMensalRecontagem']],
            ['meta_recontagem', data['meta_recontagem']]
        ]
        all_values = ws.get_all_values()
        for key, val in updates:
            found = False
            for i, row in enumerate(all_values):
                if row[0] == key:
                    ws.update_cell(i + 1, 2, val)
                    found = True
                    break
            if not found: ws.append_row([key, val])
        return jsonify({"status": "success"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/recontagem/municipios/', methods=['POST'])
@login_required
def add_municipio():
    if session.get('role') == 'viewer': return jsonify({"error": "Forbidden"}), 403
    try:
        data = request.json
        sh = conectar_planilha()
        ws = sh.worksheet("Municipios")
        new_id = get_next_id(ws)
        ws.append_row([new_id, data['nome'], data['nome_exibicao'], data['previsto'], data['levantado'], data['processado']])
        return jsonify({"status": "created"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/recontagem/municipios/<int:id>', methods=['DELETE'])
@login_required
def delete_municipio(id):
    if session.get('role') == 'viewer': return jsonify({"error": "Forbidden"}), 403
    try:
        sh = conectar_planilha()
        ws = sh.worksheet("Municipios")
        cell = ws.find(str(id), in_column=1)
        ws.delete_rows(cell.row)
        return jsonify({"status": "deleted"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/recontagem/municipios/<int:id>', methods=['PUT'])
@login_required
def update_municipio(id):
    if session.get('role') == 'viewer': return jsonify({"error": "Forbidden"}), 403
    try:
        data = request.json
        sh = conectar_planilha()
        ws = sh.worksheet("Municipios")
        cell = ws.find(str(id), in_column=1)
        r = cell.row
        if 'nome_exibicao' in data: ws.update_cell(r, 3, data['nome_exibicao'])
        if 'previsto' in data: ws.update_cell(r, 4, data['previsto'])
        if 'levantado' in data: ws.update_cell(r, 5, data['levantado'])
        if 'processado' in data: ws.update_cell(r, 6, data['processado'])
        return jsonify({"status": "updated"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/users', methods=['GET'])
@admin_required
def get_users():
    try:
        sh = conectar_planilha()
        ws = sh.worksheet("Usuarios")
        return jsonify(ws.get_all_records())
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/users', methods=['POST'])
@admin_required
def add_user():
    try:
        d = request.json
        sh = conectar_planilha()
        ws = sh.worksheet("Usuarios")
        users = ws.get_all_records()
        if any(u['username'] == d['username'] for u in users): 
            return jsonify({"error": "Usuário já existe"}), 400
        new_id = get_next_id(ws)
        ws.append_row([new_id, d['username'], d['password'], d['name'], d['role']])
        return jsonify({"message": "Usuário criado com sucesso"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/users/<int:id>', methods=['PUT'])
@admin_required
def update_user(id):
    try:
        d = request.json
        sh = conectar_planilha()
        ws = sh.worksheet("Usuarios")
        cell = ws.find(str(id), in_column=1)
        r = cell.row
        if 'username' in d: ws.update_cell(r, 2, d['username'])
        if 'password' in d: ws.update_cell(r, 3, d['password'])
        if 'name' in d: ws.update_cell(r, 4, d['name'])
        if 'role' in d: ws.update_cell(r, 5, d['role'])
        return jsonify({"message": "Usuário atualizado"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/users/<int:id>', methods=['DELETE'])
@admin_required
def delete_user(id):
    try:
        sh = conectar_planilha()
        ws = sh.worksheet("Usuarios")
        cell = ws.find(str(id), in_column=1)
        ws.delete_rows(cell.row)
        return jsonify({"message": "Usuário removido"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/users/me')
@login_required
def get_me(): 
    return jsonify({
        "username": session.get('user'),
        "name": session.get('name'),
        "role": session.get('role')
    })

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port, debug=True)