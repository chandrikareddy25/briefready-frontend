import type {ReactNode} from 'react'
export function Panel({title,action,children}:{title:string;action?:ReactNode;children:ReactNode}){return <section className="panel"><header className="panel-head"><h2>{title}</h2>{action}</header>{children}</section>}
export function Empty({children='Nothing to display yet.'}:{children?:ReactNode}){return <div className="empty">{children}</div>}
export function Notice({children,tone='info'}:{children:ReactNode;tone?:'info'|'error'|'success'}){return <div className={`notice ${tone}`}>{children}</div>}
export function Field({label,children}:{label:string;children:ReactNode}){return <label className="field"><span>{label}</span>{children}</label>}
