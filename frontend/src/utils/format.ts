export const asArray = <T,>(value:unknown):T[] => Array.isArray(value) ? value as T[] : []
export const prettyDate = (value?:string) => value ? new Date(value).toLocaleString() : '—'
export const titleCase = (value?:string) => (value||'').replace(/_/g,' ').replace(/\b\w/g,c=>c.toUpperCase()) || '—'
export const pick = (obj:any, ...keys:string[]) => { for(const k of keys) if(obj?.[k]!==undefined && obj?.[k]!==null) return obj[k]; return '' }
