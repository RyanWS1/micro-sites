const fs = require('fs');
const path = require('path');

const rootDir = __dirname;

const headerHtml = `  <header class="site-header" role="banner">
    <div class="site-header__inner">
      <a href="/" class="site-logo">
        Facilit<span>.online</span>
      </a>

      <nav class="site-nav" aria-label="Navegação principal">
        <a href="/rescisao/">Rescisão</a>
        <a href="/fgts/">FGTS</a>
        <a href="/inss/">INSS</a>
        <a href="/ferias/">Férias</a>
        <a href="/seguro-desemprego/">Seguro-Desemprego</a>
        <a href="/13-proporcional/">13º Proporcional</a>
        <a href="/cotacoes/">Cotações</a>
      </nav>

      <button class="theme-toggle" type="button" aria-label="Alternar entre tema claro e escuro" title="Alternar tema">
        <span class="theme-toggle__icon theme-toggle__icon--sun" aria-hidden="true">☀</span>
        <span class="theme-toggle__icon theme-toggle__icon--moon" aria-hidden="true">☾</span>
      </button>
    </div>
  </header>`;

const footerHtml = `  <footer class="site-footer" role="contentinfo">
    <p>
      © 2026 Facilit.online · Ferramentas online gratuitas ·
      <a href="/privacidade/">Privacidade</a> ·
      <a href="/contato/">Contato</a> ·
      <a href="/avisos-legais/">Aviso Legal</a>
    </p>
    <p style="margin-top:6px; font-size:12px;">
      As informações desta página têm caráter informativo e não substituem orientação jurídica, contábil ou financeira profissional.
    </p>
  </footer>`;

const headSnippets = `  <!-- Google AdSense -->
  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-9126714118654533" crossorigin="anonymous" data-cfasync="false"></script>
  <!-- Anti-flicker e scripts de tema -->
  <script data-cfasync="false">
    (function () {
      try {
        var savedTheme = localStorage.getItem("facilit-theme");
        var prefersDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
        if (savedTheme ? savedTheme === "dark" : prefersDark) {
          document.documentElement.classList.add("theme-dark");
        }
      } catch (e) {}
    })();
  </script>
  <script src="/shared/theme.js" defer data-cfasync="false"></script>`;

const htmlFiles = [
  'index.html',
  '13-proporcional/index.html',
  'cotacoes/index.html',
  'ferias/index.html',
  'fgts/index.html',
  'inss/index.html',
  'rescisao/index.html',
  'seguro-desemprego/index.html',
  'avisos-legais/index.html',
  'contato/index.html',
  'privacidade/index.html'
];

htmlFiles.forEach(fileRel => {
  const filePath = path.join(rootDir, fileRel);
  if (!fs.existsSync(filePath)) {
    console.warn(`File not found: ${filePath}`);
    return;
  }

  let content = fs.readFileSync(filePath, 'utf-8');

  // 1. Remove previous AdSense scripts if any in file to avoid duplicates
  content = content.replace(/<script[^>]*adsbygoogle\.js[^>]*><\/script>/gi, '');

  // 2. Ensure head has headSnippets before </head>
  if (!content.includes('shared/theme.js')) {
    content = content.replace('</head>', `${headSnippets}\n</head>`);
  }

  // 3. Replace SSI include virtual header
  if (content.includes('<!--#include virtual="/shared/header.html" -->')) {
    content = content.replace('<!--#include virtual="/shared/header.html" -->', headerHtml);
  }

  // 4. Replace SSI include virtual footer
  if (content.includes('<!--#include virtual="/shared/footer.html" -->')) {
    content = content.replace('<!--#include virtual="/shared/footer.html" -->', footerHtml);
  }

  // 5. For institutional pages (avisos-legais, contato, privacidade), ensure header and footer exist
  if (['avisos-legais/index.html', 'contato/index.html', 'privacidade/index.html'].includes(fileRel)) {
    if (!content.includes('class="site-header"')) {
      content = content.replace(/<body[^>]*>/i, match => `${match}\n${headerHtml}`);
    }
    if (!content.includes('class="site-footer"')) {
      content = content.replace('</body>', `${footerHtml}\n</body>`);
    }
  }

  fs.writeFileSync(filePath, content, 'utf-8');
  console.log(`Updated ${fileRel}`);
});
console.log('All files processed successfully.');
