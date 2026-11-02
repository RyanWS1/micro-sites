import sys
import os
import json
import time
import re
import sqlite3
import threading
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from datetime import datetime

DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'radar.db')
PORT = 8099

CATEGORIES = {
    'rescisao': {
        'label': 'Rescisão CLT',
        'badge_color': '#3b82f6',
        'keywords': [
            'rescisao', 'rescisão', 'pedi demissao', 'pedir demissao', 'pedir as contas',
            'pedi as contas', 'fui demitido', 'demissao sem justa causa', 'sem justa causa',
            'justa causa', 'aviso previo', 'aviso prévio', 'acordo mútuo', 'acordo mutuo',
            'trct', 'saldo de salario', 'saldo de salário', 'homologação', 'homologacao',
            'aviso indenizado', 'rescisao indireta', 'rescisão indireta', 'sair do meu emprego',
            'sair do emprego'
        ],
        'link': 'https://facilit.online/rescisao/',
        'reply': (
            "Passei por uma situação bem parecida no meu último emprego. Pelas regras da CLT, você tem direito ao saldo de dias trabalhados, 13º proporcional e férias proporcionais + 1/3 (além da multa do FGTS se for sem justa causa ou rescisão indireta). "
            "Para não ser passado para trás pelos números do RH, dá uma conferida nessa calculadora gratuita: https://facilit.online/rescisao/ (ela já detalha todas as verbas rescisórias certinho)."
        )
    },
    'fgts': {
        'label': 'FGTS e Multa',
        'badge_color': '#10b981',
        'keywords': [
            'fgts', 'multa de 40', 'multa 40', 'saque aniversario', 'saque-aniversário',
            'saldo fgts', 'deposito fgts', 'depósito fgts', 'caixa fgts', '40% do fgts'
        ],
        'link': 'https://facilit.online/fgts/',
        'reply': (
            "Sobre o FGTS, vale a pena checar o extrato e a multa rescisória direto no aplicativo antes de homologar a rescisão. "
            "Se quiser simular o valor acumulado dos depósitos e a multa de 40%, dá para simular gratuitamente aqui: https://facilit.online/fgts/"
        )
    },
    'ferias': {
        'label': 'Férias CLT',
        'badge_color': '#f59e0b',
        'keywords': [
            'ferias', 'férias', 'abono pecuniario', 'abono pecuniário', 'vender ferias',
            'vender férias', '1/3 de ferias', 'terço constitucional', 'ferias vencidas',
            'férias vencidas', 'ferias proporcionais', 'férias proporcionais'
        ],
        'link': 'https://facilit.online/ferias/',
        'reply': (
            "Na CLT, as férias contam com o adicional constitucional de 1/3 obrigatório e você tem direito a converter até 10 dias em abono pecuniário (vender 1/3). "
            "Dá para ver os valores líquidos estimados e os descontos de folha aqui: https://facilit.online/ferias/"
        )
    },
    'seguro': {
        'label': 'Seguro-Desemprego',
        'badge_color': '#8b5cf6',
        'keywords': [
            'seguro desemprego', 'seguro-desemprego', 'parcelas seguro', 'dar entrada no seguro',
            'solicitar seguro desemprego'
        ],
        'link': 'https://facilit.online/seguro-desemprego/',
        'reply': (
            "A quantidade de parcelas e o valor do seguro-desemprego variam conforme o tempo trabalhado nos últimos meses e a média salarial. "
            "Você pode calcular as parcelas estimadas diretamente por aqui: https://facilit.online/seguro-desemprego/"
        )
    },
    'decimo': {
        'label': '13º Salário',
        'badge_color': '#ec4899',
        'keywords': [
            'decimo terceiro', 'décimo terceiro', '13 salario', '13º salario',
            '13 proporcional', '13º proporcional', 'primeira parcela do 13'
        ],
        'link': 'https://facilit.online/13-proporcional/',
        'reply': (
            "O 13º é proporcional aos meses trabalhados no ano corrente (trabalhar 15 dias ou mais no mês já garante 1 avo). "
            "Dá para ver a estimativa líquida com adiantamento e desconto de INSS nessa ferramenta: https://facilit.online/13-proporcional/"
        )
    },
    'inss': {
        'label': 'INSS e Salário',
        'badge_color': '#06b6d4',
        'keywords': [
            'desconto inss', 'desconto do inss', 'salario liquido', 'salário líquido',
            'tabela inss', 'irrf folha', 'holerite', 'desconto em folha', 'desconto no salario',
            'desconto no salário', 'pjtizado', 'pj ou clt'
        ],
        'link': 'https://facilit.online/inss/',
        'reply': (
            "O cálculo do desconto do INSS segue alíquotas progressivas por faixa salarial. "
            "Se quiser conferir se o desconto do seu contracheque/holerite está correto ou simular o salário líquido: https://facilit.online/inss/"
        )
    }
}

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS posts (
            id TEXT PRIMARY KEY,
            subreddit TEXT,
            title TEXT,
            author TEXT,
            url TEXT,
            content TEXT,
            category TEXT,
            keywords TEXT,
            suggested_reply TEXT,
            detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT DEFAULT 'new'
        )
    ''')
    conn.commit()
    conn.close()

def scan_sources():
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Iniciando varredura contínua do radar...", flush=True)
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    new_count = 0

    queries = [
        'site:reddit.com/r/antitrampo (demissao OR rescisao OR ferias OR fgts OR salario) when:7d',
        'site:reddit.com/r/ConselhosLegais (trabalhista OR demissao OR rescisao OR ferias OR fgts OR aviso) when:7d',
        'site:reddit.com/r/brasil (demissao OR rescisao OR CLT OR ferias OR fgts) when:7d'
    ]

    for q in queries:
        try:
            encoded_q = urllib.parse.quote(q)
            url = f"https://news.google.com/rss/search?q={encoded_q}&hl=pt-BR&gl=BR&ceid=BR:pt-419"
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
            with urllib.request.urlopen(req, timeout=12) as resp:
                raw = resp.read()
                root = ET.fromstring(raw)
                items = root.findall('.//item')

                for it in items:
                    raw_title = it.find('title').text or ''
                    clean_title = re.sub(r'\s*-\s*Reddit.*$', '', raw_title, flags=re.IGNORECASE).strip()
                    guid = it.find('guid').text or clean_title
                    link = it.find('link').text or ''
                    pub_date = it.find('pubDate').text or ''
                    desc = it.find('description').text or ''
                    clean_desc = re.sub(r'<[^>]+>', ' ', desc).strip()

                    c.execute('SELECT 1 FROM posts WHERE id = ? OR title = ?', (guid, clean_title))
                    if c.fetchone():
                        continue

                    sub = 'antitrampo' if 'antitrampo' in q else 'ConselhosLegais' if 'ConselhosLegais' in q else 'brasil'

                    full_text = f"{clean_title} {clean_desc}".lower()
                    matched_categories = []
                    all_matched_keywords = []

                    for cat_key, cat_data in CATEGORIES.items():
                        matches = [kw for kw in cat_data['keywords'] if kw in full_text]
                        if matches:
                            matched_categories.append((cat_key, len(matches)))
                            all_matched_keywords.extend(matches)

                    if matched_categories:
                        matched_categories.sort(key=lambda x: x[1], reverse=True)
                        best_cat = matched_categories[0][0]
                        cat_info = CATEGORIES[best_cat]

                        c.execute('''
                            INSERT INTO posts (id, subreddit, title, author, url, content, category, keywords, suggested_reply, status)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'new')
                        ''', (
                            guid,
                            sub,
                            clean_title,
                            'Usuário Reddit',
                            link,
                            clean_desc[:500],
                            best_cat,
                            ', '.join(set(all_matched_keywords)),
                            cat_info['reply']
                        ))
                        new_count += 1
            time.sleep(1)
        except Exception as e:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Erro na query '{q[:30]}...':", e, flush=True)

    conn.commit()
    conn.close()
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Varredura concluída! Novos posts adicionados: {new_count}", flush=True)

def background_loop():
    while True:
        try:
            scan_sources()
        except Exception as e:
            print("Erro no background_loop:", e, flush=True)
        time.sleep(180) # a cada 3 minutos

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Facilit Sentinel Radar — Monitor Trabalhista Reddit</title>
  <style>
    :root {
      --bg: #0b0f17;
      --surface: #141b26;
      --border: #232d3d;
      --text: #cbd5e1;
      --text-muted: #64748b;
      --heading: #f8fafc;
      --accent: #d89a28;
      --primary: #3b82f6;
      --primary-hover: #2563eb;
      --success: #10b981;
      --danger: #ef4444;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.6;
      padding: 24px;
    }
    .container { max-width: 1100px; margin: 0 auto; }
    header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding-bottom: 20px;
      border-bottom: 1px solid var(--border);
      margin-bottom: 24px;
      flex-wrap: wrap;
      gap: 16px;
    }
    .brand h1 { font-size: 22px; color: var(--heading); display: flex; align-items: center; gap: 10px; }
    .brand p { font-size: 13px; color: var(--text-muted); margin-top: 3px; }
    .radar-pulse {
      width: 12px; height: 12px; border-radius: 50%; background: #10b981;
      display: inline-block; box-shadow: 0 0 12px #10b981;
      animation: pulse 1.8s infinite;
    }
    @keyframes pulse {
      0% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.7); }
      70% { transform: scale(1.1); box-shadow: 0 0 0 8px rgba(16, 185, 129, 0); }
      100% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(16, 185, 129, 0); }
    }
    .stats-bar {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 14px;
      margin-bottom: 24px;
    }
    .stat-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 16px 20px;
    }
    .stat-card .label { font-size: 12px; color: var(--text-muted); text-transform: uppercase; font-weight: 600; }
    .stat-card .val { font-size: 26px; font-weight: bold; color: var(--heading); margin-top: 4px; }
    
    .controls {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 20px;
      flex-wrap: wrap;
      gap: 12px;
    }
    .filters { display: flex; gap: 8px; flex-wrap: wrap; }
    .filter-btn {
      background: var(--surface);
      border: 1px solid var(--border);
      color: var(--text);
      padding: 6px 14px;
      border-radius: 6px;
      font-size: 13px;
      cursor: pointer;
      transition: all 0.2s;
    }
    .filter-btn:hover, .filter-btn.active {
      background: var(--primary);
      color: #fff;
      border-color: var(--primary);
    }
    .btn-action {
      background: var(--primary);
      color: #fff;
      border: none;
      padding: 8px 18px;
      border-radius: 6px;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      transition: background 0.2s;
    }
    .btn-action:hover { background: var(--primary-hover); }
    
    .feed { display: flex; flex-direction: column; gap: 18px; }
    .post-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 20px;
      transition: border-color 0.2s;
    }
    .post-card:hover { border-color: #3b82f6; }
    .post-card.replied { opacity: 0.55; }
    .post-header {
      display: flex;
      align-items: center;
      gap: 10px;
      margin-bottom: 10px;
      flex-wrap: wrap;
    }
    .sub-badge {
      background: #1e293b;
      border: 1px solid #334155;
      color: #60a5fa;
      font-size: 12px;
      padding: 3px 10px;
      border-radius: 6px;
      font-weight: 600;
    }
    .cat-badge {
      font-size: 11px;
      font-weight: 600;
      padding: 3px 10px;
      border-radius: 6px;
      color: #fff;
    }
    .post-meta { font-size: 12px; color: var(--text-muted); }
    .post-title { font-size: 18px; font-weight: 600; color: var(--heading); margin-bottom: 10px; }
    .post-body { font-size: 14px; color: var(--text); margin-bottom: 14px; background: #0b0f17; padding: 12px; border-radius: 6px; border: 1px solid #1e293b; }
    .keywords-list { display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 16px; }
    .kw-pill { background: #1e293b; color: #94a3b8; font-size: 11px; padding: 2px 8px; border-radius: 4px; border: 1px solid #334155; }
    
    .reply-box {
      background: #0d1e38;
      border: 1px solid #1e40af;
      border-radius: 8px;
      padding: 14px;
      margin-bottom: 16px;
    }
    .reply-label { font-size: 12px; font-weight: bold; color: #93c5fd; margin-bottom: 8px; display: flex; justify-content: space-between; align-items: center; }
    .reply-text { font-size: 13.5px; color: #e0f2fe; }
    
    .actions-row {
      display: flex;
      gap: 10px;
      align-items: center;
      flex-wrap: wrap;
    }
    .btn-secondary {
      background: #1e293b;
      border: 1px solid var(--border);
      color: var(--text);
      padding: 7px 14px;
      border-radius: 6px;
      font-size: 13px;
      cursor: pointer;
      transition: all 0.15s;
    }
    .btn-secondary:hover { background: #334155; color: #fff; }
    .btn-reddit {
      background: #ff4500;
      color: #fff;
      border: none;
      padding: 7px 16px;
      border-radius: 6px;
      font-size: 13px;
      font-weight: 600;
      text-decoration: none;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      transition: background 0.15s;
    }
    .btn-reddit:hover { background: #e03d00; }
    .empty-state { text-align: center; padding: 80px 20px; color: var(--text-muted); }
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div class="brand">
        <h1><span class="radar-pulse"></span> Facilit Sentinel Radar</h1>
        <p>Monitor contínuo em tempo real de dúvidas trabalhistas no Reddit (r/antitrampo, r/ConselhosLegais, r/brasil)</p>
      </div>
      <div>
        <button class="btn-action" onclick="triggerScan()">🔄 Escanear Agora</button>
      </div>
    </header>

    <div class="stats-bar">
      <div class="stat-card">
        <div class="label">Novas Oportunidades</div>
        <div class="val" id="stat-new" style="color: #60a5fa;">0</div>
      </div>
      <div class="stat-card">
        <div class="label">Respondidos</div>
        <div class="val" id="stat-replied" style="color: #10b981;">0</div>
      </div>
      <div class="stat-card">
        <div class="label">Total Rastreado</div>
        <div class="val" id="stat-total">0</div>
      </div>
      <div class="stat-card">
        <div class="label">Status do Radar</div>
        <div class="val" style="color: #10b981; font-size: 16px; margin-top: 10px;">Ativo 24/7 (Linux)</div>
      </div>
    </div>

    <div class="controls">
      <div class="filters" id="status-filters">
        <button class="filter-btn active" onclick="setFilter('status', 'new')">Novos</button>
        <button class="filter-btn" onclick="setFilter('status', 'replied')">Respondidos</button>
        <button class="filter-btn" onclick="setFilter('status', 'dismissed')">Descartados</button>
        <button class="filter-btn" onclick="setFilter('status', 'all')">Todos</button>
      </div>
      <div class="filters" id="cat-filters">
        <button class="filter-btn active" onclick="setFilter('cat', 'all')">Todas Categorias</button>
        <button class="filter-btn" onclick="setFilter('cat', 'rescisao')">Rescisão CLT</button>
        <button class="filter-btn" onclick="setFilter('cat', 'fgts')">FGTS / Multa</button>
        <button class="filter-btn" onclick="setFilter('cat', 'ferias')">Férias</button>
        <button class="filter-btn" onclick="setFilter('cat', 'seguro')">Seguro</button>
        <button class="filter-btn" onclick="setFilter('cat', 'decimo')">13º Salário</button>
        <button class="filter-btn" onclick="setFilter('cat', 'inss')">INSS / Salário</button>
      </div>
    </div>

    <div class="feed" id="feed">
      <div class="empty-state">Carregando oportunidades no Reddit...</div>
    </div>
  </div>

  <script>
    let currentStatus = 'new';
    let currentCat = 'all';

    const catLabels = {
      'rescisao': { name: 'Rescisão CLT', color: '#3b82f6' },
      'fgts': { name: 'FGTS e Multa', color: '#10b981' },
      'ferias': { name: 'Férias CLT', color: '#f59e0b' },
      'seguro': { name: 'Seguro-Desemprego', color: '#8b5cf6' },
      'decimo': { name: '13º Salário', color: '#ec4899' },
      'inss': { name: 'INSS e Salário', color: '#06b6d4' }
    };

    function setFilter(type, val) {
      if (type === 'status') {
        currentStatus = val;
        document.querySelectorAll('#status-filters .filter-btn').forEach(b => b.classList.toggle('active', b.textContent.toLowerCase().includes(val === 'new' ? 'novos' : val === 'replied' ? 'respondidos' : val === 'dismissed' ? 'descartados' : 'todos')));
      } else {
        currentCat = val;
        document.querySelectorAll('#cat-filters .filter-btn').forEach(b => b.classList.toggle('active', (val === 'all' && b.textContent.includes('Todas')) || b.textContent.toLowerCase().includes(val)));
      }
      loadPosts();
    }

    async function loadStats() {
      try {
        const res = await fetch('/api/stats');
        const data = await res.json();
        document.getElementById('stat-new').textContent = data.new || 0;
        document.getElementById('stat-replied').textContent = data.replied || 0;
        document.getElementById('stat-total').textContent = data.total || 0;
      } catch (e) {
        console.error(e);
      }
    }

    async function loadPosts() {
      try {
        const res = await fetch(`/api/posts?status=${currentStatus}&category=${currentCat}`);
        const posts = await res.json();
        const feed = document.getElementById('feed');
        if (!posts.length) {
          feed.innerHTML = '<div class="empty-state">Nenhum post pendente com os filtros selecionados.</div>';
          return;
        }

        feed.innerHTML = posts.map(p => {
          const cat = catLabels[p.category] || { name: p.category, color: '#64748b' };
          const kws = p.keywords ? p.keywords.split(',').map(k => `<span class="kw-pill">🏷️ ${k.trim()}</span>`).join('') : '';
          return `
            <article class="post-card ${p.status === 'replied' ? 'replied' : ''}" id="post-${p.id}">
              <div class="post-header">
                <span class="sub-badge">r/${p.subreddit}</span>
                <span class="cat-badge" style="background: ${cat.color}">${cat.name}</span>
                <span class="post-meta">${p.detected_at}</span>
              </div>
              <h2 class="post-title">${p.title}</h2>
              ${p.content ? `<div class="post-body">${p.content}</div>` : ''}
              <div class="keywords-list">${kws}</div>
              
              <div class="reply-box">
                <div class="reply-label">
                  <span>💡 SUGESTÃO DE RESPOSTA EMPÁTICA (COM LINK FACILIT):</span>
                  <button class="btn-secondary" style="padding: 3px 10px; font-size: 11px;" onclick="copyText('${encodeURIComponent(p.suggested_reply)}')">📋 Copiar Resposta</button>
                </div>
                <div class="reply-text">"${p.suggested_reply}"</div>
              </div>

              <div class="actions-row">
                <a href="${p.url}" target="_blank" rel="noopener noreferrer" class="btn-reddit" onclick="markAction('${p.id}', 'replied')">
                  ↗️ Abrir e Responder no Reddit
                </a>
                ${p.status !== 'replied' ? `<button class="btn-secondary" onclick="markAction('${p.id}', 'replied')">✅ Marcar como Respondido</button>` : ''}
                ${p.status !== 'dismissed' ? `<button class="btn-secondary" onclick="markAction('${p.id}', 'dismissed')">🗑️ Descartar</button>` : ''}
              </div>
            </article>
          `;
        }).join('');
      } catch (e) {
        console.error(e);
      }
    }

    async function markAction(id, action) {
      await fetch('/api/action', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id, action })
      });
      loadStats();
      loadPosts();
    }

    async function triggerScan() {
      const btn = document.querySelector('.btn-action');
      btn.textContent = '⏳ Escaneando...';
      btn.disabled = true;
      try {
        await fetch('/api/scan', { method: 'POST' });
        setTimeout(() => {
          loadStats();
          loadPosts();
          btn.textContent = '🔄 Escanear Agora';
          btn.disabled = false;
        }, 3500);
      } catch (e) {
        btn.textContent = '🔄 Escanear Agora';
        btn.disabled = false;
      }
    }

    function copyText(encoded) {
      const text = decodeURIComponent(encoded);
      navigator.clipboard.writeText(text);
      alert('Resposta copiada para a área de transferência! Só colar no Reddit.');
    }

    loadStats();
    loadPosts();
    setInterval(loadStats, 15000);
    setInterval(loadPosts, 30000);
  </script>
</body>
</html>
"""

class RequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == '/':
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(DASHBOARD_HTML.encode('utf-8'))
        elif parsed.path == '/api/stats':
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute("SELECT status, count(*) FROM posts GROUP BY status")
            counts = dict(c.fetchall())
            total = sum(counts.values())
            conn.close()
            
            res = {
                'new': counts.get('new', 0),
                'replied': counts.get('replied', 0),
                'dismissed': counts.get('dismissed', 0),
                'total': total
            }
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(res).encode('utf-8'))
        elif parsed.path == '/api/posts':
            params = parse_qs(parsed.query)
            status = params.get('status', ['new'])[0]
            cat = params.get('category', ['all'])[0]
            
            query = "SELECT id, subreddit, title, author, url, content, category, keywords, suggested_reply, detected_at, status FROM posts WHERE 1=1"
            args = []
            if status != 'all':
                query += " AND status = ?"
                args.append(status)
            if cat != 'all':
                query += " AND category = ?"
                args.append(cat)
            
            query += " ORDER BY detected_at DESC LIMIT 60"
            
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute(query, args)
            rows = c.fetchall()
            conn.close()
            
            posts = []
            for r in rows:
                posts.append({
                    'id': r[0],
                    'subreddit': r[1],
                    'title': r[2],
                    'author': r[3],
                    'url': r[4],
                    'content': r[5],
                    'category': r[6],
                    'keywords': r[7],
                    'suggested_reply': r[8],
                    'detected_at': r[9],
                    'status': r[10]
                })
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(posts).encode('utf-8'))
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == '/api/action':
            length = int(self.headers.get('Content-Length', 0))
            body = json.loads(self.rfile.read(length).decode('utf-8'))
            post_id = body.get('id')
            action = body.get('action')
            
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute("UPDATE posts SET status = ? WHERE id = ?", (action, post_id))
            conn.commit()
            conn.close()
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(b'{"success": true}')
        elif parsed.path == '/api/scan':
            threading.Thread(target=scan_sources, daemon=True).start()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(b'{"status": "scanning"}')
        else:
            self.send_response(404)
            self.end_headers()

def run():
    init_db()
    print("Iniciando varredura inicial do Radar...", flush=True)
    scan_sources()
    
    t = threading.Thread(target=background_loop, daemon=True)
    t.start()
    
    server_address = ('0.0.0.0', PORT)
    httpd = HTTPServer(server_address, RequestHandler)
    print(f"Facilit Sentinel Radar pronto e rodando na porta {PORT}...", flush=True)
    httpd.serve_forever()

if __name__ == '__main__':
    run()
