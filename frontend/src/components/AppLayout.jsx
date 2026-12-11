import React from 'react'
import { Outlet, useLocation } from 'react-router-dom'
import { motion } from 'framer-motion'
import Sidebar from './Sidebar'
import Navbar from './Navbar'

export default function AppLayout() {
  const location = useLocation()

  return (
    <div className="relative min-h-screen overflow-x-hidden bg-white text-[#0D1F1A]">
      {/* Subtle acoustic glass ambient orbs */}
      <div
        aria-hidden="true"
        className="pointer-events-none fixed right-[6%] top-16 h-[420px] w-[420px] rounded-full bg-[#0F9D7A]/[0.06] blur-[110px]"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none fixed bottom-10 left-[18%] h-[320px] w-[320px] rounded-full bg-[#0D1F1A]/[0.04] blur-[100px]"
      />

      <div className="relative flex min-h-screen">
        <Sidebar />
        <div className="flex min-h-screen flex-1 flex-col md:pl-64">
          <Navbar />
          <main className="flex-1 px-4 py-6 sm:px-6 lg:px-8">
            <motion.div
              key={location.pathname}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
              className="mx-auto w-full max-w-7xl"
            >
              <Outlet />
            </motion.div>
          </main>
        </div>
      </div>
    </div>
  )
}
