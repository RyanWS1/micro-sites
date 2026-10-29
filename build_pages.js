const fs = require('fs');
const path = require('path');

const rootDir = __dirname;

const adsenseTag = '  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-9126714118654533" crossorigin="anonymous" data-cfasync="false"></script>';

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

  // Ensure AdSense tag is in <head>
  if (!content.includes('ca-pub-9126714118654533')) {
    if (content.includes('<!-- Google AdSense -->')) {
      content = content.replace('<!-- Google AdSense -->', `<!-- Google AdSense -->\n${adsenseTag}`);
    } else {
      content = content.replace('</head>', `<!-- Google AdSense -->\n${adsenseTag}\n</head>`);
    }
  }

  fs.writeFileSync(filePath, content, 'utf-8');
  console.log(`Verified AdSense tag in ${fileRel}`);
});
console.log('AdSense tags fully verified and injected.');
