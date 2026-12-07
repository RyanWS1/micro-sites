# Micro-sites de Utilidade Pública (`micro-sites`)

> **English Summary:** A collection of static Brazilian utility calculators and informational pages (CLT severance, FGTS, 13th salary, vacation, INSS, unemployment insurance, and live quotes) built with HTML/CSS/JS, a Node.js page builder, and Cloudflare Workers/Assets deployment, plus a local Python RSS/topic monitor (`radar.py`).

---

## O que o projeto faz

Este repositório reúne micro-sites estáticos focados em **calculadoras trabalhistas e utilidade pública no Brasil**, com carregamento rápido, SEO estruturado (`robots.txt`, `sitemap.xml`) e deploy simples via **Cloudflare Workers / Assets (Wrangler)**.

---

## Tecnologias utilizadas

- **Frontend estático:** HTML5, CSS3, JavaScript vanilla.
- **Automação de build:** Node.js (`build_pages.js`).
- **Deploy / Edge:** Cloudflare Wrangler (`wrangler.jsonc`).
- **Utilitário local:** Python 3 (`radar.py` com `sqlite3` e servidor HTTP padrão para monitoramento local de tópicos).

---

## Estrutura básica de pastas

```text
micro_sites/
├── index.html             # Página inicial / hub dos micro-sites
├── build_pages.js         # Script de geração/atualização das páginas
├── radar.py               # Painel local de monitoramento de tópicos (SQLite)
├── wrangler.jsonc         # Configuração de deploy no Cloudflare
├── ads.txt / robots.txt / sitemap.xml
├── shared/                # Componentes compartilhados (ex.: footer.html)
├── rescisao/              # Calculadora de Rescisão CLT
├── fgts/                  # Simulador de FGTS e Multa de 40%
├── ferias/                # Calculadora de Férias CLT
├── 13-proporcional/       # Calculadora de 13º Salário Proporcional
├── inss/                  # Simulador de INSS
├── seguro-desemprego/     # Simulador de Seguro-Desemprego
├── cotacoes/              # Painel de Cotações
└── sobre/ contato/ privacidade/ termos/ aviso-legal/
```

---

## Instalação e execução local

```bash
# 1. Clonar o repositório
git clone https://github.com/RyanWS1/micro-sites.git
cd micro-sites

# 2. (Opcional) Reconstruir páginas com Node.js
node build_pages.js

# 3. Servir localmente com Wrangler ou Python
npx wrangler dev
# ou
python -m http.server 8080
```

---

## Funcionalidades implementadas e próximos passos

**Já implementado:**
- Calculadoras funcionais para Rescisão CLT, FGTS, Férias, 13º Proporcional, INSS, Seguro-Desemprego e Cotações.
- Páginas institucionais obrigatórias (Sobre, Contato, Privacidade, Termos de Uso, Avisos Legais).
- Configuração pronta para Cloudflare Assets (`wrangler.jsonc`).

**Próximos passos:**
- Expandir testes de cálculo trabalhista e validar atualizações anuais de tabelas (INSS/IRRF).
- Adicionar novas calculadoras financeiras de utilidade pública.
