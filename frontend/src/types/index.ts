export type Project = { id:string; name:string; category?:string; original_request?:string; status?:string; created_at?:string; updated_at?:string }
export type Row = Record<string, any>
export type PageKey = 'Dashboard'|'Projects'|'Analysis'|'Requirements'|'Clarifications'|'Brief'|'Scope'|'Evidence'|'Reports'|'Settings'
