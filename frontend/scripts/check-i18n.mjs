// Verifies: every t('...') key used in src exists in uz, ru and en; and the three files have identical keys.
import { readFileSync, readdirSync, statSync } from 'node:fs'
import { join } from 'node:path'

const flat = (o, p = '') => Object.entries(o).flatMap(([k, v]) => (typeof v === 'object' ? flat(v, `${p}${k}.`) : [`${p}${k}`]))
const load = (l) => JSON.parse(readFileSync(`src/i18n/locales/${l}.json`, 'utf8'))
const locales = { uz: new Set(flat(load('uz'))), ru: new Set(flat(load('ru'))), en: new Set(flat(load('en'))) }
let bad = 0

for (const a of Object.keys(locales)) for (const b of Object.keys(locales))
  for (const k of locales[a]) if (!locales[b].has(k)) { console.error(`key "${k}" in ${a} missing in ${b}`); bad++ }

const files = []
const walk = (d) => readdirSync(d).forEach((f) => { const p = join(d, f); statSync(p).isDirectory() ? walk(p) : /\.tsx?$/.test(f) && files.push(p) })
walk('src')
const dyn = { 'units.': ['kg', 'piece', 'bunch', 'liter', 'pack'], 'status.': ['pending', 'collecting', 'ready_for_pickup', 'delivering', 'delivered', 'cancelled'], 'checkout.pay_': ['cash', 'card'] }
for (const f of files) {
  const src = readFileSync(f, 'utf8')
  for (const m of src.matchAll(/\bt\(\s*(['"`])([^'"`]+)\1/g)) {
    const key = m[2]
    const tpl = key.match(/^(.*)\$\{[^}]+\}$/)
    const keys = tpl ? (dyn[tpl[1]] ?? []).map((s) => tpl[1] + s) : [key]
    if (tpl && !dyn[tpl[1]]) { console.error(`${f}: unknown dynamic key ${key}`); bad++ }
    for (const k of keys) for (const [l, set] of Object.entries(locales)) if (!set.has(k)) { console.error(`${f}: "${k}" missing in ${l}`); bad++ }
  }
}
console.log(bad ? `i18n check FAILED (${bad})` : `i18n check OK (${locales.uz.size} keys x 3 languages)`)
process.exit(bad ? 1 : 0)
