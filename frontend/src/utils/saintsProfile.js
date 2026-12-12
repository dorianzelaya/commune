// Presentation only. Do not derive missing life dates or observances from prose.
export function profileCalendarHref(calendarHref,date){
  // href('calendar') has only the optional profile query, never a date.
  return calendarHref+(calendarHref.includes('?')?'&':'?')+'date='+encodeURIComponent(date);
}

export function profileObservance(observances,day){return observances?.find(entry=>entry.date===day)??observances?.[0]??null;}

export function profileIsSaint(kind){return ['individual_saint','blessed','saint_group','saint_related_celebration'].includes(kind);}

export function profileParagraphs(value){return value?.trim().split(/\r?\n\s*\r?\n/).map(text=>text.trim()).filter(Boolean)??[];}
