import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'
import {fileURLToPath} from 'node:url'
import {readWithin} from './novena-source-integrity.mjs'

const root=fileURLToPath(new URL('../../',import.meta.url))
const bytes=path=>readWithin(root,path)
const digest=data=>createHash('sha256').update(data).digest('hex')
const read=path=>JSON.parse(bytes(path).toString('utf8'))
const base='docs/novenas/source-texts/'
const packets=[
  ['holy-spirit-veni-creator',7],
  ['st-joseph-seven-sorrows-joys-raccolta',10],
  ['sacred-heart-offering',1]
]

// These are research-only source packets, not approved runtime editions.
// When a packet is deliberately promoted, replace this hold check with
// an explicit release audit in the same reviewed change.
export function verifyPacket(id,count,read,bytes,digest){
  const folder=base+id+'/'
  const review=read(folder+'review.json')
  assert.equal(review.approved,false)
  assert.equal(review.publication,'research-only')
  assert.equal(review.origin,'published-human-source')
  for(const lang of ['en','es']){
    const source=review.languages[lang]
    assert.equal(source.text_path,folder+lang+'.json')
    assert.match(source.sha256,/^[a-f0-9]{64}$/)
    const data=bytes(source.text_path)
    assert.equal(digest(data),source.sha256)
    const parsed=JSON.parse(data.toString('utf8'))
    assert.equal(parsed.language,lang)
    assert.equal(parsed.sequence.length,1)
    assert.equal(parsed.sequence[0].day,1)
    const blocks=parsed.sequence[0].blocks
    assert.equal(blocks.length,count)
    assert.ok(blocks.every(b=>typeof b==='string'&&b.trim()))
    if(id==='holy-spirit-veni-creator')assert.ok(blocks.every(b=>b.split('\n').length===4))
    if(id==='st-joseph-seven-sorrows-joys-raccolta'){
      assert.ok(blocks.slice(0,7).every((b,i)=>b.startsWith(['I.','II.','III.','IV.','V.','VI.','VII.'][i])))
      assert.ok(blocks.slice(0,7).every(b=>b.endsWith(lang==='en'?'Pater, Ave, Gloria.':'Padre nuestro, Ave María y Gloria.')))
    }
  }
  assert.notEqual(review.languages.en.sha256,review.languages.es.sha256)
  return review
}

for(const [id,count] of packets)verifyPacket(id,count,read,bytes,digest)
// Failure-path checks run against the actual packets without modifying files.
const [id,count]=packets[0]
const target=base+id+'/en.json'
assert.throws(()=>verifyPacket(id,count,read,p=>p===target?Buffer.concat([bytes(p),Buffer.from(' ')]):bytes(p),digest))
assert.throws(()=>verifyPacket(id,count,p=>({...read(p),approved:true}),bytes,digest))
console.log('Six historical prayer files passed byte, structure and research-hold checks.')
