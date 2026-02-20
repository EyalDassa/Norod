import { useState } from "react"
import { Play, Edit2, Trash2, Clock, Send, Monitor, ToggleLeft, ToggleRight } from "lucide-react"
import { Card, CardContent } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from "@/components/ui/dialog"
import { api } from "@/lib/api"

function formatSchedule(pref) {
  if (!pref.schedule_type) return null
  if (pref.schedule_type === "interval") return `Every ${pref.schedule_interval_min} min`
  if (pref.schedule_type === "cron") return `Cron: ${pref.schedule_cron}`
  return null
}

function filterSummary(pref) {
  const parts = []
  if (pref.min_price || pref.max_price) {
    parts.push(`${pref.min_price?.toLocaleString() ?? "0"} – ${pref.max_price?.toLocaleString() ?? "∞"} ₪`)
  }
  if (pref.min_rooms || pref.max_rooms) {
    parts.push(`${pref.min_rooms ?? "?"}–${pref.max_rooms ?? "?"} rooms`)
  }
  if (pref.cities?.length) parts.push(pref.cities.join(", "))
  if (pref.min_size || pref.max_size) {
    parts.push(`${pref.min_size ?? "?"}–${pref.max_size ?? "?"}m²`)
  }
  return parts.join(" · ") || "No filters set"
}

function RunModal({ open, onClose, onRun }) {
  return (
    <Dialog open={open} onOpenChange={(v) => !v && onClose()}>
      <DialogContent className="max-w-sm">
        <DialogHeader>
          <DialogTitle>Run Search Now</DialogTitle>
        </DialogHeader>
        <p className="text-sm text-muted-foreground">Where should the results be shown?</p>
        <DialogFooter className="flex-col gap-2 sm:flex-col">
          <Button className="w-full" onClick={() => onRun(false)}>
            <Monitor className="h-4 w-4" />
            Display in app
          </Button>
          <Button variant="outline" className="w-full" onClick={() => onRun(true)}>
            <Send className="h-4 w-4" />
            Send to Telegram
          </Button>
          <Button variant="ghost" className="w-full" onClick={onClose}>Cancel</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

export function PreferenceCard({ preference, onEdit, onDelete, onSearchStarted }) {
  const [showRunModal, setShowRunModal] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [toggling, setToggling] = useState(false)

  const schedule = formatSchedule(preference)

  async function handleRun(sendTelegram) {
    setShowRunModal(false)
    try {
      const run = await api.search.start(preference.id, { sendTelegram })
      onSearchStarted?.(run.id)
    } catch (err) {
      alert("Failed to start search: " + err.message)
    }
  }

  async function handleDelete() {
    if (!confirm(`Delete preference "${preference.name}"?`)) return
    setDeleting(true)
    try {
      await api.preferences.delete(preference.id)
      onDelete?.()
    } catch (err) {
      alert("Delete failed: " + err.message)
      setDeleting(false)
    }
  }

  async function handleToggleActive() {
    setToggling(true)
    try {
      await api.preferences.update(preference.id, {
        ...preference,
        is_active: !preference.is_active,
      })
      onDelete?.() // Triggers parent refresh
    } catch (err) {
      alert("Update failed: " + err.message)
    } finally {
      setToggling(false)
    }
  }

  return (
    <>
      <Card className={`transition-opacity ${!preference.is_active ? "opacity-60" : ""}`}>
        <CardContent className="p-4 space-y-3">
          <div className="flex items-start justify-between gap-2">
            <div className="flex-1 min-w-0">
              <h3 className="font-semibold text-base truncate">{preference.name}</h3>
              <p className="text-xs text-muted-foreground mt-0.5 truncate">{filterSummary(preference)}</p>
            </div>
            <div className="flex gap-1 shrink-0">
              {!preference.is_active && <Badge variant="secondary">Inactive</Badge>}
              {schedule && <Badge variant="outline" className="flex items-center gap-1"><Clock className="h-3 w-3" />{schedule}</Badge>}
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            <Button size="sm" onClick={() => setShowRunModal(true)}>
              <Play className="h-3.5 w-3.5" />
              Run Now
            </Button>
            <Button size="sm" variant="outline" onClick={() => onEdit?.(preference)}>
              <Edit2 className="h-3.5 w-3.5" />
              Edit
            </Button>
            <Button
              size="sm" variant="ghost"
              onClick={handleToggleActive}
              disabled={toggling}
              title={preference.is_active ? "Deactivate" : "Activate"}
            >
              {preference.is_active
                ? <ToggleRight className="h-4 w-4 text-green-600" />
                : <ToggleLeft className="h-4 w-4 text-gray-400" />}
            </Button>
            <Button size="sm" variant="ghost" onClick={handleDelete} disabled={deleting} className="text-destructive hover:text-destructive">
              <Trash2 className="h-3.5 w-3.5" />
            </Button>
          </div>
        </CardContent>
      </Card>

      <RunModal
        open={showRunModal}
        onClose={() => setShowRunModal(false)}
        onRun={handleRun}
      />
    </>
  )
}
