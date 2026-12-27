// Fills in the "Config (edit me)" node of each workflow from config.json.
//   npm run check       only checks config.json
//   npm run configure   checks it, then writes copies to ready-to-import/
// The originals in workflows/ are never changed.
import { readFileSync, writeFileSync, readdirSync, mkdirSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = dirname(fileURLToPath(import.meta.url));
const stop = lines => { console.error('\nNot ready yet:\n' + lines.map(l => '  - ' + l).join('\n') + '\n'); process.exit(1); };

const file = join(root, 'config.json');
if (!existsSync(file)) stop(['config.json is missing. Copy config.example.json to config.json and fill it in.']);

let c;
try { c = JSON.parse(readFileSync(file, 'utf8')); } catch (e) { stop([`config.json is not valid JSON: ${e.message}`]); }
for (const k of Object.keys(c)) if (typeof c[k] === 'string') c[k] = c[k].trim();

const errors = [], warnings = [];
if (!c.productName || c.productName === 'Your Product') errors.push('productName: add the name of your product.');
if (!c.senderName || c.senderName === 'Your name') errors.push('senderName: add the name that signs emails to users.');
if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(c.yourEmail ?? '') || /@example\.com$/i.test(c.yourEmail)) errors.push('yourEmail: add the address that should get the Monday brief.');
if (!/^https:\/\/docs\.google\.com\/spreadsheets\/.*[-\w]{25,}/.test(c.sheetUrl ?? '') || /PASTE/.test(c.sheetUrl)) errors.push('sheetUrl: paste the full Google Sheet link.');
else if (/[?&]rtpof=true/.test(c.sheetUrl)) errors.push('sheetUrl: this looks like the uploaded Excel file. Open it, choose File > Save as Google Sheets, and use the new link.');
let url;
try { url = new URL(c.n8nUrl); } catch { /* reported below */ }
if (!url || !/^https?:$/.test(url.protocol) || url.hostname === 'your-name.app.n8n.cloud') errors.push('n8nUrl: add the web address of your n8n, such as https://something.app.n8n.cloud');
else if (['localhost', '127.0.0.1'].includes(url.hostname)) warnings.push('n8nUrl is on this computer only. Fine for a trial, but other people cannot open the forms.');
if (errors.length) stop(errors);
warnings.forEach(w => console.warn('Warning: ' + w));
if (process.argv.includes('--check')) { console.log('config.json looks good.'); process.exit(0); }

const base = url.origin + url.pathname.replace(/\/+$/, '');
const values = { productName: c.productName, sheetUrl: c.sheetUrl, yourEmail: c.yourEmail, senderName: c.senderName, retestFormUrl: `${base}/form/product-retest` };

const out = join(root, 'ready-to-import');
mkdirSync(out, { recursive: true });
const files = readdirSync(join(root, 'workflows')).filter(f => f.endsWith('.json')).sort();
files.forEach((name, i) => {
  const wf = JSON.parse(readFileSync(join(root, 'workflows', name), 'utf8'));
  const node = wf.nodes.find(n => n.name === 'Config (edit me)');
  if (!node) stop([`${name} has no "Config (edit me)" node.`]);
  for (const a of node.parameters.assignments.assignments) {
    if (!(a.name in values)) stop([`${name}: no value for "${a.name}" in configure.mjs.`]);
    a.value = values[a.name];
  }
  wf.id = `youAskedShipped${i + 1}`;   // needed by "n8n import:workflow"
  writeFileSync(join(out, name), JSON.stringify(wf, null, 2) + '\n');
  console.log('Wrote ready-to-import/' + name);
});
console.log(`\nFeedback form, once published: ${base}/form/product-feedback`);
