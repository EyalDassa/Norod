import { useState, useEffect, useCallback } from "react"
import { Loader2, RefreshCw } from "lucide-react"
import { ApartmentCard } from "@/components/ApartmentCard"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { api } from "@/lib/api"

const FILTERS = [
  { label: "All", value: "all" },
  { label: "New", value: "new" },
  { label: "Updated", value: "changed" },
  { label: "Existing", value: "existing" },
]

export function SearchResults({ runId, onClose }) {
  const [run, setRun] = useState(null)
  const [filter, setFilter] = useState("all")
  const [polling, setPolling] = useState(true)

  const fetchRun = useCallback(async () => {
    try {
      const data = await api.search.getRun(runId)
      setRun(data)
      if (data.status !== "running") {
        setPolling(false)
      }
    } catch (err) {
      console.error(err)
      setPolling(false)
    }
  }, [runId])

  useEffect(() => {
    fetchRun()
    if (polling) {
      const interval = setInterval(fetchRun, 2000)
      return () => clearInterval(interval)
    }
  }, [fetchRun, polling])

  if (!run) {
    return (
      <div className="flex items-center justify-center py-20">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    )
  }

  const isRunning = run.status === "running"
  const results = run.results || []
  const filtered = filter === "all" ? results : results.filter((a) => a.status === filter)

  const newCount = results.filter((a) => a.status === "new").length
  const changedCount = results.filter((a) => a.status === "changed").length

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-2">
        <div>
          <h2 className="text-xl font-semibold">
            Search Results
            {run.preference_name && <span className="text-muted-foreground font-normal"> — {run.preference_name}</span>}
          </h2>
          {isRunning ? (
            <p className="text-sm text-muted-foreground flex items-center gap-1 mt-0.5">
              <Loader2 className="h-3.5 w-3.5 animate-spin" /> Searching yad2.co.il via Bright Data...
            </p>
          ) : run.status === "error" ? (
            <p className="text-sm text-destructive mt-0.5">Error: {run.error_message}</p>
          ) : (
            <p className="text-sm text-muted-foreground mt-0.5">
              Found {run.total_found} apartments
              {newCount > 0 && <span className="text-green-600 ml-1">· {newCount} new</span>}
              {changedCount > 0 && <span className="text-orange-500 ml-1">· {changedCount} updated</span>}
            </p>
          )}
        </div>
        <div className="flex gap-2">
          {!isRunning && (
            <Button variant="ghost" size="sm" onClick={() => { setPolling(true); fetchRun() }}>
              <RefreshCw className="h-4 w-4" />
            </Button>
          )}
          {onClose && (
            <Button variant="outline" size="sm" onClick={onClose}>Close</Button>
          )}
        </div>
      </div>

      {/* Filter tabs */}
      {results.length > 0 && (
        <div className="flex gap-2 flex-wrap">
          {FILTERS.map((f) => {
            const count = f.value === "all" ? results.length :
              results.filter((a) => a.status === f.value).length
            if (count === 0 && f.value !== "all") return null
            return (
              <button
                key={f.value}
                onClick={() => setFilter(f.value)}
                className={`px-3 py-1 rounded-full text-sm border transition-colors ${
                  filter === f.value
                    ? "bg-primary text-primary-foreground border-primary"
                    : "border-border hover:bg-accent"
                }`}
              >
                {f.label} <Badge variant="secondary" className="ml-1">{count}</Badge>
              </button>
            )
          })}
        </div>
      )}

      {/* Results grid */}
      {isRunning && results.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-20 text-muted-foreground gap-3">
          <Loader2 className="h-10 w-10 animate-spin" />
          <p>Fetching listings from yad2.co.il...</p>
        </div>
      ) : filtered.length === 0 ? (
        <div className="text-center py-16 text-muted-foreground">
          {results.length === 0 ? "No apartments found matching your filters." : "No apartments match this view."}
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          {filtered.map((apt) => (
            <ApartmentCard key={apt.yad2_id} apartment={apt} />
          ))}
        </div>
      )}
    </div>
  )
}
