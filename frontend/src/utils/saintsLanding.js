// Only published data enters this helper; nothing here creates new historical claims.
export function landingObservances(day){
  const principal=day?.occurrences.find(item=>item.role==='primary');
  const featured=principal?.celebration_id ? principal : day?.occurrences.find(item=>item.role==='optional' && item.celebration_id);
  if(!day)return {featured:null,additional:null};
  const occurrences=day.occurrences.filter(item=>!featured || item.celebration_id!==featured.celebration_id);
  const hasDetails=occurrences.length>0 || ['obligatory','dispensed'].includes(day.obligation) || Boolean(day.reading_options?.length);
  return {featured:featured??null,additional:hasDetails?{...day,occurrences}:null};
}

export function landingIntroduction(article,lang){
  if(!article)return null;
  if(article.introduction?.trim())return article.introduction.trim();
  for(const value of [article.significance,article.overview]){
    const paragraph=value?.trim().split(/\n\s*\n/)[0]?.replace(/\s+/g,' ');
    if(!paragraph)continue;
    if(paragraph.length<=300)return paragraph;
    const sentences=typeof Intl.Segmenter==='function'
      ? Array.from(new Intl.Segmenter(lang,{granularity:'sentence'}).segment(paragraph),part=>part.segment.trim())
      : (paragraph.match(/[^.!?]+[.!?]+(?:["”’)]*)/g)??[]).map(s=>s.trim());
    let excerpt='';
    for(const sentence of sentences){
      if(!sentence || [excerpt,sentence].filter(Boolean).join(' ').length>360)break;
      excerpt=[excerpt,sentence].filter(Boolean).join(' ');
    }
    if(excerpt)return excerpt;
  }
  return null;
}

export async function loadLandingSnapshot(fetchDay,fetchArticle){
  // Publish a complete view only when both responses belong to the same release.
  for(let attempt=0;attempt<2;attempt++){
    const day=await fetchDay();
    const {featured}=landingObservances(day);
    if(!featured)return {...day,featured_article:null};
    const article=await fetchArticle(featured.celebration_id);
    if(article.id===featured.celebration_id && article.meta.release_id===day.meta.release_id){
      return {...day,featured_article:article};
    }
  }
  throw Object.assign(new Error('Featured article does not match calendar release'),{status:502});
}
