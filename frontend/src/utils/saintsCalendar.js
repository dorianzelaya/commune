// Use the localized, approved calendar fields; do not infer seasons or ranks.
export const COLORS = ["violet","white","red","green","rose","black"]

export function calendarMonthSeasons(days){
  return [...new Set((days??[]).map(day=>day.season_label).filter(Boolean))];
}

export function calendarDayColor(day){return day.colors.find(color=>COLORS.includes(color));}

export function calendarLegendColors(days){const used=new Set(days.map(calendarDayColor));return COLORS.filter(color=>used.has(color));}

// Display the approved obligation status, not a new rule inferred from a date.
export function calendarObligationKey(day){
  if(day.obligation==='dispensed')return 'saints.dispensed';
  if(day.obligation!=='obligatory')return null;
  return new Date(`${day.date}T12:00:00Z`).getUTCDay()===0?'saints.sundayObligation':'saints.obligatory';
}
