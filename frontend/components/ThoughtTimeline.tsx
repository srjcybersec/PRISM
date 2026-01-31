import { useEffect, useState } from 'react'
import axios from 'axios'
import { format } from 'date-fns'

interface Hypothesis {
  hypothesis_id: string
  description: string
  confidence: number
  reasoning_chain: string[]
  supporting_evidence_count: number
  counter_evidence_count: number
}

interface Decision {
  decision_id: string
  action: string
  confidence: number
  timestamp: string
}

export default function ThoughtTimeline() {
  const [hypotheses, setHypotheses] = useState<Hypothesis[]>([])
  const [decisions, setDecisions] = useState<Decision[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [hypRes, decRes] = await Promise.all([
          axios.get('http://localhost:8000/api/hypotheses/active'),
          axios.get('http://localhost:8000/api/decisions/recent?limit=10')
        ])
        setHypotheses(hypRes.data.hypotheses || [])
        setDecisions(decRes.data.decisions || [])
      } catch (err) {
        console.error('Error fetching thought timeline:', err)
      } finally {
        setLoading(false)
      }
    }

    fetchData()
    const interval = setInterval(fetchData, 3000)

    return () => clearInterval(interval)
  }, [])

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

  return (
    <div className="bg-white border border-gray-200 rounded-lg shadow-sm overflow-hidden">
      <div className="px-6 py-4 border-b border-gray-200">
        <h2 className="text-base font-semibold text-gray-900">Agent Thought Timeline</h2>
        <p className="text-xs text-gray-600 mt-1">Reasoning process and decisions</p>
      </div>
      <div className="p-6 max-h-96 overflow-y-auto custom-scrollbar">
        {loading ? (
          <div className="text-center py-8 text-slate-400">Loading...</div>
        ) : (
          <div className="space-y-6">
            {/* Hypotheses */}
            {hypotheses.length > 0 && (
              <div>
                <h3 className="text-xs font-semibold text-gray-700 mb-3">Active Hypotheses</h3>
                <div className="space-y-3">
                  {hypotheses.slice(0, 3).map((hyp) => (
                    <div key={hyp.hypothesis_id} className="border-l-4 border-blue-500 bg-blue-50/50 pl-4 py-3 rounded-r-lg">
                      <div className="flex items-center justify-between mb-1">
                        <span className="text-sm font-medium text-gray-900">{hyp.description}</span>
                        <span className="text-xs font-semibold text-blue-600">
                          {(hyp.confidence * 100).toFixed(0)}%
                        </span>
                      </div>
                      {hyp.reasoning_chain.length > 0 && (
                        <div className="text-xs text-gray-600 mt-1">
                          {hyp.reasoning_chain[0]}
                        </div>
                      )}
                      <div className="flex items-center space-x-4 mt-2 text-xs text-gray-500">
                        <span>+{hyp.supporting_evidence_count} evidence</span>
                        {hyp.counter_evidence_count > 0 && (
                          <span>-{hyp.counter_evidence_count} counter</span>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Decisions */}
            {decisions.length > 0 && (
              <div>
                <h3 className="text-xs font-semibold text-gray-700 mb-3 mt-6">Recent Decisions</h3>
                <div className="space-y-3">
                  {decisions.map((dec) => (
                    <div key={dec.decision_id} className="border-l-4 border-emerald-500 bg-emerald-50/50 pl-4 py-3 rounded-r-lg">
                      <div className="flex items-center justify-between mb-1">
                        <span className="text-sm font-medium text-gray-900">
                          {getActionLabel(dec.action)}
                        </span>
                        <span className="text-xs font-semibold text-emerald-600">
                          {(dec.confidence * 100).toFixed(0)}%
                        </span>
                      </div>
                      <div className="text-xs text-gray-500 mt-1">
                        {format(new Date(dec.timestamp), 'PPp')}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {hypotheses.length === 0 && decisions.length === 0 && (
              <div className="text-center py-12 text-gray-500">
                <p className="text-sm">No active reasoning or decisions</p>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
