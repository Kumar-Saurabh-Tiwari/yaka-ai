import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import {
  Activity,
  ArrowRight,
  Bell,
  ChevronRight,
  CircleUserRound,
  FolderKanban,
  Gauge,
  LogOut,
  Plus,
  ShieldCheck,
  Sparkles,
  Target as TargetIcon,
  Zap,
} from 'lucide-react'
import { api } from './api'
import type { Assessment, Finding, Project, Target, User } from './api'
import './App.css'

type AuthMode = 'login' | 'register'
type WorkspaceSection = 'overview' | 'projects' | 'assessments' | 'targets' | 'providers'

const modeDetails = {
  Quick: { icon: Zap, copy: 'Fast surface review', time: '~2 min' },
  Standard: { icon: ShieldCheck, copy: 'Balanced coverage', time: '~8 min' },
  Deep: { icon: Sparkles, copy: 'Comprehensive analysis', time: '~20 min' },
}

function App() {
  const [token, setToken] = useState(localStorage.getItem('yaka_token'))
  const [user, setUser] = useState<User | null>(null)
  const [projects, setProjects] = useState<Project[]>([])
  const [selectedProject, setSelectedProject] = useState<Project | null>(null)
  const [assessments, setAssessments] = useState<Assessment[]>([])
  const [selectedAssessment, setSelectedAssessment] = useState<Assessment | null>(null)
  const [assessmentFindings, setAssessmentFindings] = useState<Finding[]>([])
  const [findingRemediations, setFindingRemediations] = useState<Record<string, Array<Record<string, unknown>>>>({})
  const [findingsLoading, setFindingsLoading] = useState(false)
  const [remediationLoading, setRemediationLoading] = useState<string | null>(null)
  const [notice, setNotice] = useState('')
  const [targets, setTargets] = useState<Target[]>([])
  const [providers, setProviders] = useState<import('./api').Provider[]>([])
  const [providerName, setProviderName] = useState('Local Ollama')
  const [providerUrl, setProviderUrl] = useState('http://localhost:11434')
  const [providerModel, setProviderModel] = useState('qwen3.5:4b')
  const [providerResult, setProviderResult] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [authMode, setAuthMode] = useState<AuthMode>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [projectName, setProjectName] = useState('')
  const [projectDescription, setProjectDescription] = useState('')
  const [targetKind, setTargetKind] = useState('repository')
  const [targetLocator, setTargetLocator] = useState('')
  const [ownerReference, setOwnerReference] = useState('')
  const [authorizationAiLoading, setAuthorizationAiLoading] = useState(false)
  const [assessmentMode, setAssessmentMode] = useState<keyof typeof modeDetails>('Standard')
  const [showProject, setShowProject] = useState(false)
  const [showTarget, setShowTarget] = useState(false)
  const [activeSection, setActiveSection] = useState<WorkspaceSection>('overview')

  function navigateTo(section: WorkspaceSection) {
    setActiveSection(section)
  }

  useEffect(() => {
    if (!token) return
    setLoading(true)
    Promise.all([api.me(), api.projects()])
      .then(([currentUser, currentProjects]) => {
        setUser(currentUser)
        setProjects(currentProjects)
        setSelectedProject(currentProjects[0] ?? null)
      })
      .catch((caught) => {
        const status = (caught as Error & { status?: number }).status
        if (status === 401) {
          localStorage.removeItem('yaka_token')
          setToken(null)
          setUser(null)
          setError('Your session has expired. Please log in again.')
          return
        }
        setError(caught instanceof Error ? caught.message : 'Unable to load workspace')
      })
      .finally(() => setLoading(false))
  }, [token])

  useEffect(() => {
    if (!selectedProject) {
      setAssessments([])
      return
    }
    let active = true
    let timeoutId: number | undefined
    const refresh = async () => {
      try {
        const items = await api.assessments(selectedProject.id)
        if (!active) return
        setAssessments(items)
        const hasActiveAssessment = items.some((assessment) =>
          ['queued', 'running'].includes(assessment.status.toLowerCase()),
        )
        if (hasActiveAssessment) {
          timeoutId = window.setTimeout(refresh, 3000)
        }
      } catch {
        // A transient polling failure should not create a tight request loop.
        if (active) timeoutId = window.setTimeout(refresh, 5000)
      }
    }
    refresh()
    return () => {
      active = false
      if (timeoutId !== undefined) window.clearTimeout(timeoutId)
    }
  }, [selectedProject])

  useEffect(() => {
    if (!token) return
    api.providers().then(setProviders).catch(() => setProviders([]))
  }, [token])

  async function createProvider(event: FormEvent) {
    event.preventDefault()
    setError('')
    setProviderResult('')
    try {
      const provider = await api.createProvider(providerName, providerUrl, providerModel)
      setProviders((current) => [provider, ...current])
      setProviderResult('Ollama provider saved.')
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Unable to save provider')
    }
  }

  async function testProvider(providerId: string) {
    setProviderResult('')
    try {
      const result = await api.testProvider(providerId)
      setProviderResult(`${String(result.status)} — ${String(result.model ?? '')}`)
    } catch (caught) {
      setProviderResult(caught instanceof Error ? caught.message : 'Provider test failed')
    }
  }

  async function openAssessment(assessment: Assessment) {
    setSelectedAssessment(assessment)
    setFindingsLoading(true)
    try {
      const findings = await api.findings(assessment.id)
      setAssessmentFindings(findings)
      const remediationEntries = await Promise.all(
        findings.map(async (finding) => [finding.id, await api.remediations(finding.id)] as const),
      )
      setFindingRemediations(Object.fromEntries(remediationEntries))
    } catch (caught) {
      setAssessmentFindings([])
      setError(caught instanceof Error ? caught.message : 'Could not load findings')
    } finally {
      setFindingsLoading(false)
    }

    useEffect(() => {
      if (!selectedAssessment) return
      if (!['queued', 'running'].includes(selectedAssessment.status.toLowerCase())) return
      let active = true
      let timeoutId: number | undefined
      const refreshDetail = async () => {
        try {
          const items = await api.assessments(selectedAssessment.project_id)
          const latest = items.find((item) => item.id === selectedAssessment.id)
          if (!active || !latest) return
          setSelectedAssessment(latest)
          if (['queued', 'running'].includes(latest.status.toLowerCase())) {
            timeoutId = window.setTimeout(refreshDetail, 1500)
          } else {
            setAssessmentFindings(await api.findings(latest.id))
          }
        } catch {
          if (active) timeoutId = window.setTimeout(refreshDetail, 3000)
        }
      }
      timeoutId = window.setTimeout(refreshDetail, 1500)
      return () => {
        active = false
        if (timeoutId !== undefined) window.clearTimeout(timeoutId)
      }
    }, [selectedAssessment?.id, selectedAssessment?.status])
  }

  async function downloadReport(format: string) {
    if (!selectedAssessment) return
    try {
      const blob = await api.downloadReport(selectedAssessment.id, format)
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `yaka-${selectedAssessment.id}.${format === 'markdown' ? 'md' : format}`
      document.body.appendChild(link)
      link.click()
      link.remove()
      URL.revokeObjectURL(url)
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not download report')
    }
  }

  async function remediateFinding(findingId: string) {
    if (remediationLoading) return
    setRemediationLoading(findingId)
    setNotice('')
    setError('')
    try {
      await api.remediateFinding(findingId)
      const records = await api.remediations(findingId)
      setFindingRemediations((current) => ({ ...current, [findingId]: records }))
      setNotice('Ollama remediation generated successfully.')
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not create remediation')
    } finally {
      setRemediationLoading(null)
    }
  }

  async function approveRemediation(findingId: string, remediationId: string) {
    try {
      await api.approveRemediation(findingId, remediationId)
      const records = await api.remediations(findingId)
      setFindingRemediations((current) => ({ ...current, [findingId]: records }))
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not approve remediation')
    }
  }

  async function submitAuth(event: FormEvent) {
    event.preventDefault()
    setError('')
    setLoading(true)
    try {
      if (authMode === 'register') await api.register(email, password)
      const login = await api.login(email, password)
      localStorage.setItem('yaka_token', login.access_token)
      setToken(login.access_token)
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Authentication failed')
    } finally {
      setLoading(false)
    }
  }

  async function createProject(event: FormEvent) {
    event.preventDefault()
    setError('')
    try {
      const created = await api.createProject(projectName, projectDescription)
      setProjects((current) => [created, ...current])
      setSelectedProject(created)
      setProjectName('')
      setProjectDescription('')
      setShowProject(false)
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not create project')
    }
  }

  async function createTarget(event: FormEvent) {
    event.preventDefault()
    if (!selectedProject) return
    setError('')
    try {
      const target = await api.createTarget(selectedProject.id, targetKind, targetLocator, ownerReference)
      setTargets((current) => [target, ...current])
      setTargetLocator('')
      setOwnerReference('')
      setShowTarget(false)
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not register target')
    }
  }

  async function suggestAuthorizationReference() {
    if (!targetLocator.trim()) {
      setError('Enter a URL or location before asking AI to draft an authorization reference.')
      return
    }
    setAuthorizationAiLoading(true)
    setError('')
    try {
      const prompt =
        `Draft one short authorization/ownership reference template for a ${targetKind} target at "${targetLocator}". ` +
        'Do not claim ownership or authorization is true. Include placeholders for owner, written approval/ticket, and date. Return only one sentence.'
      const result = await api.generatePrompt(prompt)
      setOwnerReference(result.response.trim().replace(/^["']|["']$/g, '').slice(0, 255))
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not generate authorization reference')
    } finally {
      setAuthorizationAiLoading(false)
    }
  }

  async function startAssessment() {
    if (!selectedProject) return
    const target = targets[0]
    if (!target) {
      setShowTarget(true)
      setError('Register an authorized target before starting an assessment.')
      return
    }
    setError('')
    try {
      const assessment = await api.createAssessment(selectedProject.id, target.id, assessmentMode)
      setAssessments((current) => [assessment, ...current])
      setActiveSection('assessments')
      setSelectedAssessment(null)
      setAssessmentFindings([])
      window.requestAnimationFrame(() => window.scrollTo({ top: 0, behavior: 'smooth' }))
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not start assessment')
    }
  }

  function logout() {
    localStorage.removeItem('yaka_token')
    setToken(null)
    setUser(null)
  }

  if (!token) {
    return (
      <main className="auth-shell">
        <div className="auth-orb orb-one" />
        <div className="auth-orb orb-two" />
        <section className="auth-card">
          <div className="brand-mark"><ShieldCheck size={27} /></div>
          <p className="eyebrow">YAKA AI SECURITY</p>
          <h1>{authMode === 'login' ? 'Welcome back' : 'Create your workspace'}</h1>
          <p className="auth-copy">
            {authMode === 'login'
              ? 'Sign in to continue your application security assessments.'
              : 'Start securing your applications with evidence-led analysis.'}
          </p>
          <form onSubmit={submitAuth}>
            <label>Email address<input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required /></label>
            <label>Password<input type="password" value={password} onChange={(event) => setPassword(event.target.value)} required minLength={authMode === 'register' ? 12 : 1} /></label>
            {error && <div className="error">{error}</div>}
            <button className="primary-button" disabled={loading}>
              {loading ? 'Please wait...' : authMode === 'login' ? 'Sign in' : 'Create account'}
              <ArrowRight size={18} />
            </button>
          </form>
          <button className="switch-auth" onClick={() => setAuthMode(authMode === 'login' ? 'register' : 'login')}>
            {authMode === 'login' ? 'New to YAKA? Create an account' : 'Already have an account? Sign in'}
          </button>
        </section>
      </main>
    )
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar-brand"><div className="brand-mark small"><ShieldCheck size={21} /></div><span>YAKA<span>.AI</span></span></div>
        <nav>
          <button type="button" className={activeSection === 'overview' ? 'active' : ''} onClick={() => navigateTo('overview')}><Gauge size={19} />Overview</button>
          <button type="button" className={activeSection === 'projects' ? 'active' : ''} onClick={() => navigateTo('projects')}><FolderKanban size={19} />Projects</button>
          <button type="button" className={activeSection === 'assessments' ? 'active' : ''} onClick={() => navigateTo('assessments')}><Activity size={19} />Assessments</button>
          <button type="button" className={activeSection === 'targets' ? 'active' : ''} onClick={() => navigateTo('targets')}><TargetIcon size={19} />Targets</button>
          <button type="button" className={activeSection === 'providers' ? 'active' : ''} onClick={() => navigateTo('providers')}><Sparkles size={19} />AI Providers</button>
        </nav>
        <div className="sidebar-footer">
          <div className="avatar">{user?.email.slice(0, 1).toUpperCase()}</div>
          <div><strong>{user?.email}</strong><span>{user?.role}</span></div>
          <button aria-label="Log out" onClick={logout}><LogOut size={18} /></button>
        </div>
      </aside>

      <main className="workspace" data-active={activeSection}>
        <header className="topbar">
          <div><p className="eyebrow">SECURITY COMMAND CENTER</p><h1>{activeSection.charAt(0).toUpperCase() + activeSection.slice(1)}</h1></div>
          <div className="top-actions"><button className="icon-button" aria-label="Notifications"><Bell size={19} /></button><button className="profile-button"><CircleUserRound size={20} />{user?.email}</button></div>
        </header>

        {error && <div className="banner error">{error}<button onClick={() => setError('')}>×</button></div>}

        <section className="hero-panel" id="overview">
          <div className="hero-glow" />
          <div>
            <span className="status-pill"><i /> Workspace operational</span>
            <h2>Protect what you build.</h2>
            <p>Turn authorized application targets into prioritized, evidence-backed security insights.</p>
          </div>
          <button className="glass-button" onClick={() => setShowProject(true)}><Plus size={18} />New project</button>
        </section>

        <section className="metrics">
          <article><span className="metric-icon peach"><FolderKanban size={20} /></span><div><p>Projects</p><strong>{projects.length}</strong></div></article>
          <article><span className="metric-icon violet"><Activity size={20} /></span><div><p>Assessments</p><strong>{assessments.length}</strong></div></article>
          <article><span className="metric-icon mint"><TargetIcon size={20} /></span><div><p>Authorized targets</p><strong>{targets.length}</strong></div></article>
        </section>

        <section className="content-grid">
          <div className="panel projects-panel" id="projects">
            <div className="panel-heading"><div><p className="eyebrow">WORKSPACE</p><h3>Projects</h3></div><button className="text-button" onClick={() => setShowProject(true)}>View all <ChevronRight size={16} /></button></div>
            {projects.length === 0 ? (
              <div className="empty-state"><FolderKanban size={28} /><h4>No projects yet</h4><p>Create one to register an authorized target.</p><button onClick={() => setShowProject(true)}>Create project</button></div>
            ) : (
              <div className="project-list">
                {projects.map((project) => (
                  <button className={selectedProject?.id === project.id ? 'project-row selected' : 'project-row'} key={project.id} onClick={() => setSelectedProject(project)}>
                    <span className="project-avatar"><FolderKanban size={18} /></span>
                    <div><strong>{project.name}</strong><small>{project.description || 'No description'}</small></div>
                    <ChevronRight size={17} />
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className="panel assessment-panel" id="assessments">
            <div className="panel-heading"><div><p className="eyebrow">ASSESSMENT</p><h3>Start a scan</h3></div></div>
            <p className="panel-copy">{selectedProject ? `Configure a scan for ${selectedProject.name}.` : 'Select or create a project first.'}</p>
            <div className="mode-grid">
              {(Object.keys(modeDetails) as Array<keyof typeof modeDetails>).map((mode) => {
                const details = modeDetails[mode]
                const Icon = details.icon
                return (
                  <button key={mode} className={assessmentMode === mode ? 'mode-card selected' : 'mode-card'} onClick={() => setAssessmentMode(mode)}>
                    <Icon size={19} /><strong>{mode}</strong><small>{details.copy}</small><span>{details.time}</span>
                  </button>
                )
              })}
            </div>
            <button className="primary-button full" onClick={startAssessment} disabled={!selectedProject}>Start assessment <ArrowRight size={18} /></button>
          </div>
        </section>

        <section className="panel recent" id="assessments-history">
          <div className="panel-heading"><div><p className="eyebrow">ACTIVITY</p><h3>Recent assessments</h3></div></div>
          {assessments.length === 0 ? (
            <div className="inline-empty">No assessments yet. Your new assessments will appear here.</div>
          ) : assessments.map((assessment) => (
            <button className="assessment-row assessment-row-button" type="button" key={assessment.id} onClick={() => openAssessment(assessment)}>
              <span className="assessment-icon"><Activity size={18} /></span>
              <div><strong>{assessment.mode} assessment</strong><small>{assessment.status}</small></div>
              <div className="progress"><i style={{ width: `${assessment.progress}%` }} /></div>
              <span>{assessment.progress}%</span>
            </button>
          ))}
        </section>

        {selectedAssessment && (
          <section className="panel assessment-detail">
            <div className="panel-heading">
              <div><p className="eyebrow">ASSESSMENT DETAIL</p><h3>{selectedAssessment.mode} assessment</h3></div>
              <button className="text-button" type="button" onClick={() => setSelectedAssessment(null)}>Close</button>
            </div>
            <div className="detail-summary">
              <div><small>Status</small><strong>{selectedAssessment.status}</strong></div>
              <div><small>Progress</small><strong>{selectedAssessment.progress}%</strong></div>
              <div><small>Findings</small><strong>{assessmentFindings.length}</strong></div>
              <div><small>Assessment ID</small><strong className="detail-id">{selectedAssessment.id}</strong></div>
            </div>
            <div className="detail-actions">
              {(['json', 'markdown', 'sarif', 'html', 'pdf'] as const).map((format) => (
                <button type="button" onClick={() => downloadReport(format)} key={format}>
                  {format === 'markdown' ? 'Markdown' : format.toUpperCase()} report
                </button>
              ))}
            </div>
            {findingsLoading ? (
              <div className="inline-empty">Loading findings...</div>
            ) : assessmentFindings.length === 0 ? (
              <div className="inline-empty">
                No persisted findings. This means the scanners returned no normalized findings or the assessment did not complete with persisted observations.
              </div>
            ) : (
              <div className="findings-list">
                {assessmentFindings.map((finding) => (
                  <article className="finding-card" key={finding.id}>
                    <div className="finding-heading">
                      <strong>{finding.title}</strong>
                      <span className={`severity ${finding.severity.toLowerCase()}`}>{finding.severity}</span>
                    </div>
                    <p>{finding.description}</p>
                    <dl>
                      <div><dt>Confidence</dt><dd>{Math.round(finding.confidence * 100)}%</dd></div>
                      <div><dt>Verification</dt><dd>{finding.verification_status}</dd></div>
                      <div><dt>File / line</dt><dd>{finding.file_path || 'N/A'}{finding.line ? `:${finding.line}` : ''}</dd></div>
                      <div><dt>CWE</dt><dd>{finding.cwe || 'N/A'}</dd></div>
                      <div><dt>OWASP</dt><dd>{finding.owasp || 'N/A'}</dd></div>
                    </dl>
                    <details><summary>Evidence</summary><pre>{finding.evidence}</pre></details>
                    <button
                      className={`remediation-action ${remediationLoading === finding.id ? 'loading' : ''}`}
                      type="button"
                      disabled={remediationLoading !== null}
                      onClick={() => remediateFinding(finding.id)}
                    >
                      {remediationLoading === finding.id ? (
                        <>
                          <span className="spinner" aria-hidden="true" />
                          Generating remediation…
                        </>
                      ) : (
                        <>
                          <Sparkles size={15} />
                          Generate Ollama remediation
                        </>
                      )}
                    </button>
                    {notice && <div className="success-notice">{notice}</div>}
                    {(findingRemediations[finding.id] || []).map((remediation) => (
                      <div className="remediation-card" key={String(remediation.id)}>
                        <div><b>Status:</b> {String(remediation.status)}</div>
                        <div><b>Root cause:</b> {String(remediation.root_cause)}</div>
                        <div><b>Suggested code:</b><pre>{String(remediation.suggested_code)}</pre></div>
                        <div><b>Rationale:</b> {String(remediation.rationale)}</div>
                        {remediation.status === 'pending_approval' && (
                          <button type="button" onClick={() => approveRemediation(finding.id, String(remediation.id))}>Approve (no automatic apply)</button>
                        )}
                      </div>
                    ))}
                  </article>
                ))}
              </div>
            )}
          </section>
        )}

        <section className="panel recent" id="targets">
          <div className="panel-heading">
            <div><p className="eyebrow">AUTHORIZED SCOPE</p><h3>Targets</h3></div>
            <button className="text-button" type="button" onClick={() => setShowTarget(true)}>Register target <Plus size={16} /></button>
          </div>
          {targets.length === 0 ? (
            <div className="inline-empty">No targets registered for this workspace.</div>
          ) : targets.map((target) => (
            <div className="assessment-row" key={target.id}>
              <span className="assessment-icon"><TargetIcon size={18} /></span>
              <div><strong>{target.kind}</strong><small>{target.locator}</small></div>
              <span>{target.authorization_confirmed ? 'Authorized' : 'Not authorized'}</span>
            </div>
          ))}
        </section>

        <section className="panel recent" id="providers">
          <div className="panel-heading"><div><p className="eyebrow">LOCAL AI</p><h3>Ollama providers</h3></div></div>
          <form className="provider-form" onSubmit={createProvider}>
            <label>Name<input value={providerName} onChange={(event) => setProviderName(event.target.value)} required /></label>
            <label>Ollama URL<input value={providerUrl} onChange={(event) => setProviderUrl(event.target.value)} required /></label>
            <label>Model<input value={providerModel} onChange={(event) => setProviderModel(event.target.value)} required /></label>
            <button className="primary-button" type="submit">Save Ollama provider</button>
          </form>
          {providerResult && <div className="target-note">{providerResult}</div>}
          {providers.map((provider) => (
            <div className="assessment-row" key={provider.id}>
              <Sparkles size={18} />
              <div><strong>{provider.name}</strong><small>{provider.model} · {provider.base_url}</small></div>
              <button className="text-button" type="button" onClick={() => testProvider(provider.id)}>Test connection</button>
            </div>
          ))}
        </section>
      </main>

      {showProject && (
        <div className="modal-backdrop" onMouseDown={() => setShowProject(false)}>
          <form className="modal" onSubmit={createProject} onMouseDown={(event) => event.stopPropagation()}>
            <p className="eyebrow">NEW PROJECT</p><h2>Create project</h2>
            <label>Project name<input value={projectName} onChange={(event) => setProjectName(event.target.value)} required maxLength={200} /></label>
            <label>Description<textarea value={projectDescription} onChange={(event) => setProjectDescription(event.target.value)} maxLength={5000} /></label>
            <div className="modal-actions"><button type="button" onClick={() => setShowProject(false)}>Cancel</button><button className="primary-button" type="submit">Create project</button></div>
          </form>
        </div>
      )}

      {showTarget && (
        <div className="modal-backdrop" onMouseDown={() => setShowTarget(false)}>
          <form className="modal" onSubmit={createTarget} onMouseDown={(event) => event.stopPropagation()}>
            <p className="eyebrow">AUTHORIZED TARGET</p><h2>Register target</h2>
            <label>Target type<select value={targetKind} onChange={(event) => setTargetKind(event.target.value)}><option value="repository">Git repository</option><option value="codebase">Codebase</option><option value="web">Web application</option><option value="api_spec">API specification</option></select></label>
            <label>URL or location<input value={targetLocator} onChange={(event) => setTargetLocator(event.target.value)} required /></label>
            <label>
              Authorization / ownership reference
              <div className="authorization-input-row">
                <input value={ownerReference} onChange={(event) => setOwnerReference(event.target.value)} required placeholder="Ticket, owner, or written authorization" />
                <button
                  type="button"
                  className="ai-authorization-button"
                  onClick={suggestAuthorizationReference}
                  disabled={authorizationAiLoading}
                  title="Generate an authorization reference draft with local Ollama"
                  aria-label="Generate authorization reference with AI"
                >
                  {authorizationAiLoading ? <span className="spinner" /> : <Sparkles size={17} />}
                </button>
              </div>
            </label>
            <p className="authorization-note"><ShieldCheck size={17} />By registering this target, you confirm authorization to assess it.</p>
            <div className="modal-actions"><button type="button" onClick={() => setShowTarget(false)}>Cancel</button><button className="primary-button" type="submit">Register target</button></div>
          </form>
        </div>
      )}
    </div>
  )
}

export default App
