import { BrowserRouter, Routes, Route, NavLink, Navigate } from "react-router-dom"
import { LayoutDashboard, Star, Settings as SettingsIcon, Home } from "lucide-react"
import { cn } from "@/lib/utils"
import Dashboard from "@/pages/Dashboard"
import Preferences from "@/pages/Preferences"
import Settings from "@/pages/Settings"

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard },
  { to: "/preferences", label: "Preferences", icon: Star },
  { to: "/settings", label: "Settings", icon: SettingsIcon },
]

function Sidebar() {
  return (
    <aside className="w-56 shrink-0 border-r bg-card flex flex-col">
      {/* Logo */}
      <div className="p-4 border-b flex items-center gap-2">
        <Home className="h-6 w-6 text-primary" />
        <div>
          <p className="font-bold text-sm leading-none">Yad2 Finder</p>
          <p className="text-xs text-muted-foreground">Apartment Bot</p>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 p-3 space-y-1">
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            className={({ isActive }) =>
              cn(
                "flex items-center gap-2.5 px-3 py-2 rounded-md text-sm font-medium transition-colors",
                isActive
                  ? "bg-primary text-primary-foreground"
                  : "text-muted-foreground hover:bg-accent hover:text-foreground"
              )
            }
          >
            <Icon className="h-4 w-4 shrink-0" />
            {label}
          </NavLink>
        ))}
      </nav>

      <div className="p-3 border-t">
        <p className="text-xs text-muted-foreground text-center">
          Powered by Bright Data MCP
        </p>
      </div>
    </aside>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <div className="flex h-screen overflow-hidden bg-background">
        <Sidebar />
        <main className="flex-1 overflow-y-auto p-6">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/preferences" element={<Preferences />} />
            <Route path="/settings" element={<Settings />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  )
}
