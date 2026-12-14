
import { useEffect, useState } from 'react'
import {
  Activity, ArrowRight, ArrowUpRight, Bell, Check, ChevronDown,
  CircleHelp, Clock3, CloudUpload, FileCheck2, FileText, Folder,
  LayoutDashboard, Menu, Plus, Search, Settings,
  ShieldCheck, Sparkles, X, ChartNoAxesColumnIncreasing
} from 'lucide-react'
import './App.css'
import { getProjects, createProject as createProjectAPI } from './api'
import type { Project } from './api'
import ProjectsPage from './pages/Projects'
import AnalysisPage from './pages/RequestAnalysis'
import RequirementsPage from './pages/Requirements'
import ClarificationsPage from './pages/ClarificationStudio'
import BriefPage from './pages/Brief'
import ScopePage from './pages/ScopeVersions'
import EvidencePage from './pages/EvidenceVerification'
import ReportsPage from './pages/Reports'
import SettingsPage from './pages/Settings'
import './styles/Shared.css'
import './styles/Projects.css'
import './styles/RequestAnalysis.css'
import './styles/Requirements.css'
import './styles/ClarificationStudio.css'
import './styles/ScopeVersions.css'
import './styles/EvidenceVerification.css'
import './styles/Reports.css'
import './styles/Workflow.css'


const navigation = [
  {
    label: 'PROJECT WORKSPACE',
    items: [
      { name: 'New Project', icon: Plus },
      { name: 'My Projects', icon: Folder },
      { name: 'Analytics', icon: ChartNoAxesColumnIncreasing },
    ],
  },
  {
    label: 'INTELLIGENCE',
    items: [
      { name: 'Request Analysis', icon: FileText },
      { name: 'Clarification Studio', icon: CircleHelp },
      { name: 'Project Brief', icon: FileText },
      { name: 'Scope & Versions', icon: Activity },
    ],
  },
  {
    label: 'DELIVERY',
    items: [
      { name: 'Requirements', icon: FileCheck2 },
      { name: 'Evidence & Verification', icon: ShieldCheck },
      { name: 'Reports', icon: CloudUpload },
    ],
  },
  {
    label: 'CONFIGURATION',
    items: [
      { name: 'Settings', icon: Settings },
      { name: 'Help & Support', icon: CircleHelp },
    ],
  },
]

function formatUpdatedDate(dateValue: string) {
  if (!dateValue) return 'Recently'

  const date = new Date(dateValue)
  if (Number.isNaN(date.getTime())) return 'Recently'

  const difference = Date.now() - date.getTime()
  const minutes = Math.floor(difference / 60000)
  const hours = Math.floor(difference / 3600000)
  const days = Math.floor(difference / 86400000)

  if (minutes < 1) return 'Just now'
  if (minutes < 60) return `${minutes}m ago`
  if (hours < 24) return `${hours}h ago`
  if (days === 1) return '1 day ago'
  if (days < 30) return `${days} days ago`

  return date.toLocaleDateString()
}

function JourneyArtwork() {
  return (
    <svg className="ribbon-art" viewBox="0 0 1200 250" preserveAspectRatio="none" aria-hidden="true">
      <defs>
        <linearGradient id="forestRibbon" x1="0" x2="1" y1="0" y2="0">
          <stop offset="0%" stopColor="#a5b5a1" />
          <stop offset="45%" stopColor="#456b5b" />
          <stop offset="100%" stopColor="#a5b5a1" />
        </linearGradient>
        <linearGradient id="goldRibbon" x1="0" x2="1">
          <stop offset="0%" stopColor="#e6d2a5" />
          <stop offset="50%" stopColor="#c5a46d" />
          <stop offset="100%" stopColor="#e6d2a5" />
        </linearGradient>
      </defs>
      <path
        className="ribbon-shadow"
        d="M-30 135 C160 35 250 220 430 145 S700 35 850 95 S1080 210 1230 105"
      />
      <path className="ribbon-green" d="M-30 135 C160 35 250 220 430 145 S700 35 850 95 S1080 210 1230 105" />
      <path className="ribbon-gold" d="M-30 105 C160 10 270 190 430 115 S700 5 850 65 S1080 180 1230 75" />
      <path className="ribbon-highlight" d="M-30 135 C160 35 250 220 430 145 S700 35 850 95 S1080 210 1230 105" />
    </svg>
  )
}

function App() {
  const [projects, setProjects] = useState<Project[]>([])
  const [activePage, setActivePage] = useState('Dashboard')
  const [selectedProjectId, setSelectedProjectId] = useState('')
  const [modalOpen, setModalOpen] = useState(false)
  const [projectName, setProjectName] = useState('')
  const [projectCategory, setProjectCategory] = useState('General')
  const [originalRequest, setOriginalRequest] = useState('')
  const [search, setSearch] = useState('')
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [loading, setLoading] = useState(true)
  const [creating, setCreating] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    loadProjects()
  }, [])

  const loadProjects = async () => {
    try {
      setLoading(true)
      setError('')
      const data = await getProjects()
      setProjects(data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load projects.')
    } finally {
      setLoading(false)
    }
  }

  const openNewProject = () => {
    setProjectName('')
    setProjectCategory('General')
    setOriginalRequest('')
    setError('')
    setModalOpen(true)
  }

  const createProject = async () => {
    const name = projectName.trim()
    const category = projectCategory.trim() || 'General'
    const request = originalRequest.trim()

    if (!name || !request || creating) return

    try {
      setCreating(true)
      setError('')

      const newProject = await createProjectAPI({
        name,
        category,
        original_request: request,
      })

      setProjects(current => [
        newProject,
        ...current.filter(project => project.id !== newProject.id),
      ])

      setModalOpen(false)
      setSelectedProjectId(newProject.id)
      setActivePage('My Projects')
      setProjectName('')
      setProjectCategory('General')
      setOriginalRequest('')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to create project.')
    } finally {
      setCreating(false)
    }
  }

  const selectNavigation = (name: string) => {
    if (name === 'New Project') {
      openNewProject()
    } else {
      setActivePage(name)
      void loadProjects()
    }
    setSidebarOpen(false)
  }

  const filteredProjects = projects.filter(project =>
    project.name.toLowerCase().includes(search.toLowerCase())
  )

  const pendingApprovalCount = projects.filter(
    project => project.status.toLowerCase() === 'pending approval'
  ).length

  const inProgressCount = projects.filter(
    project => project.status.toLowerCase() === 'in progress'
  ).length

  const featuredProject = filteredProjects[0]

  return (
    <div className="app-shell">
      {sidebarOpen && (
        <button
          className="mobile-backdrop"
          onClick={() => setSidebarOpen(false)}
          aria-label="Close menu"
        />
      )}

      <aside className={`sidebar ${sidebarOpen ? 'sidebar-open' : ''}`}>
        <div className="brand">
          <div className="brand-symbol">✦</div>
          <div>
            <div className="brand-name">BriefReady</div>
            <div className="brand-tag">CLARITY. DELIVERED.</div>
          </div>
        </div>

        <div className="sidebar-divider" />

        <button
          className={`nav-item dashboard-link ${activePage === 'Dashboard' ? 'selected' : ''}`}
          onClick={() => selectNavigation('Dashboard')}
        >
          <LayoutDashboard size={19} />
          <span>Dashboard</span>
          <ChevronDown className="nav-chevron" size={16} />
        </button>

        {navigation.map(group => (
          <div className="nav-group" key={group.label}>
            <div className="nav-label">{group.label}</div>
            {group.items.map(item => {
              const Icon = item.icon
              return (
                <button
                  key={item.name}
                  className={`nav-item ${activePage === item.name ? 'selected' : ''}`}
                  onClick={() => selectNavigation(item.name)}
                >
                  <Icon size={18} />
                  <span>{item.name}</span>
                </button>
              )
            })}
          </div>
        ))}

        <div className="sidebar-bottom">
          <div className="sidebar-star">✦</div>
          <p>Turning requests<br />into verified delivery.</p>
          <div className="sidebar-footer">BRIEFREADY <span>•</span> CLARITY, DELIVERED.</div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <button
            className="mobile-menu"
            onClick={() => setSidebarOpen(true)}
            aria-label="Open menu"
          >
            <Menu size={21} />
          </button>

          <label className="search-box">
            <Search size={18} />
            <input
              value={search}
              onChange={event => setSearch(event.target.value)}
              placeholder="Search projects..."
            />
            <kbd>⌘ K</kbd>
          </label>

          <button className="notification-button" aria-label="Notifications">
            <Bell size={21} />
          </button>

          <button className="profile-button">
            <div className="profile-avatar">BR</div>
            <span>
              <strong>Workspace</strong>
              <small>Project dashboard</small>
            </span>
            <ChevronDown size={16} />
          </button>
        </header>

        {activePage === 'Dashboard' ? (
          <div className="dashboard-content">
            <section className="welcome-section">
              <div>
                <div className="welcome-rule" />
                <h1>Welcome to BriefReady.</h1>
                <p>Let’s turn your next request into clarity.</p>
              </div>
              <button className="create-button" onClick={openNewProject}>
                <Plus size={19} /> Create new project
              </button>
            </section>

            {error && !modalOpen && (
              <div className="error-message" role="alert">
                {error}
                <button onClick={loadProjects}>Retry</button>
              </div>
            )}

            <section className="stats-grid">
              <StatCard
                icon={<Folder size={23} />}
                value={loading ? '—' : String(projects.length).padStart(2, '0')}
                label="Total Projects"
                tone="gold"
              />
              <StatCard
                icon={<Check size={23} />}
                value={loading ? '—' : String(pendingApprovalCount).padStart(2, '0')}
                label="Awaiting Approval"
                tone="sage"
              />
              <StatCard
                icon={<Activity size={23} />}
                value={loading ? '—' : String(inProgressCount).padStart(2, '0')}
                label="In Progress"
                tone="mist"
              />
              <StatCard
                icon={<ShieldCheck size={23} />}
                value="—"
                label="Verified Coverage"
                tone="gold"
              />
            </section>

            <section className="journey-section">
              <div className="section-heading">
                <span className="gold-star">✦</span>
                <h2>Your Project Journey</h2>
                <span className="section-caption">FROM REQUEST TO VERIFIED DELIVERY</span>
              </div>
              <div className="journey-visual">
                <JourneyArtwork />
                <div className="journey-steps">
                  <JourneyStep number="1" title="Understand" detail="Analyse requests" icon={<FileText size={25} />} />
                  <JourneyStep number="2" title="Define" detail="Build requirements" icon={<FileCheck2 size={25} />} />
                  <JourneyStep number="3" title="Verify" detail="Check evidence" icon={<ShieldCheck size={25} />} />
                  <JourneyStep number="4" title="Deliver" detail="Generate reports" icon={<Check size={27} />} complete />
                </div>
              </div>
            </section>

            <section className="lower-grid">
              <div className="content-panel continue-panel">
                <PanelHeading
                  title="Continue Working"
                  action="View all"
                  onAction={() => setActivePage('My Projects')}
                />

                {loading ? (
                  <EmptyState text="Loading your projects..." />
                ) : featuredProject ? (
                  <>
                    <div className="featured-project">
                      <div className="project-art project-art-main"><span>BR</span></div>
                      <div className="featured-info">
                        <span className="status-pill review">{featuredProject.status}</span>
                        <h3>{featuredProject.name}</h3>
                        <p>{featuredProject.category}</p>
                        <div className="project-meta">
                          <span>
                            <Clock3 size={13} />
                            Updated: {formatUpdatedDate(featuredProject.updated_at)}
                          </span>
                        </div>
                        <button
                          className="continue-button"
                          onClick={() => {setSelectedProjectId(featuredProject.id);setActivePage('Request Analysis')}}
                        >
                          Continue <ArrowRight size={15} />
                        </button>
                      </div>
                    </div>

                    <div className="project-list">
                      {filteredProjects.slice(1, 3).map((project, index) => (
                        <div className="project-list-item" key={project.id}>
                          <div className={`project-thumb thumb-${index + 1}`}>{index + 1}</div>
                          <div className="project-list-copy">
                            <strong>{project.name}</strong>
                            <span>Updated {formatUpdatedDate(project.updated_at)}</span>
                          </div>
                          <span className="status-pill review">{project.status}</span>
                        </div>
                      ))}
                    </div>
                  </>
                ) : (
                  <EmptyState text="No projects found. Create your first project to get started." />
                )}
              </div>

              <div className="content-panel activity-panel">
                <PanelHeading title="Project Activity" />
                <EmptyState text="Project activity will appear here as you work with requirements, clarifications and evidence." />
              </div>

              <div className="content-panel insights-panel">
                <PanelHeading title="Quick Insights" />
                <div className="insight-content">
                  <div className="donut-wrap">
                    <div className="donut-chart">
                      <div>
                        <strong>—</strong>
                        <span>Coverage<br />not yet measured</span>
                      </div>
                    </div>
                  </div>
                  <div className="insight-legend">
                    <div><i className="legend-covered" /><span>Covered</span><strong>—</strong></div>
                    <div><i className="legend-partial" /><span>Partial</span><strong>—</strong></div>
                    <div><i className="legend-missing" /><span>Missing</span><strong>—</strong></div>
                  </div>
                </div>
                <button
                  className="intelligence-banner"
                  onClick={() => setActivePage('Request Analysis')}
                >
                  <span className="intelligence-icon"><Sparkles size={22} /></span>
                  <span className="intelligence-copy">
                    <strong>BriefReady Intelligence</strong>
                    <small>Turn unclear requests into structured requirements.</small>
                  </span>
                  <span className="intelligence-arrow"><ArrowRight size={17} /></span>
                </button>
              </div>
            </section>

            <footer className="dashboard-footer">
              <span>BRIEFREADY <i>•</i> CLARITY, DELIVERED.</span>
              <span>UNDERSTAND <i>→</i> DEFINE <i>→</i> VERIFY <i>→</i> DELIVER</span>
            </footer>
          </div>
        ) : (
          <div className="workflow-page" key={activePage + selectedProjectId}>
            { !['My Projects','Settings','Analytics','Help & Support'].includes(activePage) && <div className="wf-context"><label>Active project <select value={selectedProjectId} onChange={e=>setSelectedProjectId(e.target.value)}><option value="">Select project</option>{projects.map(p=><option key={p.id} value={p.id}>{p.name}</option>)}</select></label></div> }
            {activePage === 'My Projects' && <ProjectsPage select={id => { void loadProjects(); setSelectedProjectId(id); setActivePage('Request Analysis') }} />}
            {activePage === 'Request Analysis' && selectedProjectId && <AnalysisPage projectId={selectedProjectId} />}
            {activePage === 'Clarification Studio' && selectedProjectId && <ClarificationsPage projectId={selectedProjectId} />}
            {activePage === 'Project Brief' && selectedProjectId && <BriefPage projectId={selectedProjectId} />}
            {activePage === 'Scope & Versions' && selectedProjectId && <ScopePage projectId={selectedProjectId} />}
            {activePage === 'Requirements' && selectedProjectId && <RequirementsPage projectId={selectedProjectId} />}
            {activePage === 'Evidence & Verification' && selectedProjectId && <EvidencePage projectId={selectedProjectId} />}
            {activePage === 'Reports' && selectedProjectId && <ReportsPage projectId={selectedProjectId} />}
            {activePage === 'Settings' && <SettingsPage />}
            {activePage === 'Analytics' && <section className="placeholder-page"><span className="eyebrow">WORKSPACE OVERVIEW</span><h1>Analytics</h1><p>Project analytics will become available as verified project data accumulates.</p></section>}
            {activePage === 'Help & Support' && <section className="placeholder-page"><span className="eyebrow">BRIEFREADY SUPPORT</span><h1>Help & Support</h1><p>Use the workflow modules to analyse requests, clarify decisions and verify evidence.</p></section>}
            {activePage !== 'My Projects' && activePage !== 'Settings' && activePage !== 'Analytics' && activePage !== 'Help & Support' && !selectedProjectId && <div className="error-message">Select a project first in My Projects.</div>}
            {selectedProjectId && activePage !== 'My Projects' && <div className="project-context-strip"><span>Active project: {projects.find(p => p.id === selectedProjectId)?.name || 'Selected project'}</span><button className="view-link" onClick={() => setActivePage('My Projects')}>Change project</button></div>}
            <button className="back-dashboard" onClick={() => {setActivePage('Dashboard');void loadProjects()}}><ArrowRight size={16} /> Return to dashboard</button>
          </div>
        )}
      </main>

      {modalOpen && (
        <div
          className="modal-backdrop"
          onMouseDown={event => {
            if (event.target === event.currentTarget && !creating) {
              setModalOpen(false)
            }
          }}
        >
          <div className="new-project-modal">
            <button
              className="modal-close"
              onClick={() => !creating && setModalOpen(false)}
              aria-label="Close"
              disabled={creating}
            >
              <X size={19} />
            </button>

            <div className="modal-symbol"><Sparkles size={23} /></div>
            <span className="eyebrow">START WITH CLARITY</span>
            <h2>Create a project</h2>
            <p>Enter the project details and the original request you received from your client.</p>

            <label className="field-label" htmlFor="project-name">Project name</label>
            <input
              id="project-name"
              autoFocus
              value={projectName}
              onChange={event => setProjectName(event.target.value)}
              placeholder="e.g. Website redesign"
              disabled={creating}
            />

            <label className="field-label" htmlFor="project-category">Project category</label>
            <input
              id="project-category"
              value={projectCategory}
              onChange={event => setProjectCategory(event.target.value)}
              placeholder="e.g. Web Development"
              disabled={creating}
            />

            <label className="field-label" htmlFor="original-request">Original client request</label>
            <textarea
              id="original-request"
              value={originalRequest}
              onChange={event => setOriginalRequest(event.target.value)}
              placeholder="Paste the original project request here..."
              rows={5}
              disabled={creating}
            />

            {error && (
              <div className="error-message" role="alert">
                {error}
              </div>
            )}

            <div className="modal-actions">
              <button
                className="modal-cancel"
                onClick={() => setModalOpen(false)}
                disabled={creating}
              >
                Cancel
              </button>
              <button
                className="modal-create"
                onClick={createProject}
                disabled={!projectName.trim() || !originalRequest.trim() || creating}
              >
                {creating ? 'Creating...' : 'Create project'}
                {!creating && <ArrowRight size={15} />}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

function StatCard({
  icon,
  value,
  label,
  tone,
}: {
  icon: React.ReactNode
  value: string
  label: string
  tone: string
}) {
  return (
    <div className="stat-card">
      <div className={`stat-icon ${tone}`}>{icon}</div>
      <div className="stat-copy">
        <div className="stat-value">{value}</div>
        <div className="stat-label">{label}</div>
      </div>
      <ArrowUpRight className="stat-trend" size={14} />
    </div>
  )
}

function JourneyStep({
  number,
  title,
  detail,
  icon,
  complete = false,
}: {
  number: string
  title: string
  detail: string
  icon: React.ReactNode
  complete?: boolean
}) {
  return (
    <div className="journey-step">
      <div className={`journey-node ${complete ? 'journey-complete' : ''}`}>{icon}</div>
      <h3>{number}. {title}</h3>
      <p>{detail}</p>
    </div>
  )
}

function PanelHeading({
  title,
  action,
  onAction,
}: {
  title: string
  action?: string
  onAction?: () => void
}) {
  return (
    <div className="panel-heading">
      <h2>{title}</h2>
      {action && (
        <button className="view-link" onClick={onAction}>
          {action} <ArrowRight size={14} />
        </button>
      )}
    </div>
  )
}

function EmptyState({ text }: { text: string }) {
  return <div className="empty-state">{text}</div>
}

export default App


