// Builds the analyzer scripts into app/static/js/analyzers/. Run `npm install` once, then `npm run build`.
// The built files are committed, so running or packaging Dicommunication needs no Node.
import { build } from 'esbuild';
import { fileURLToPath } from 'node:url';
import { dirname, join, relative, sep } from 'node:path';
import { createHash } from 'node:crypto';
import { readdirSync, readFileSync, statSync } from 'node:fs';

const here = dirname(fileURLToPath(import.meta.url));
const out = join(here, '..', 'app', 'static', 'js', 'analyzers');

// A fingerprint of the sources goes into the built file, so a test (tests/test_analyzers.py) can tell when
// analyzers/src was edited and the bundle was not rebuilt. Same recipe in both: files sorted by their path
// relative to src, each hashed as path, NUL, bytes, NUL.
function sourceFingerprint() {
  const root = join(here, 'src');
  const files = [];
  const walk = (dir) => {
    for (const name of readdirSync(dir)) {
      const full = join(dir, name);
      if (statSync(full).isDirectory()) walk(full);
      else files.push(full);
    }
  };
  walk(root);
  const rel = files.map((f) => relative(root, f).split(sep).join('/')).sort();
  const hash = createHash('sha256');
  for (const path of rel) {
    hash.update(Buffer.from(path, 'utf8'));
    hash.update(Buffer.from([0]));
    hash.update(readFileSync(join(root, ...path.split('/'))));
    hash.update(Buffer.from([0]));
  }
  return hash.digest('hex');
}

const fingerprint = sourceFingerprint();

const entries = {
  'hl7-analyzer': 'src/entry-hl7.ts',
  'fhir-analyzer': 'src/entry-fhir.ts',
};

for (const [name, entry] of Object.entries(entries)) {
  await build({
    entryPoints: [join(here, entry)],
    outfile: join(out, `${name}.js`),
    bundle: true,
    format: 'iife',
    target: 'es2020',
    minify: true,
    legalComments: 'none',
    banner: { js: `/* Dicommunication HL7/FHIR analyzers. Built from analyzers/src by analyzers/build.mjs; do not edit. source-sha256: ${fingerprint} */` },
    logLevel: 'info',
  });
}
