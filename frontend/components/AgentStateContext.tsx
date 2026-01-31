import { createContext, useContext, useEffect, useState, ReactNode } from 'react'
import axios from 'axios'

interface AgentState {
  agent_id: string
  current_state: string
  current_cycle_id: string | null
  active_hypotheses_count: number
  recent_patterns: any[]
  current_metrics: any
  recent_decisions_count: number
  last_updated: string
}

interface AgentStateContextType {
  agentState: AgentState | null
  loading: boolean
  error: string | null
}

const AgentStateContext = createContext<AgentStateContextType>({
  agentState: null,
  loading: true,
  error: null,
})

export function AgentStateProvider({ children }: { children: ReactNode }) {
  const [agentState, setAgentState] = useState<AgentState | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const fetchState = async () => {
      try {
        const response = await axios.get('http://localhost:8000/api/agent/state')
        setAgentState(response.data)
        setError(null)
      } catch (err: any) {
        setError(err.message)
      } finally {
        setLoading(false)
      }
    }

    fetchState()
    const interval = setInterval(fetchState, 2000) // Update every 2 seconds

    return () => clearInterval(interval)
  }, [])

  return (
    <AgentStateContext.Provider value={{ agentState, loading, error }}>
      {children}
    </AgentStateContext.Provider>
  )
}

export function useAgentState() {
  return useContext(AgentStateContext)
}
