import { useEffect, useState } from 'react'
import Head from 'next/head'
import Dashboard from '@/components/Dashboard'
import { AgentStateProvider } from '@/components/AgentStateContext'

export default function Home() {
  return (
    <>
      <Head>
        <title>PRISM - Payment Reliability & Intelligent Systems Manager</title>
        <meta name="description" content="PRISM: Agentic AI System for Payment Operations" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <link rel="icon" href="/favicon.ico" />
      </Head>
      <AgentStateProvider>
        <Dashboard />
      </AgentStateProvider>
    </>
  )
}
