import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { installThemeChrome } from '../src/utils/themeChrome.js'
const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8')
const css = readFileSync(new URL('../src/styles/base.css', import.meta.url), 'utf8')
const manifest = JSON.parse(readFileSync(new URL('../public/manifest.json', import.meta.url), 'utf8'))
const boot = html.match(/<script>([\s\S]*?)<\/script>/)[1]
const colors = {"crimson":"#2a0a12","green":"#0b2217","violet":"#170c24","white":"#171310","red":"#2c0c0c","rose":"#2d1821","blue":"#0c1826"}
function fixture(mode, userAgent, cached = null) {
  const node = (initial = {}) => ({
    attrs: {...initial},
    setAttribute(k,v) { this.attrs[k] = v },
    getAttribute(k) { return this.attrs[k] }
  })
  const root = node(), meta = node({content:'#2a0a12'}), viewport = node({content:'width=device-width'})
  const doc = {documentElement:root, querySelector:s=>s.includes('theme-color')?meta:viewport, addEventListener(){},removeEventListener(){}}
  let observer
  const win = {getComputedStyle:()=>({getPropertyValue:()=>colors[root.attrs['data-color']]}),
    MutationObserver:class { constructor(cb){observer=cb} observe(){} disconnect(){} },
    addEventListener(){},removeEventListener(){}}
  new Function('document','localStorage','navigator',boot)(doc,{getItem:k=>k==='theme_mode'?mode:JSON.stringify(cached)},{userAgent})
  const cleanup = installThemeChrome(win,doc)
  return {root,meta,viewport,change(color){root.setAttribute('data-color',color);observer()},cleanup}
}
for (const [theme,color] of Object.entries(colors)) {
  const f = fixture(theme,'Android')
  assert.equal(f.meta.attrs.content,color)
  assert.equal(f.root.attrs['data-android'],'')
  assert.match(f.viewport.attrs.content,/viewport-fit=cover/)
  assert.ok(css.includes('--page-deep: '+color))
  for (const [next,expected] of Object.entries(colors)) {f.change(next);assert.equal(f.meta.attrs.content,expected)}
  f.cleanup()
}
assert.equal(fixture('season','Android',{liturgical_color:'violet'}).meta.attrs.content,colors.violet)
assert.equal(fixture('invalid','Android').meta.attrs.content,colors.crimson)
const ios=fixture('violet','iPhone')
assert.equal(ios.root.attrs['data-android'],undefined)
assert.doesNotMatch(ios.viewport.attrs.content,/viewport-fit/)
assert.equal(ios.meta.attrs.content,colors.violet)
assert.equal(manifest.theme_color,manifest.background_color)
assert.notEqual(manifest.theme_color,'#4a1420')
assert.equal((html.match(/name="theme-color"/g)||[]).length,2) // tag and querySelector
console.log('Validated all seven launch themes, 49 live theme changes, season mode, Android insets and unchanged iOS viewport')
