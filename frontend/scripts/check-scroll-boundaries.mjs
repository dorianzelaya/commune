import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
const read = name => readFileSync(new URL('../src/pages/'+name+'.jsx',import.meta.url),'utf8')
const daily=read('DailyWalk'),learn=read('Learn'),prayers=read('Prayers'),bible=read('Bible'),rosary=read('Rosary'),seek=read('Struggle'),saints=read('SaintsFeasts'),exam=read('ExaminationOfConscience')
assert.match(daily,/const activeView = saintsView \? 'saints'/)
assert.match(daily,/const screenKey = activeView === 'prayer-detail'/)
assert.match(daily,/useLayoutEffect\(\(\) => \{\s*if \(scrollRef.current\) scrollRef.current.scrollTop = 0\s*\}, \[screenKey\]\)/)
assert.match(daily,/<div key=\{screenKey\} ref=\{scrollRef\} className="page-content">/)
for(const [name,source,count] of [['Learn',learn,5],['Prayers',prayers,2],['Bible',bible,4],['Rosary',rosary,4],['Struggle',seek,3]]) {
  const ports=source.match(/<div [^\n]*className=(?:"page-content[^"]*"|\{\x60page-content[^\n]*)/g)||[]
  assert.equal(ports.length,count,name)
  assert.ok(ports.every(port=>port.includes('key=')&&port.includes('ref={scrollRef}')),name)
  assert.ok(!source.includes("document.querySelector('.page-content')"),name)
}
assert.ok(learn.includes("if (!saved) { scroller.scrollTop = 0; return }"))
assert.ok(learn.includes('scrollRef.current !== scroller || !scroller.isConnected'))
assert.ok(prayers.includes('el.scrollTop = directoryScroll.current'))
assert.ok(bible.includes('key="reader"'))
assert.ok(bible.includes('key={\x60${book.slug}:${chapter}\x60}'))
assert.ok(bible.includes('el.scrollTop = progScroll.current || 0'))
assert.ok(rosary.includes("showGuide ? 'guide' : !selectedMystery ? 'menu'"))
assert.ok(seek.includes('returnScroll.current = directoryScroll.current'))
assert.ok(seek.includes('cancelAnimationFrame(frame); clearTimeout(t)'))
assert.ok(saints.includes('<div key={location.pathname}'))
assert.ok(saints.includes("navigation === 'POP' && saved"))
assert.ok(exam.includes('Number.isFinite(top) ? Math.max(0, top) : 0'))
console.log('Scrollport boundaries, before-paint reset, scoped callbacks and intentional return paths passed static checks.')
