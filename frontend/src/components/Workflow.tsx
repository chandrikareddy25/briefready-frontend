import {useEffect,useState} from 'react'
import {api} from '../api'
import {Notice} from './Panel'
export type Row=Record<string,any>
export const rows=(v:unknown):Row[]=>Array.isArray(v)?v:[]
export const text=(v:unknown):string=>v==null?'':Array.isArray(v)?v.map(text).join(' · '):typeof v==='object'?Object.entries(v).map(([k,x])=>`${k.replaceAll('_',' ')}: ${text(x)}`).join(' · '):String(v)
export function useWorkflow(id:string,paths:string[]){const [data,setData]=useState<any[]>([]),[error,setError]=useState(''),[busy,setBusy]=useState(false),[message,setMessage]=useState('');const base=`/api/projects/${id}`;async function load(){if(id)setData(await Promise.all(paths.map(p=>api.get(base+p))))}async function act(fn:()=>Promise<unknown>,msg='Saved successfully.'){setBusy(true);setError('');setMessage('');try{await fn();await load();setMessage(msg)}catch(e){setError(e instanceof Error?e.message:String(e))}finally{setBusy(false)}}useEffect(()=>{setData([]);if(id)void act(async()=>{},'')},[id]);return {data,error,busy,message,base,act}}
export function Feedback({w}:{w:ReturnType<typeof useWorkflow>}){return <>{w.error&&<Notice tone="error">{w.error}</Notice>}{w.message&&<Notice tone="success">{w.message}</Notice>}</>}
export function Heading({title,subtitle}:{title:string;subtitle:string}){return <header className="wf-heading"><h1>{title}</h1><p>{subtitle}</p></header>}
export function Facts({items}:{items:[string,unknown][]}){return <div className="wf-facts">{items.map(([k,v])=><div key={k}><small>{k}</small><strong>{text(v)||'—'}</strong></div>)}</div>}
