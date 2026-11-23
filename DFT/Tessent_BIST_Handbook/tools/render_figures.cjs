'use strict';
// Rasterize editable handbook SVG files for readers that require PNG.
const fs = require('fs');
const path = require('path');
const sharp = require('sharp');
const root = path.resolve(__dirname, '..', 'assets');
async function main() {
  let count = 0;
  for (const group of ['common', 'lbist', 'mbist']) {
    const folder = path.join(root, group);
    for (const name of fs.readdirSync(folder).filter(n => n.endsWith('.svg')).sort()) {
      await sharp(path.join(folder, name)).png().toFile(path.join(folder, name.replace(/\.svg$/, '.png')));
      count += 1;
    }
  }
  console.log(`Rendered ${count} PNG figures.`);
}
main().catch(error => {console.error(error); process.exit(1);});
