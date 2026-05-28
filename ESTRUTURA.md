# 📁 Estrutura de Diretórios — Suíte Micro-sites Utilidade Pública

```
utilidade-publica/
│
├── ESTRUTURA.md               ← este arquivo
│
├── calculadora-rescisao/
│   ├── index.html             ← ✅ ENTREGUE — Calculadora de Rescisão CLT
│   ├── assets/
│   │   ├── style.css          (opcional: extrair CSS do HTML)
│   │   └── calc.js            (opcional: extrair JS do HTML)
│   └── sitemap.xml            (a gerar)
│
├── cotacoes/
│   ├── index.html             ← 🔜 PRÓXIMO — Painel de Cotações em Tempo Real
│   ├── assets/
│   │   ├── style.css
│   │   └── cotacoes.js
│   └── sitemap.xml
│
├── calculadora-fgts/          ← futuro
│   └── index.html
│
├── simulador-inss/            ← futuro
│   └── index.html
│
├── calculadora-juros/         ← futuro
│   └── index.html
│
└── shared/
    ├── header.html            ← componente de nav comum (SSI ou copiar)
    ├── footer.html
    └── adsense-loader.js      ← script único de carregamento do AdSense
```

## Estratégia de deploy sugerida

- **Hospedagem**: Netlify / Vercel / GitHub Pages (gratuitos, CDN global)
- **Cada pasta** = um subdomínio ou subdirectório independente
  - `calculadora-rescisao.seudominio.com.br`  **ou**
  - `seudominio.com.br/calculadora-rescisao/`
- **Zero backend**: tudo estático, carregamento < 1s
- **Cache**: `Cache-Control: max-age=86400` nos assets estáticos

## Roadmap de monetização AdSense

| Posição          | Tipo de banner       | RPM estimado |
|------------------|----------------------|--------------|
| Topo da página   | Leaderboard 728×90   | Alto         |
| Entre seções     | In-article 468×60    | Médio        |
| Sidebar direita  | Rectangle 300×250    | Médio-alto   |
| Abaixo resultado | Rectangle 300×600    | Muito alto   |
| Rodapé           | Leaderboard 728×90   | Baixo        |
