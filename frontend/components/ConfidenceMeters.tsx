import { useAgentState } from './AgentStateContext'
import { useEffect, useState } from 'react'
import axios from 'axios'

interface Hypothesis {
  hypothesis_id: string
  description: string
  confidence: number
}

export default function ConfidenceMeters() {
  const { agentState } = useAgentState()
  const [hypotheses, setHypotheses] = useState<Hypothesis[]>([])

  useEffect(() => {
    const fetchHypotheses = async () => {
      try {
        const response = await axios.get('http://localhost:8000/api/hypotheses/active')
        setHypotheses(response.data.hypotheses || [])
      } catch (err) {
        console.error('Error fetching hypotheses:', err)
      }
    }

    fetchHypotheses()
    const interval = setInterval(fetchHypotheses, 3000)

    return () => clearInterval(interval)
  }, [])

  const getConfidenceColor = (confidence: number) => {
    if (confidence > 0.7) return { text: 'text-emerald-600', bg: 'bg-emerald-500' }
    if (confidence > 0.4) return { text: 'text-amber-600', bg: 'bg-amber-500' }
    return { text: 'text-red-600', bg: 'bg-red-500' }
  }

  return (
    <div className="bg-white border border-gray-200 rounded-lg shadow-sm overflow-hidden">
      <div className="px-6 py-4 border-b border-gray-200">
        <h2 className="text-base font-semibold text-gray-900">Confidence & Risk</h2>
        <p className="text-xs text-gray-600 mt-1">Hypothesis confidence levels</p>
      </div>
      <div className="p-6">
        <div className="space-y-4">
          {hypotheses.length === 0 ? (
            <div className="text-center py-8 text-gray-500 text-sm">
              No active hypotheses
            </div>
          ) : (
            hypotheses.slice(0, 5).map((hyp) => {
              const colors = getConfidenceColor(hyp.confidence)
              return (
                <div key={hyp.hypothesis_id}>
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-xs text-gray-700 truncate pr-2">
                      {hyp.description}
                    </span>
                    <span className={`text-sm font-semibold ${colors.text}`}>
                      {(hyp.confidence * 100).toFixed(0)}%
                    </span>
                  </div>
                  <div className="w-full bg-gray-200 rounded-full h-2 overflow-hidden">
                    <div
                      className={`h-full ${colors.bg} transition-all duration-500`}
                      style={{ width: `${hyp.confidence * 100}%` }}
                    ></div>
                  </div>
                </div>
              )
            })
          )}
        </div>

        {agentState && (
          <div className="mt-6 pt-4 border-t border-gray-200">
            <div className="text-xs text-gray-600 font-medium mb-2">Agent Status</div>
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium text-gray-900 capitalize">
                {agentState.current_state}
              </span>
              <span className="text-xs text-gray-500">
                {agentState.active_hypotheses_count} hypotheses
              </span>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
