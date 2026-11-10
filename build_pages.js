const fs = require('fs');
const path = require('path');

const rootDir = __dirname;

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
  'aviso-legal/index.html',
  'termos/index.html',
  'termos-de-uso/index.html',
  'contato/index.html',
  'privacidade/index.html',
  'sobre/index.html'
];

htmlFiles.forEach(fileRel => {
  const filePath = path.join(rootDir, fileRel);
  if (!fs.existsSync(filePath)) return;

  let content = fs.readFileSync(filePath, 'utf-8');

  // Ensure /sobre/ link is in footer
  if (!content.includes('/sobre/')) {
    content = content.replace(
      '<a href="/privacidade/">Privacidade</a>',
      '<a href="/sobre/">Sobre Nós</a> ·\n      <a href="/privacidade/">Privacidade</a>'
    );
  }

  // Ensure data-theme-ready is set in inline script
  if (!content.includes('data-theme-ready')) {
    content = content.replace(
      'document.documentElement.classList.add("theme-dark");\n        }',
      'document.documentElement.classList.add("theme-dark");\n        }\n        document.documentElement.setAttribute("data-theme-ready", "true");'
    );
  }

  // Also ensure body has data-theme-ready="true" fallback
  if (!content.includes('data-theme-ready="true"')) {
    content = content.replace(/<body class="([^"]+)">/i, '<body class="$1" data-theme-ready="true">');
  }

  fs.writeFileSync(filePath, content, 'utf-8');
  console.log(`Updated ${fileRel}`);
});
console.log('All pages verified.');
