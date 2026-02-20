import { useState, useEffect } from "react"
import { Search, Star, TrendingUp, Clock, Play, ArrowRight, Plus } from "lucide-react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { SearchResults } from "@/components/SearchResults"
import { api } from "@/lib/api"
import { useNavigate } from "react-router-dom"

function StatCard({ icon: Icon, label, value, color = "text-primary" }) {
  return (
    <Card>
      <CardContent className="p-4 flex items-center gap-3">
        <div className={`p-2 rounded-lg bg-primary/10`}>
          <Icon className={`h-5 w-5 ${color}`} />
        </div>
        <div>
          <p className="text-sm text-muted-foreground">{label}</p>
          <p className="text-2xl font-bold">{value}</p>
        </div>
      </CardContent>
    </Card>
  )
}

function statusBadge(status) {
  if (status === "running") return <Badge variant="secondary" className="animate-pulse">Running</Badge>
  if (status === "done") return <Badge variant="success">Done</Badge>
  if (status === "error") return <Badge variant="destructive">Error</Badge>
  return null
}

export default function Dashboard() {
  const navigate = useNavigate()
  const [preferences, setPreferences] = useState([])
  const [history, setHistory] = useState([])
  const [activeRunId, setActiveRunId] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([
      api.preferences.list().catch(() => []),
      api.search.history(20).catch(() => []),
    ]).then(([prefs, hist]) => {
      setPreferences(prefs)
      setHistory(hist)
      setLoading(false)
    })
  }, [])

  async function quickRun(prefId) {
    try {
      const run = await api.search.start(prefId, { sendTelegram: false })
      setActiveRunId(run.id)
    } catch (err) {
      alert("Failed to start search: " + err.message)
    }
  }

  const todayRuns = history.filter((r) => {
    const d = new Date(r.started_at)
    return d.toDateString() === new Date().toDateString()
  })
  const totalNew = todayRuns.reduce((s, r) => s + r.new_count, 0)
  const scheduled = preferences.filter((p) => p.is_active && p.schedule_type)

  if (activeRunId) {
    return <SearchResults runId={activeRunId} onClose={() => setActiveRunId(null)} />
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Dashboard</h1>
        <p className="text-muted-foreground text-sm mt-1">Your apartment search overview.</p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard icon={Star} label="Preferences" value={preferences.length} />
        <StatCard icon={Search} label="Searches today" value={todayRuns.length} />
        <StatCard icon={TrendingUp} label="New listings today" value={totalNew} color="text-green-600" />
        <StatCard icon={Clock} label="Active schedules" value={scheduled.length} />
      </div>

      {/* Quick run */}
      {preferences.length > 0 && (
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Quick Run</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex flex-wrap gap-2">
              {preferences.slice(0, 6).map((pref) => (
                <Button key={pref.id} variant="outline" size="sm" onClick={() => quickRun(pref.id)}>
                  <Play className="h-3.5 w-3.5" />
                  {pref.name}
                </Button>
              ))}
              {preferences.length > 6 && (
                <Button variant="ghost" size="sm" onClick={() => navigate("/preferences")}>
                  +{preferences.length - 6} more <ArrowRight className="h-3.5 w-3.5 ml-1" />
                </Button>
              )}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Recent searches */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base">Recent Searches</CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <p className="text-muted-foreground text-sm">Loading...</p>
          ) : history.length === 0 ? (
            <div className="text-center py-8 text-muted-foreground">
              <p>No searches yet.</p>
              <Button variant="link" onClick={() => navigate("/preferences")}>
                Create a preference to get started
              </Button>
            </div>
          ) : (
            <div className="divide-y">
              {history.map((run) => (
                <div key={run.id} className="py-3 flex items-center justify-between gap-2">
                  <div className="min-w-0">
                    <p className="font-medium text-sm truncate">{run.preference_name || `Preference #${run.preference_id}`}</p>
                    <p className="text-xs text-muted-foreground">
                      {new Date(run.started_at).toLocaleString("en-IL")} · {run.triggered_by}
                    </p>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    {statusBadge(run.status)}
                    {run.status === "done" && (
                      <div className="text-right text-xs text-muted-foreground">
                        {run.total_found} found
                        {run.new_count > 0 && <span className="text-green-600 ml-1">· {run.new_count} new</span>}
                        {run.changed_count > 0 && <span className="text-orange-500 ml-1">· {run.changed_count} updated</span>}
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Setup prompt */}
      {preferences.length === 0 && !loading && (
        <Card className="border-dashed">
          <CardContent className="p-6 text-center space-y-3">
            <p className="text-muted-foreground">Get started by creating a search preference.</p>
            <div className="flex justify-center gap-3">
              <Button onClick={() => navigate("/preferences")}>
                <Plus className="h-4 w-4" /> Create Preference
              </Button>
              <Button variant="outline" onClick={() => navigate("/settings")}>
                Configure Settings
              </Button>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
