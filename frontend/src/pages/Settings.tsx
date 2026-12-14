import {useEffect,useState} from 'react'
import {api,API_BASE_URL} from '../api'
import {Panel,Notice} from '../components/Panel'
type Status={provider:string;ollama_configured:boolean;openrouter_configured:boolean}
export default function Settings(){
 const [status,setStatus]=useState<Status|null>(null),[error,setError]=useState(''),[loading,setLoading]=useState(false)
 async function refresh(){setLoading(true);setError('');setStatus(null);try{setStatus(await api.get<Status>('/api/ai/status'))}catch(e){setError(e instanceof Error?e.message:'Backend unavailable.')}finally{setLoading(false)}}
 useEffect(()=>{void refresh()},[])
 return <><h1>Settings</h1><Panel title="AI processing" action={<button className="secondary" disabled={loading} onClick={()=>void refresh()}>Refresh status</button>}><p>Local development uses Ollama; cloud deployment uses OpenRouter. The backend selects the configured provider.</p>{loading&&<p>Checking configuration…</p>}{error&&<Notice tone="error">{error}</Notice>}{status&&<><p>Configured provider: <strong>{status.provider==='ollama'?'Ollama':status.provider==='openrouter'?'OpenRouter':status.provider}</strong></p><p>{(status.provider==='ollama'&&status.ollama_configured)||(status.provider==='openrouter'&&status.openrouter_configured)?'Configuration detected.':'Provider configuration incomplete.'}</p><small>Configuration status does not confirm live model availability.</small></>}<p className="muted">API keys remain server-side. If AI processing fails, no sample requirements are generated.</p></Panel><Panel title="Service connection"><p>Backend API: <code>{API_BASE_URL||'Same origin'}</code></p><p className="muted">Set VITE_API_BASE_URL before building for a separately hosted backend.</p></Panel></>
}
