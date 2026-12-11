// Smoke test of a Zepp OS watch face, without the simulator.
//
//   node smoke_test.mjs <project folder> [target]
//
// Reads app.json (target, designWidth, icon), runs the watch face file with fake @zos
// modules, records the widgets created in build() and checks that:
//   - every referenced image exists and is an 8-bit RGB/RGBA PNG
//   - positioned images stay inside the screen (designWidth x designWidth)
//   - IMG_TIME / IMG_DATE have 10 digits, IMG_WEEK 7 days per language
//   - IMG_ANIM: frames <prefix>_0..N-1 exist and have the same size
//   - TIME_POINTER hands have an odd width and their pivot inside the image
// Last line: "OK..." (exit 0) or "FAIL: ..." (exit 1).
// It does not replace the simulator (zeus dev) or a test on the real watch.
import fs from 'node:fs'
import path from 'node:path'
import vm from 'node:vm'

const proj = path.resolve(process.argv[2] || '.')
const fail = (msg) => { console.log(`FAIL: ${msg}`); process.exit(1) }
if (!fs.existsSync(path.join(proj, 'app.json'))) fail(`no app.json in ${proj}`)
const app = JSON.parse(fs.readFileSync(path.join(proj, 'app.json'), 'utf8'))
const targetName = process.argv[3] || Object.keys(app.targets)[0]
const target = app.targets[targetName]
if (!target) fail(`target "${targetName}" not in app.json`)
const W = target.designWidth
const shape = (target.platforms?.[0]?.st) || 'r'
const assets = path.join(proj, 'assets', `${targetName}.${shape}`)
const entry = path.join(proj, `${target.module.watchface.path}.js`)

// ---- fake modules
const names = new Proxy({}, { get: (_, k) => String(k) })
const ui = {
  widget: names,
  align: names,
  data_type: names,
  prop: names,
  event: names,
  show_level: { ONLY_NORMAL: 1, ONLY_AOD: 2, ONAL_AOD: 4, ONLY_EDIT: 8 },
  anim_status: { START: 1, PAUSE: 2, RESUME: 3, STOP: 4 },
  createWidget: (type, props) => { widgets.push({ type, props }); return fake() },
  deleteWidget: () => {},
}
function fake() {
  return new Proxy(function () {}, { get: (_, k) => (k === Symbol.toPrimitive ? () => 0 : fake()), apply: () => fake() })
}
function loadLocal(fromFile, spec) {
  let f = path.resolve(path.dirname(fromFile), spec)
  if (!f.endsWith('.js')) f += '.js'
  return run(f)
}
function moduleFor(fromFile, spec) {
  if (spec === '@zos/ui') return { default: ui, ...ui }
  if (spec === '@zos/utils') return { px: (v) => v, log: { getLogger: () => console } }
  if (spec.startsWith('.')) return loadLocal(fromFile, spec)
  return new Proxy({}, { get: () => fake() })
}

// ---- tiny ES module -> script loader (import/export rewritten)
function run(file) {
  let src = fs.readFileSync(file, 'utf8')
  const exported = []
  src = src
    .replace(/^import\s+(\w+)\s*,\s*\{([^}]*)\}\s*from\s*['"]([^'"]+)['"];?/gm,
      (_, d, n, m) => `const ${d} = __mod(${JSON.stringify(m)}).default; const {${n.replace(/\bas\b/g, ':')}} = __mod(${JSON.stringify(m)});`)
    .replace(/^import\s+(\w+)\s+from\s*['"]([^'"]+)['"];?/gm, (_, d, m) => `const ${d} = __mod(${JSON.stringify(m)}).default;`)
    .replace(/^import\s*\{([^}]*)\}\s*from\s*['"]([^'"]+)['"];?/gm,
      (_, n, m) => `const {${n.replace(/\bas\b/g, ':')}} = __mod(${JSON.stringify(m)});`)
    .replace(/^import\s*['"][^'"]+['"];?/gm, '')
    .replace(/^export\s+(const|let|var|function|class)\s+(\w+)/gm, (_, k, n) => { exported.push(n); return `${k} ${n}` })
    .replace(/^export\s+default\s+/gm, 'const __default = ')
  if (/^export\s/m.test(src)) fail(`unsupported export in ${file}`)
  const tail = `\n;({${exported.join(',')}${/const __default/.test(src) ? (exported.length ? ',' : '') + 'default: __default' : ''}})`
  const ctx = { __mod: (m) => moduleFor(file, m), WatchFace: (o) => { face = o }, App: () => {}, console, getApp: () => ({ _options: { globalData: {} } }) }
  return vm.runInNewContext(src + tail, ctx, { filename: file })
}

const widgets = []
let face = null
if (!fs.existsSync(entry)) fail(`watch face file not found: ${path.relative(proj, entry)}`)
run(entry)
if (!face) fail('WatchFace({...}) was never called')
face.build?.()

// ---- checks
const errors = []
let warnings = 0
const error = (...m) => { console.log('ERROR', ...m); errors.push(m.join(' ')) }
const warn = (...m) => { console.log('WARNING', ...m); warnings++ }
const pngInfo = (f) => {
  const b = fs.readFileSync(f)
  if (b.length < 26 || b.readUInt32BE(0) !== 0x89504e47) return null
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20), bit: b[24], kind: b[25] }
}
const seen = new Map()
const image = (rel, who) => {
  if (seen.has(rel)) return seen.get(rel)
  const f = path.join(assets, rel)
  let info = null
  if (!fs.existsSync(f)) error('MISSING', rel, 'used by', who)
  else {
    info = pngInfo(f)
    if (!info) error('not a PNG:', rel)
    else if (info.bit !== 8 || ![2, 6].includes(info.kind)) warn(`${rel}: PNG bit depth ${info.bit} colour type ${info.kind} (Zepp recommends 24/32-bit RGB/RGBA)`)
  }
  seen.set(rel, info)
  return info
}
const outside = (x, y, w, h) => x < 0 || y < 0 || x + w > W || y + h > W

if (app.app?.icon) image(app.app.icon, 'app.json icon')
for (const { type, props } of widgets) {
  for (const [k, v] of Object.entries(props)) {
    if (Array.isArray(v) && typeof v[0] === 'string') v.forEach((p) => image(p, `${type}.${k}`))
    else if (typeof v === 'string' && v.endsWith('.png')) image(v, `${type}.${k}`)
  }
  if (type === 'IMG' && props.src) {
    const i = image(props.src, type)
    const x = props.x ?? 0
    const y = props.y ?? 0
    const w = props.w ?? i?.w ?? 0
    const h = props.h ?? i?.h ?? 0
    if (outside(x, y, w, h)) error('OFF SCREEN', props.src, JSON.stringify({ x, y, w, h, W }))
  }
  if (type === 'IMG_TIME') {
    for (const k of ['hour_array', 'minute_array', 'second_array']) {
      if (props[k] && props[k].length !== 10) error(`IMG_TIME.${k}: ${props[k].length} images instead of 10`)
    }
    if (props.second_array && (props.second_startX === undefined || props.second_startY === undefined) && !props.second_follow) {
      error('IMG_TIME: seconds without second_startX/Y and without second_follow')
    }
  }
  if (type === 'IMG_DATE') {
    for (const k of Object.keys(props).filter((k) => k.endsWith('_array'))) {
      if (props[k].length !== 10) error(`IMG_DATE.${k}: ${props[k].length} images instead of 10`)
    }
  }
  if (type === 'IMG_WEEK') {
    for (const k of ['week_en', 'week_sc', 'week_tc']) {
      if (!props[k]) error(`IMG_WEEK.${k} missing (EN, SC and TC are required)`)
      else if (props[k].length !== 7) error(`IMG_WEEK.${k}: ${props[k].length} instead of 7`)
    }
  }
  if (type === 'TEXT_IMG') {
    if (!props.font_array || props.font_array.length !== 10) error(`TEXT_IMG: font_array has ${props.font_array?.length ?? 0} images instead of 10`)
    if (props.type === undefined && props.text === undefined) error('TEXT_IMG without type (data_type) or text')
    if (props.type !== undefined && !props.invalid_image) warn('TEXT_IMG with data_type but no invalid_image: it stays empty without data')
    const x = props.x ?? 0
    const y = props.y ?? 0
    const w = props.w ?? 0
    const h = props.h ?? 0
    if (outside(x, y, w, h)) error('TEXT_IMG OFF SCREEN', JSON.stringify({ x, y, w, h, W }))
    const digit = props.font_array && seen.get(props.font_array[0])
    if (digit && h && digit.h > h) error(`TEXT_IMG: digits ${digit.h} px tall in a box ${h} px tall`)
    const empty = props.invalid_image && seen.get(props.invalid_image)
    if (empty && w && empty.w > w) error(`TEXT_IMG: invalid_image ${empty.w} px wide in a box ${w} px wide`)
  }
  if (type === 'IMG_ANIM') {
    for (const k of ['anim_path', 'anim_prefix', 'anim_ext', 'anim_fps', 'anim_size', 'repeat_count']) {
      if (props[k] === undefined) error(`IMG_ANIM: missing ${k}`)
    }
    if (props.anim_status === undefined) error('IMG_ANIM: missing anim_status (e.g. anim_status.START)')
    let first = null
    for (let i = 0; i < (props.anim_size ?? 0); i++) {
      const info = image(`${props.anim_path}/${props.anim_prefix}_${i}.${props.anim_ext}`, 'IMG_ANIM')
      if (info && first && (info.w !== first.w || info.h !== first.h)) error(`IMG_ANIM: frame ${i} has a different size`)
      first = first || info
    }
    if (first && outside(props.x ?? 0, props.y ?? 0, first.w, first.h)) error('IMG_ANIM OFF SCREEN')
    if (props.show_level !== ui.show_level.ONLY_NORMAL) warn('IMG_ANIM visible in AOD too: drains the battery')
  }
  if (type === 'IMG_LEVEL') {
    const n = props.image_array?.length ?? 0
    if (props.image_length !== n) error(`IMG_LEVEL: image_length ${props.image_length} but image_array has ${n} images`)
    if (props.type === 'WEATHER_CURRENT' && n !== 29) error(`IMG_LEVEL weather: ${n} icons instead of 29 (codes 0..28)`)
    if (outside(props.x ?? 0, props.y ?? 0, props.w ?? 0, props.h ?? 0)) error('IMG_LEVEL OFF SCREEN')
  }
  if (type === 'TIME_POINTER') {
    for (const h of ['hour', 'minute', 'second']) {
      if (!props[h + '_path']) continue
      const i = image(props[h + '_path'], type)
      if (!i) continue
      if (i.w % 2 === 0) error(`${h} hand: even width (${i.w}), it must be odd`)
      const px = props[h + '_posX']
      const py = props[h + '_posY']
      if (px < 0 || py < 0 || px >= i.w || py >= i.h) error(`${h} hand: pivot (${px},${py}) outside the ${i.w}x${i.h} image`)
    }
  }
}

const level = (s) => (s === 2 ? 'AOD' : s === 1 ? 'NORM' : s === undefined ? 'ALWAYS' : `L${s}`)
console.log(`target ${targetName} (${shape}), screen ${W}x${W}, file ${path.relative(proj, entry)}`)
console.log(`widgets: ${widgets.length} -> ${widgets.map((w) => `${w.type}[${level(w.props.show_level)}]`).join(' ')}`)
console.log(`images checked: ${seen.size}`)
if (!widgets.some((w) => w.props.show_level === 2)) warn('no AOD widget: the Always-On screen will be black')
if (errors.length) fail(`${errors.length} error(s), first: ${errors[0]}`)
console.log(`OK${warnings ? ` (warnings: ${warnings})` : ''}: images present, formats and positions valid`)
