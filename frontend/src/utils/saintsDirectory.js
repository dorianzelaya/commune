// Display names remain untouched; only the index key removes honorifics.
const honorifics = /^(?:(?:saints?|sts?\.?|san|santas?|santos?|blessed|beatos?|beatas?|bienaventurados?|bienaventuradas?)\s+)+/iu

export function directoryName(name){return name.replace(honorifics,'').trim() || name;}

export function directoryLetter(name,lang){
  const first=Array.from(directoryName(name).normalize('NFC').toLocaleUpperCase(lang))[0] ?? '#';
  const letter=lang==='es' && first==='Ñ' ? first : first.normalize('NFD').replace(/\p{Mark}/gu,'');
  return /^[A-ZÑ]$/.test(letter) ? letter : '#';
}

export function directoryGroups(items,lang){
  const collator=new Intl.Collator(lang,{sensitivity:'base',numeric:true});
  const sorted=[...items].sort((a,b)=>collator.compare(directoryName(a.name),directoryName(b.name)) || collator.compare(a.name,b.name) || a.id.localeCompare(b.id));
  const groups=new Map();
  for(const item of sorted){const letter=directoryLetter(item.name,lang);if(!groups.has(letter))groups.set(letter,[]);groups.get(letter).push(item);}
  return [...groups].sort(([a],[b])=>a==='#'?1:b==='#'?-1:collator.compare(a,b));
}

// Collect one immutable approved release before showing a directory. A
// release switch invalidates its cursor, so restart once rather than mix data.
export async function loadDirectoryPages(fetchPage){
  for(let attempt=0;attempt<2;attempt++){
    try{
      let offset=0, token=null, first=null;const items=[],seen=new Set();
      for(;;){
        const page=await fetchPage(offset,token);
        if(!first)first=page;
        if(page.meta.release_id!==first.meta.release_id || page.meta.lang!==first.meta.lang || page.total!==first.total)throw Object.assign(new Error('Directory release changed'),{status:409});
        if(!Array.isArray(page.items)||!Number.isSafeInteger(page.total)||page.total<0)throw new Error('Invalid directory response');
        for(const item of page.items){const key=item.type+':'+item.id;if(seen.has(key))throw new Error('Duplicate directory result');seen.add(key);items.push(item);}
        if(page.next_offset==null){if(items.length!==first.total)throw new Error('Incomplete directory');return {...first,items,next_offset:null,page_token:null};}
        if(!page.page_token||page.next_offset!==items.length||page.next_offset<=offset||items.length>=first.total)throw new Error('Invalid directory pagination');
        offset=page.next_offset;token=page.page_token;
      }
    }catch(error){if(attempt===0&&error.status===409)continue;throw error;}
  }
}
