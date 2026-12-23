#!/usr/bin/env node
// Builds index.html from src/dashboard.html by inlining tools/sldr-core.cjs.
// Only needed after editing either file:  node tools/build.mjs
import fs from 'node:fs';
import path from 'node:path';
const root = path.join(path.dirname(new URL(import.meta.url).pathname), '..');
const src = fs.readFileSync(path.join(root, 'src/dashboard.html'), 'utf8');
const core = fs.readFileSync(path.join(root, 'tools/sldr-core.cjs'), 'utf8');
if (core.includes('</script')) throw new Error('core must not contain </script');
const marker = '/*__SLDR_CORE__*/';
if (!src.includes(marker)) throw new Error('marker missing from src/dashboard.html');
const out = src.replace(marker, () => core);
fs.writeFileSync(path.join(root, 'index.html'), out);
console.log(`index.html written, ${(out.length / 1024).toFixed(0)}KB`);
