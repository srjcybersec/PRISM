import { useEffect, useState } from 'react'
import axios from 'axios'
import { format } from 'date-fns'

interface Metrics {
  window_start: string
  window_end: string
  total_transactions: number
  success_rate: number
  avg_latency_ms: number
  retry_rate: number
  data_quality_score: number
}

export default function MetricsOverview() {
  const [metrics, setMetrics] = useState<Metrics[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const fetchMetrics = async () => {
      try {
        const response = await axios.get('http://localhost:8000/api/metrics/recent?minutes=30')
        setMetrics(response.data.metrics || [])
      } catch (err) {
        console.error('Error fetching metrics:', err)
      } finally {
        setLoading(false)
      }
    }

    fetchMetrics()
    const interval = setInterval(fetchMetrics, 5000)

    return () => clearInterval(interval)
  }, [])

  if (loading) {
    return (
      <div className="glass rounded-xl p-6 border border-slate-700/50">
        <div className="text-slate-400">Loading metrics...</div>
      </div>
    )
  }

  const latest = metrics[metrics.length - 1] || {}
  const avgSuccessRate = metrics.length > 0
    ? metrics.reduce((sum, m) => sum + m.success_rate, 0) / metrics.length
    : 0
  const avgLatency = metrics.length > 0
    ? metrics.reduce((sum, m) => sum + m.avg_latency_ms, 0) / metrics.length
    : 0

  const metricCards = [
    {
      label: 'Success Rate',
      value: `${(avgSuccessRate * 100).toFixed(2)}%`,
      subValue: `Last: ${(latest.success_rate * 100 || 0).toFixed(2)}%`,
      color: 'text-emerald-600',
      borderColor: 'border-emerald-500'
    },
    {
      label: 'Avg Latency',
      value: `${avgLatency.toFixed(0)}ms`,
      subValue: `Last: ${latest.avg_latency_ms?.toFixed(0) || 0}ms`,
      color: 'text-blue-600',
      borderColor: 'border-blue-500'
    },
    {
      label: 'Retry Rate',
      value: `${(metrics.length > 0 ? metrics.reduce((sum, m) => sum + m.retry_rate, 0) / metrics.length * 100 : 0).toFixed(1)}%`,
      subValue: `Last: ${((latest.retry_rate || 0) * 100).toFixed(1)}%`,
      color: 'text-amber-600',
      borderColor: 'border-amber-500'
    },
    {
      label: 'Data Quality',
      value: `${(metrics.length > 0 ? metrics.reduce((sum, m) => sum + m.data_quality_score, 0) / metrics.length * 100 : 0).toFixed(1)}%`,
      subValue: `Last: ${((latest.data_quality_score || 0) * 100).toFixed(1)}%`,
      color: 'text-gray-700',
      borderColor: 'border-gray-400'
    }
  ]

  return (
    <div className="bg-white border border-gray-200 rounded-lg shadow-sm overflow-hidden">
      <div className="px-6 py-4 border-b border-gray-200">
        <h2 className="text-base font-semibold text-gray-900">Payment Health Overview</h2>
      </div>
      <div className="p-6">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
          {metricCards.map((metric, idx) => (
            <div
              key={idx}
              className={`border-l-4 ${metric.borderColor} pl-4`}
            >
              <div className="text-xs text-gray-600 font-medium mb-1.5">{metric.label}</div>
              <div className={`text-2xl font-bold ${metric.color} mb-1`}>
                {metric.value}
              </div>
              <div className="text-xs text-gray-500">
                {metric.subValue}
              </div>
            </div>
          ))}
        </div>
        {latest.window_start && (
          <div className="mt-6 pt-4 border-t border-gray-200 text-xs text-gray-500">
            Last updated: {format(new Date(latest.window_end), 'PPp')}
          </div>
        )}
      </div>
    </div>
  )
}
