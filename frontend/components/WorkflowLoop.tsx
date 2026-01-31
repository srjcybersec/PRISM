import { useEffect, useState } from 'react'
import { useAgentState } from './AgentStateContext'
import axios from 'axios'

interface WorkflowStats {
  total_cycles: number
  observe_count: number
  reason_count: number
  decide_count: number
  act_count: number
  learn_count: number
  patterns_detected: number
  hypotheses_generated: number
  actions_executed: number
  rollbacks: number
  avg_cycle_time_seconds: number
}

interface RecentCycle {
  cycle_id: string
  started_at: string
  completed_at?: string
  stages: {
    observe: { completed: boolean; duration_ms: number; metrics_count: number }
    reason: { completed: boolean; duration_ms: number; patterns_count: number; hypotheses_count: number }
    decide: { completed: boolean; duration_ms: number; action: string; confidence: number }
    act: { completed: boolean; duration_ms: number; success: boolean }
    learn: { completed: boolean; duration_ms: number; outcome: string }
  }
}

const STAGES = [
  { id: 'observe', label: 'OBSERVE', icon: '●', color: 'blue', description: 'Collecting payment events' },
  { id: 'reason', label: 'REASON', icon: '●', color: 'purple', description: 'Analyzing patterns' },
  { id: 'decide', label: 'DECIDE', icon: '●', color: 'yellow', description: 'Evaluating actions' },
  { id: 'act', label: 'ACT', icon: '●', color: 'green', description: 'Executing action' },
  { id: 'learn', label: 'LEARN', icon: '●', color: 'indigo', description: 'Tracking outcomes' },
]

export default function WorkflowLoop() {
  const { agentState } = useAgentState()
  const [stats, setStats] = useState<WorkflowStats | null>(null)
  const [recentCycles, setRecentCycles] = useState<RecentCycle[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const fetchData = async () => {
      try {
        // Fetch workflow statistics
        const statsRes = await axios.get('http://localhost:8000/api/workflow/stats')
        setStats(statsRes.data)

        // Fetch recent cycles
        const cyclesRes = await axios.get('http://localhost:8000/api/workflow/recent-cycles?limit=5')
        setRecentCycles(cyclesRes.data.cycles || [])
      } catch (err) {
        console.error('Error fetching workflow data:', err)
      } finally {
        setLoading(false)
      }
    }

    fetchData()
    const interval = setInterval(fetchData, 2000) // Update every 2 seconds

    return () => clearInterval(interval)
  }, [])

  const getCurrentStage = () => {
    const state = agentState?.current_state?.toLowerCase() || ''
    if (state.includes('observ')) return 'observe'
    if (state.includes('reason')) return 'reason'
    if (state.includes('decid')) return 'decide'
    if (state.includes('act')) return 'act'
    if (state.includes('learn')) return 'learn'
    return null
  }

  const currentStage = getCurrentStage()

  const getStageColor = (stageId: string, isActive: boolean, isCompleted: boolean) => {
    const stage = STAGES.find(s => s.id === stageId)
    if (!stage) {
      return {
        bg: 'bg-gray-50',
        border: 'border-gray-300',
        text: 'text-gray-500',
        ring: ''
      }
    }
    
    const colorMap: Record<string, Record<string, string>> = {
      blue: {
        bgActive: 'bg-blue-100',
        bgCompleted: 'bg-blue-100/70',
        bgInactive: 'bg-gray-50',
        borderActive: 'border-blue-500',
        borderCompleted: 'border-blue-400',
        borderInactive: 'border-gray-300',
        textActive: 'text-blue-800',
        textCompleted: 'text-blue-700',
        textInactive: 'text-gray-500',
        ring: 'ring-blue-500'
      },
      purple: {
        bgActive: 'bg-purple-100',
        bgCompleted: 'bg-purple-100/70',
        bgInactive: 'bg-gray-50',
        borderActive: 'border-purple-500',
        borderCompleted: 'border-purple-400',
        borderInactive: 'border-gray-300',
        textActive: 'text-purple-800',
        textCompleted: 'text-purple-700',
        textInactive: 'text-gray-500',
        ring: 'ring-purple-500'
      },
      yellow: {
        bgActive: 'bg-amber-100',
        bgCompleted: 'bg-amber-100/70',
        bgInactive: 'bg-gray-50',
        borderActive: 'border-amber-500',
        borderCompleted: 'border-amber-400',
        borderInactive: 'border-gray-300',
        textActive: 'text-amber-800',
        textCompleted: 'text-amber-700',
        textInactive: 'text-gray-500',
        ring: 'ring-amber-500'
      },
      green: {
        bgActive: 'bg-emerald-100',
        bgCompleted: 'bg-emerald-100/70',
        bgInactive: 'bg-gray-50',
        borderActive: 'border-emerald-500',
        borderCompleted: 'border-emerald-400',
        borderInactive: 'border-gray-300',
        textActive: 'text-emerald-800',
        textCompleted: 'text-emerald-700',
        textInactive: 'text-gray-500',
        ring: 'ring-emerald-500'
      },
      indigo: {
        bgActive: 'bg-indigo-100',
        bgCompleted: 'bg-indigo-100/70',
        bgInactive: 'bg-gray-50',
        borderActive: 'border-indigo-500',
        borderCompleted: 'border-indigo-400',
        borderInactive: 'border-gray-300',
        textActive: 'text-indigo-800',
        textCompleted: 'text-indigo-700',
        textInactive: 'text-gray-500',
        ring: 'ring-indigo-500'
      }
    }
    
    const colors = colorMap[stage.color] || colorMap.blue
    
    if (isActive) {
      return {
        bg: colors.bgActive,
        border: colors.borderActive,
        text: colors.textActive,
        ring: colors.ring
      }
    }
    if (isCompleted) {
      return {
        bg: colors.bgCompleted,
        border: colors.borderCompleted,
        text: colors.textCompleted,
        ring: ''
      }
    }
    return {
      bg: colors.bgInactive,
      border: colors.borderInactive,
      text: colors.textInactive,
      ring: ''
    }
  }

  const getActionLabel = (action: string) => {
    const labels: Record<string, string> = {
      adjust_retry_interval: 'Adjust Retry',
      change_retry_limit: 'Change Limit',
      reroute_psp: 'Reroute PSP',
      suppress_path: 'Suppress Path',
      degrade_gracefully: 'Degrade',
      escalate_human: 'Escalate',
      no_action: 'No Action',
      rollback: 'Rollback'
    }
    return labels[action] || action
  }

  if (loading) {
    return (
      <div className="glass rounded-xl border border-slate-700/50 p-6">
        <div className="text-center py-8 text-slate-400">Loading workflow data...</div>
      </div>
    )
  }

  const statCards = [
    { value: stats?.total_cycles || 0, label: 'Total Cycles', gradient: 'from-blue-500 to-cyan-500', bg: 'from-blue-500/10 to-cyan-500/10' },
    { value: stats?.patterns_detected || 0, label: 'Patterns Detected', gradient: 'from-purple-500 to-pink-500', bg: 'from-purple-500/10 to-pink-500/10' },
    { value: stats?.hypotheses_generated || 0, label: 'Hypotheses', gradient: 'from-amber-500 to-orange-500', bg: 'from-amber-500/10 to-orange-500/10' },
    { value: stats?.actions_executed || 0, label: 'Actions Executed', gradient: 'from-emerald-500 to-teal-500', bg: 'from-emerald-500/10 to-teal-500/10' },
    { value: stats ? `${stats.avg_cycle_time_seconds.toFixed(1)}s` : '0s', label: 'Avg Cycle Time', gradient: 'from-indigo-500 to-purple-500', bg: 'from-indigo-500/10 to-purple-500/10' }
  ]

  return (
    <div className="bg-white border border-gray-200 rounded-lg shadow-sm overflow-hidden">
      <div className="px-6 py-4 border-b border-gray-200">
        <h2 className="text-base font-semibold text-gray-900">Agent Workflow Loop</h2>
        <p className="text-xs text-gray-600 mt-1">Observe → Reason → Decide → Act → Learn</p>
      </div>
      
      <div className="p-6">
        {/* Statistics Overview */}
        {stats && (
          <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-8">
            {statCards.map((card, idx) => (
              <div key={idx} className="bg-gray-50 rounded-lg p-4 border border-gray-200">
                <div className="text-2xl font-bold text-gray-900">
                  {card.value}
                </div>
                <div className="text-xs text-gray-600 mt-1.5 font-medium">{card.label}</div>
              </div>
            ))}
          </div>
        )}

        {/* Workflow Loop Visualization */}
        <div className="mb-8">
          <div className="flex flex-wrap items-center justify-center gap-4 md:gap-8">
            {STAGES.map((stage, index) => {
              const isActive = currentStage === stage.id
              const isCompleted = currentStage && STAGES.findIndex(s => s.id === currentStage) > index
              const colors = getStageColor(stage.id, isActive, isCompleted || false)
              
              return (
                <div key={stage.id} className="flex items-center">
                  {/* Stage Card */}
                  <div className={`relative ${colors.bg} ${colors.border} border-2 rounded-lg p-4 min-w-[130px] transition-all duration-200 ${
                    isActive ? `ring-2 ${colors.ring} shadow-md` : ''
                  }`}>
                    <div className="text-center">
                      <div className={`text-sm font-semibold ${colors.text} mb-1`}>{stage.label}</div>
                      <div className={`text-xs ${colors.text} opacity-70`}>{stage.description}</div>
                      {isActive && (
                        <div className="mt-2">
                          <div className="inline-flex items-center px-2 py-1 rounded-md bg-blue-600 text-white text-xs font-medium">
                            ACTIVE
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                  
                  {/* Arrow */}
                  {index < STAGES.length - 1 && (
                    <div className="hidden md:block text-gray-400 text-xl mx-2">→</div>
                  )}
                </div>
              )
            })}
          </div>
        </div>

        {/* Recent Cycles */}
        {recentCycles.length > 0 && (
          <div className="mt-8 pt-6 border-t border-slate-700/50">
            <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-4">Recent Cycles</h3>
            <div className="space-y-3">
              {recentCycles.map((cycle) => (
                <div key={cycle.cycle_id} className="glass rounded-lg p-4 border border-slate-700/50">
                  <div className="flex items-center justify-between mb-3">
                    <div className="text-xs text-slate-400 font-medium">
                      Cycle #{cycle.cycle_id.slice(-6)}
                    </div>
                    <div className="text-xs text-slate-500">
                      {new Date(cycle.started_at).toLocaleTimeString()}
                    </div>
                  </div>
                  
                  <div className="flex items-center gap-2 flex-wrap">
                    {STAGES.map((stage) => {
                      const stageData = cycle.stages[stage.id as keyof typeof cycle.stages]
                      const isCompleted = stageData?.completed || false
                      
                      const completedColorClasses: Record<string, string> = {
                        blue: 'bg-blue-100 text-blue-800 border-blue-400',
                        purple: 'bg-purple-100 text-purple-800 border-purple-400',
                        yellow: 'bg-amber-100 text-amber-800 border-amber-400',
                        green: 'bg-emerald-100 text-emerald-800 border-emerald-400',
                        indigo: 'bg-indigo-100 text-indigo-800 border-indigo-400'
                      }
                      return (
                        <div
                          key={stage.id}
                          className={`flex items-center gap-1 px-2 py-1 rounded-lg text-xs border ${
                            isCompleted
                              ? completedColorClasses[stage.color] || completedColorClasses.blue
                              : 'bg-slate-800/50 text-slate-500 border-slate-700/50'
                          }`}
                        >
                          <span className="font-medium">{stage.label}</span>
                          {isCompleted && stageData && (
                            <>
                              {stage.id === 'observe' && (
                                <span className="text-xs opacity-75">({stageData.metrics_count} metrics)</span>
                              )}
                              {stage.id === 'reason' && (
                                <span className="text-xs opacity-75">({stageData.patterns_count}p, {stageData.hypotheses_count}h)</span>
                              )}
                              {stage.id === 'decide' && (
                                <span className="text-xs opacity-75">({getActionLabel(stageData.action)}, {(stageData.confidence * 100).toFixed(0)}%)</span>
                              )}
                              {stage.id === 'act' && (
                                <span className="text-xs opacity-75">
                                  {stageData.success ? '✓' : '✗'}
                                </span>
                              )}
                              {stage.id === 'learn' && (
                                <span className="text-xs opacity-75">
                                  {stageData.outcome === 'improved' ? '↑' : stageData.outcome === 'degraded' ? '↓' : '→'}
                                </span>
                              )}
                            </>
                          )}
                        </div>
                      )
                    })}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Stage Breakdown */}
        {stats && (
          <div className="mt-8 pt-6 border-t border-gray-200 grid grid-cols-1 md:grid-cols-5 gap-4">
            {STAGES.map((stage) => {
              const count = stats[`${stage.id}_count` as keyof WorkflowStats] as number || 0
              const colorClasses: Record<string, { bg: string; border: string; text: string }> = {
                blue: { bg: 'bg-blue-100', border: 'border-blue-400', text: 'text-blue-800' },
                purple: { bg: 'bg-purple-100', border: 'border-purple-400', text: 'text-purple-800' },
                yellow: { bg: 'bg-amber-100', border: 'border-amber-400', text: 'text-amber-800' },
                green: { bg: 'bg-emerald-100', border: 'border-emerald-400', text: 'text-emerald-800' },
                indigo: { bg: 'bg-indigo-100', border: 'border-indigo-400', text: 'text-indigo-800' }
              }
              const colors = colorClasses[stage.color] || colorClasses.blue
              return (
                <div key={stage.id} className={`${colors.bg} rounded-lg p-3 border ${colors.border}`}>
                  <div className="flex items-center justify-between">
                    <div>
                      <div className={`text-xs ${colors.text} font-medium`}>{stage.label}</div>
                      <div className={`text-lg font-bold ${colors.text} mt-1`}>{count}</div>
                    </div>
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </div>
    </div>
  )
}
