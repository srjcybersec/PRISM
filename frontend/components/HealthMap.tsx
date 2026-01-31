import { useEffect, useState } from 'react'
import axios from 'axios'

interface Pattern {
  type: string
  severity: number
  detected_at: string
}

export default function HealthMap() {
  const [patterns, setPatterns] = useState<Pattern[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const fetchPatterns = async () => {
      try {
        const response = await axios.get('http://localhost:8000/api/patterns/recent')
        setPatterns(response.data.patterns || [])
      } catch (err) {
        console.error('Error fetching patterns:', err)
      } finally {
        setLoading(false)
      }
    }

    fetchPatterns()
    const interval = setInterval(fetchPatterns, 3000)

    return () => clearInterval(interval)
  }, [])

  const getSeverityColor = (severity: number) => {
    if (severity > 0.7) return { bg: 'bg-red-500', text: 'text-red-600' }
    if (severity > 0.4) return { bg: 'bg-amber-500', text: 'text-amber-600' }
    return { bg: 'bg-emerald-500', text: 'text-emerald-600' }
  }

  const getPatternLabel = (type: string) => {
    const labels: Record<string, string> = {
      issuer_degradation: 'Issuer Degradation',
      retry_storm: 'Retry Storm',
      latency_spike: 'Latency Spike',
      time_window_failures: 'Time Window Failures',
      method_fatigue: 'Method Fatigue'
    }
    return labels[type] || type
  }

  return (
    <div className="bg-white border border-gray-200 rounded-lg shadow-sm overflow-hidden">
      <div className="px-6 py-4 border-b border-gray-200">
        <h2 className="text-base font-semibold text-gray-900">Payment Health Map</h2>
        <p className="text-xs text-gray-600 mt-1">Detected patterns and anomalies</p>
      </div>
      <div className="p-6">
        {loading ? (
          <div className="text-center py-8 text-slate-400">Loading patterns...</div>
        ) : patterns.length === 0 ? (
          <div className="text-center py-12">
            <p className="text-gray-600 text-sm">No significant patterns detected</p>
            <p className="text-xs text-gray-500 mt-1">System operating normally</p>
          </div>
        ) : (
          <div className="space-y-3">
            {patterns.map((pattern, idx) => {
              const colors = getSeverityColor(pattern.severity)
              return (
                <div
                  key={idx}
                  className="bg-gray-50 rounded-lg p-4 border border-gray-200 hover:border-gray-300 transition-colors"
                >
                  <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center space-x-2">
                      <div className={`w-2 h-2 rounded-full ${colors.bg}`}></div>
                      <span className="text-sm font-medium text-gray-900">
                        {getPatternLabel(pattern.type)}
                      </span>
                    </div>
                    <span className={`text-sm font-semibold ${colors.text}`}>
                      {(pattern.severity * 100).toFixed(0)}%
                    </span>
                  </div>
                  <div className="flex items-center justify-between text-xs text-gray-600 mb-2">
                    <span>Severity: {(pattern.severity * 100).toFixed(1)}%</span>
                    <span>{new Date(pattern.detected_at).toLocaleTimeString()}</span>
                  </div>
                  <div className="mt-2">
                    <div className="w-full bg-gray-200 rounded-full h-2 overflow-hidden">
                      <div
                        className={`h-full ${colors.bg} transition-all duration-500`}
                        style={{ width: `${pattern.severity * 100}%` }}
                      ></div>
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
