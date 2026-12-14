import type {ReactNode} from 'react'
import type {PageKey} from '../types'
import Sidebar from './Sidebar'
import Topbar from './Topbar'
export default function Shell({page,setPage,children}:{page:PageKey;setPage:(p:PageKey)=>void;children:ReactNode}){return <div className="shell"><Sidebar page={page} setPage={setPage}/><main className="main"><Topbar page={page}/><div className="page-wrap">{children}</div></main></div>}