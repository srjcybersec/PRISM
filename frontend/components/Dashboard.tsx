import { useAgentState } from './AgentStateContext'
import HealthMap from './HealthMap'
import ThoughtTimeline from './ThoughtTimeline'
import ActionPanel from './ActionPanel'
import MetricsOverview from './MetricsOverview'
import ConfidenceMeters from './ConfidenceMeters'
import WorkflowLoop from './WorkflowLoop'

export default function Dashboard() {
  const { agentState, loading, error } = useAgentState()

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-8 w-8 border-2 border-gray-300 border-t-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600 text-sm">Initializing PRISM...</p>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <p className="text-red-600 text-lg font-medium">Connection Error</p>
          <p className="text-gray-600 mt-2 text-sm">Make sure the backend is running on http://localhost:8000</p>
        </div>
      </div>
    )
  }

  const getStateColor = (state: string) => {
    const stateLower = state?.toLowerCase() || ''
    if (stateLower.includes('observ')) return 'bg-blue-500'
    if (stateLower.includes('reason')) return 'bg-purple-500'
    if (stateLower.includes('decid')) return 'bg-amber-500'
    if (stateLower.includes('act')) return 'bg-emerald-500'
    if (stateLower.includes('learn')) return 'bg-indigo-500'
    return 'bg-gray-400'
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 shadow-sm">
        <div className="max-w-7xl mx-auto px-6 lg:px-8">
          <div className="flex items-center justify-between h-20">
            <div className="flex items-center space-x-4">
              <img 
                src="/prism-logo.svg" 
                alt="PRISM Logo" 
                className="h-16 w-16 object-contain flex-shrink-0"
                onError={(e) => {
                  e.currentTarget.style.display = 'none';
                }}
              />
              <div>
                <h1 className="text-2xl font-semibold text-gray-900">
                  PRISM
                </h1>
                <p className="text-xs text-gray-500 mt-0.5">Payment Reliability & Intelligent Systems Manager</p>
              </div>
            </div>
            <div className="flex items-center space-x-4">
              <div className="text-right">
                <div className="text-xs text-gray-500 font-medium">Status</div>
                <div className="text-sm font-semibold text-gray-900 capitalize">
                  {agentState?.current_state || 'Unknown'}
                </div>
              </div>
              <div className={`h-2.5 w-2.5 rounded-full ${getStateColor(agentState?.current_state || '')}`}></div>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Workflow Loop - Prominent for Presentation */}
        <div className="mb-8">
          <WorkflowLoop />
        </div>

        {/* Metrics Overview */}
        <div className="mb-8">
          <MetricsOverview />
        </div>

        {/* Health Map and Confidence */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
          <div className="lg:col-span-2">
            <HealthMap />
          </div>
          <div>
            <ConfidenceMeters />
          </div>
        </div>

        {/* Thought Timeline and Actions */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <ThoughtTimeline />
          <ActionPanel />
        </div>
      </main>
    </div>
  )
}
