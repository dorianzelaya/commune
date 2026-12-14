import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const source = readFileSync(new URL('../src/pages/Bible.jsx', import.meta.url), 'utf8')
const variants = source.match(/const slideVariants = (\{[\s\S]*?\n  \})/)[1]
const open = source.match(/  function openChapter\(targetBook, num\) \{[\s\S]*?\n  \}/)[0]
const turn = source.match(/  function goToChapter\(num, dir\) \{[\s\S]*?\n  \}/)[0]
const calls = []
const book = { slug: 'john' }
const { slideVariants, openChapter, goToChapter } = new Function(
  'setDirection', 'setChapter', 'loadChapter', 'book',
  'const slideVariants = ' + variants + '\n' + open + '\n' + turn +
  '\nreturn { slideVariants, openChapter, goToChapter }'
)(dir => calls.push(['direction', dir]), num => calls.push(['chapter', num]),
  (slug, num) => calls.push(['load', slug, num]), book)

assert.deepEqual(slideVariants.enter(0), { x: 0, opacity: 1, transition: { duration: 0 } })
assert.deepEqual(slideVariants.exit(0), { x: 0, opacity: 1, transition: { duration: 0 } })
assert.deepEqual(slideVariants.enter(1), { x: 200, opacity: 0 })
assert.deepEqual(slideVariants.exit(1), { x: -200, opacity: 0 })
assert.deepEqual(slideVariants.enter(-1), { x: -200, opacity: 0 })
assert.deepEqual(slideVariants.exit(-1), { x: 200, opacity: 0 })
assert.match(source, /<AnimatePresence initial=\{false\} mode="wait" custom=\{direction\}>/)
assert.match(source, /initial=\{direction === 0 \? false : "enter"\}/)
assert.match(source, /transition=\{\{ duration: 0\.18, ease: 'easeOut' \}\}/)

for (const dir of [-1, 1]) {
  calls.length = 0
  goToChapter(4, dir)
  openChapter({ slug: 'genesis' }, 2)
  assert.deepEqual(calls, [
    ['direction', dir], ['chapter', 4], ['load', 'john', 4],
    ['direction', 0], ['chapter', 2], ['load', 'genesis', 2],
  ])
}
// Every direct opening path uses the same neutral helper. Only actual
// chapter turns can set a nonzero direction.
for (const entry of [
  'openChapter(b, loc.chapter)', 'openChapter(b, num)',
  'openChapter(b, v.chapter)', 'openChapter(b, ch)',
  'openChapter(lastBook, lastRead.chapter)',
]) assert.ok(source.includes(entry), entry)
assert.equal(source.split('openChapter(b, num)').length - 1, 2)
assert.equal(source.match(/setDirection\(dir\)/g).length, 1)
assert.equal(source.match(/setDirection\([+-]?1\)/g), null)
assert.equal(source.match(/goToChapter\(chapter [+-] 1, [+-]?1\)/g).length, 4)
assert.equal(source.match(/setChapter\((?!null\))[^)]+\)/g).length, 2)
console.log('Bible: neutral chapter entry, both page-turn directions, and all direct entry paths passed.')
