import { useState, useEffect } from "react"
import { Plus } from "lucide-react"
import { Button } from "@/components/ui/button"
import { PreferenceCard } from "@/components/PreferenceCard"
import { PreferenceForm } from "@/components/PreferenceForm"
import { SearchResults } from "@/components/SearchResults"
import { api } from "@/lib/api"

export default function Preferences() {
  const [preferences, setPreferences] = useState([])
  const [loading, setLoading] = useState(true)
  const [showForm, setShowForm] = useState(false)
  const [editingPref, setEditingPref] = useState(null)
  const [activeRunId, setActiveRunId] = useState(null)

  async function loadPreferences() {
    try {
      const data = await api.preferences.list()
      setPreferences(data)
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { loadPreferences() }, [])

  function handleEdit(pref) {
    setEditingPref(pref)
    setShowForm(true)
  }

  function handleCloseForm() {
    setShowForm(false)
    setEditingPref(null)
  }

  function handleSearchStarted(runId) {
    setActiveRunId(runId)
  }

  if (activeRunId) {
    return (
      <div className="space-y-4">
        <SearchResults runId={activeRunId} onClose={() => setActiveRunId(null)} />
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Search Preferences</h1>
          <p className="text-muted-foreground text-sm mt-1">
            Create and manage your apartment search filters.
          </p>
        </div>
        <Button onClick={() => setShowForm(true)}>
          <Plus className="h-4 w-4" />
          New Preference
        </Button>
      </div>

      {loading ? (
        <p className="text-muted-foreground">Loading...</p>
      ) : preferences.length === 0 ? (
        <div className="text-center py-20 border-2 border-dashed rounded-lg">
          <p className="text-muted-foreground mb-3">No preferences yet.</p>
          <Button onClick={() => setShowForm(true)}>
            <Plus className="h-4 w-4" />
            Create your first preference
          </Button>
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {preferences.map((pref) => (
            <PreferenceCard
              key={pref.id}
              preference={pref}
              onEdit={handleEdit}
              onDelete={loadPreferences}
              onSearchStarted={handleSearchStarted}
            />
          ))}
        </div>
      )}

      {showForm && (
        <PreferenceForm
          open={showForm}
          onClose={handleCloseForm}
          preference={editingPref}
          onSaved={loadPreferences}
        />
      )}
    </div>
  )
}
