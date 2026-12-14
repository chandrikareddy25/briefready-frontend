import {useEffect,useState} from 'react'
import {FolderKanban,CheckCircle2,Activity,ArrowUpRight} from 'lucide-react'
import {api} from '../api'
import type {Project} from '../types'
import {Panel,Empty,Notice} from '../components/Panel'
import {prettyDate} from '../utils/format'
export default function Dashboard({openProject}:{openProject:(id:string)=>void}){
 const [projects,setProjects]=useState<Project[]>([]),[error,setError]=useState(''),[busy,setBusy]=useState(true)
 useEffect(()=>{api.get<Project[]>('/api/projects').then(setProjects).catch(e=>setError(e.message)).finally(()=>setBusy(false))},[])
 const count=(s:string)=>projects.filter(p=>(p.status||'').toLowerCase()===s).length
 return <><div className="welcome"><div><span className="eyebrow">YOUR WORKSPACE</span><h1>Welcome to BriefReady.</h1><p>Bring clarity to every project request.</p></div></div>{error&&<Notice tone="error">{error}</Notice>}<div className="stats"><div className="stat"><FolderKanban/><b>{busy?'—':projects.length}</b><span>Total projects</span></div><div className="stat"><CheckCircle2/><b>{busy?'—':count('pending approval')}</b><span>Awaiting approval</span></div><div className="stat"><Activity/><b>{busy?'—':count('in progress')}</b><span>In progress</span></div></div><Panel title="Recent projects" action={<span className="muted">{projects.length} total</span>}>{busy?<Empty>Loading projects…</Empty>:projects.length===0?<Empty>Create your first project to get started.</Empty>:<div className="table-wrap"><table><thead><tr><th>Project</th><th>Category</th><th>Status</th><th>Updated</th><th></th></tr></thead><tbody>{projects.slice(0,8).map(p=><tr key={p.id}><td><b>{p.name}</b></td><td>{p.category||'General'}</td><td><span className="pill">{p.status||'New'}</span></td><td>{prettyDate(p.updated_at)}</td><td><button className="icon-button" onClick={()=>openProject(p.id)}><ArrowUpRight size={17}/></button></td></tr>)}</tbody></table></div>}</Panel></>
}
import '../styles/Dashboard.css'
