import { useEffect, useState } from 'react'
import axios from 'axios'
import { format } from 'date-fns'

interface Decision {
  decision_id: string
  action: string
  confidence: number
  timestamp: string
}

export default function ActionPanel() {
  const [decisions, setDecisions] = useState<Decision[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const fetchDecisions = async () => {
      try {
        const response = await axios.get('http://localhost:8000/api/decisions/recent?limit=20')
        setDecisions(response.data.decisions || [])
      } catch (err) {
        console.error('Error fetching decisions:', err)
      } finally {
        setLoading(false)
      }
    }

    fetchDecisions()
    const interval = setInterval(fetchDecisions, 3000)

    return () => clearInterval(interval)
  }, [])

  const getActionIcon = (action: string) => {
    const icons: Record<string, string> = {
      adjust_retry_interval: '⏱️',
      change_retry_limit: '🔢',
      reroute_psp: '🔄',
      suppress_path: '🚫',
      degrade_gracefully: '📉',
      escalate_human: '👤',
      no_action: '✓',
      rollback: '↩️'
    }
    return icons[action] || '⚙️'
  }

  const getActionLabel = (action: string) => {
    const labels: Record<string, string> = {
      adjust_retry_interval: 'Adjust Retry Interval',
      change_retry_limit: 'Change Retry Limit',
      reroute_psp: 'Reroute PSP',
      suppress_path: 'Suppress Path',
      degrade_gracefully: 'Degrade Gracefully',
      escalate_human: 'Escalate to Human',
      no_action: 'No Action',
      rollback: 'Rollback'
    }
    return labels[action] || action
  }

  const getActionColor = (action: string) => {
    if (action === 'escalate_human') return { border: 'border-red-500', text: 'text-red-600', bg: 'bg-red-50' }
    if (action === 'rollback') return { border: 'border-orange-500', text: 'text-orange-600', bg: 'bg-orange-50' }
    if (action === 'no_action') return { border: 'border-gray-400', text: 'text-gray-600', bg: 'bg-gray-50' }
    return { border: 'border-blue-500', text: 'text-blue-600', bg: 'bg-blue-50' }
  }

  return (
    <div className="bg-white border border-gray-200 rounded-lg shadow-sm overflow-hidden">
      <div className="px-6 py-4 border-b border-gray-200">
        <h2 className="text-base font-semibold text-gray-900">Action History</h2>
        <p className="text-xs text-gray-600 mt-1">Recent agent actions and decisions</p>
      </div>
      <div className="p-6 max-h-96 overflow-y-auto custom-scrollbar">
        {loading ? (
          <div className="text-center py-8 text-slate-400">Loading actions...</div>
        ) : decisions.length === 0 ? (
          <div className="text-center py-12 text-gray-500">
            <p className="text-sm">No actions taken yet</p>
          </div>
        ) : (
          <div className="space-y-2">
            {decisions.map((dec) => {
              const colors = getActionColor(dec.action)
              return (
                <div
                  key={dec.decision_id}
                  className={`${colors.bg} border-l-4 ${colors.border} rounded-lg p-3 hover:shadow-sm transition-shadow`}
                >
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <div className="text-sm font-medium text-gray-900">{getActionLabel(dec.action)}</div>
                      <div className="text-xs text-gray-500 mt-0.5">
                        {format(new Date(dec.timestamp), 'PPp')}
                      </div>
                    </div>
                    <div className="text-right ml-4">
                      <div className={`text-sm font-semibold ${colors.text}`}>
                        {(dec.confidence * 100).toFixed(0)}%
                      </div>
                      <div className="text-xs text-gray-500 mt-0.5">confidence</div>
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
