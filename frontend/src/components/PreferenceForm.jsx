import { useState } from "react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Switch } from "@/components/ui/switch"
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from "@/components/ui/dialog"
import { api } from "@/lib/api"

const ISRAELI_CITIES = [
  "Tel Aviv", "Jerusalem", "Haifa", "Rishon LeZion", "Petah Tikva",
  "Ashdod", "Netanya", "Beer Sheva", "Bnei Brak", "Holon",
  "Bat Yam", "Ramat Gan", "Ashkelon", "Rehovot", "Herzeliya",
  "Kfar Saba", "Ra'anana", "Modi'in", "Lod", "Ramla",
  "Nahariya", "Givatayim", "Nes Ziona", "Ramat HaSharon", "Yehud",
  "Kiryat Ata", "Akko", "Tiberias", "Nazareth", "Eilat",
]

const ROOM_OPTIONS = [1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5, "5+"]

function AmenityToggle({ label, value, onChange }) {
  // null = any, true = required, false = must not have
  const states = [null, true, false]
  const labels = { null: "Any", true: "Required", false: "None" }
  const styles = {
    null: "bg-gray-100 text-gray-600 border-gray-200",
    true: "bg-green-100 text-green-700 border-green-300",
    false: "bg-red-50 text-red-600 border-red-200",
  }
  const current = String(value)
  return (
    <div className="flex items-center gap-2">
      <span className="text-sm w-20">{label}</span>
      {states.map((s) => (
        <button
          key={String(s)}
          type="button"
          onClick={() => onChange(s)}
          className={`px-2 py-0.5 rounded border text-xs transition-colors ${
            String(value) === String(s) ? styles[String(s)] + " font-semibold" : "border-gray-200 text-gray-400"
          }`}
        >
          {labels[String(s)]}
        </button>
      ))}
    </div>
  )
}

const EMPTY_FORM = {
  name: "",
  min_price: "",
  max_price: "",
  min_rooms: "",
  max_rooms: "",
  min_size: "",
  max_size: "",
  cities: [],
  neighborhoods: [],
  has_parking: null,
  has_elevator: null,
  pet_friendly: null,
  min_floor: "",
  is_active: true,
  schedule_type: null,
  schedule_interval_min: "",
  schedule_cron: "",
}

function toApiPayload(form) {
  return {
    name: form.name,
    min_price: form.min_price ? parseInt(form.min_price) : null,
    max_price: form.max_price ? parseInt(form.max_price) : null,
    min_rooms: form.min_rooms ? parseFloat(form.min_rooms) : null,
    max_rooms: form.max_rooms ? parseFloat(form.max_rooms) : null,
    min_size: form.min_size ? parseInt(form.min_size) : null,
    max_size: form.max_size ? parseInt(form.max_size) : null,
    cities: form.cities,
    neighborhoods: form.neighborhoods,
    has_parking: form.has_parking,
    has_elevator: form.has_elevator,
    pet_friendly: form.pet_friendly,
    min_floor: form.min_floor ? parseInt(form.min_floor) : null,
    is_active: form.is_active,
    schedule_type: form.schedule_type || null,
    schedule_interval_min: form.schedule_interval_min ? parseInt(form.schedule_interval_min) : null,
    schedule_cron: form.schedule_cron || null,
  }
}

function fromPref(pref) {
  if (!pref) return EMPTY_FORM
  return {
    name: pref.name || "",
    min_price: pref.min_price ?? "",
    max_price: pref.max_price ?? "",
    min_rooms: pref.min_rooms ?? "",
    max_rooms: pref.max_rooms ?? "",
    min_size: pref.min_size ?? "",
    max_size: pref.max_size ?? "",
    cities: pref.cities || [],
    neighborhoods: pref.neighborhoods || [],
    has_parking: pref.has_parking ?? null,
    has_elevator: pref.has_elevator ?? null,
    pet_friendly: pref.pet_friendly ?? null,
    min_floor: pref.min_floor ?? "",
    is_active: pref.is_active ?? true,
    schedule_type: pref.schedule_type || null,
    schedule_interval_min: pref.schedule_interval_min ?? "",
    schedule_cron: pref.schedule_cron || "",
  }
}

export function PreferenceForm({ open, onClose, preference, onSaved }) {
  const [form, setForm] = useState(preference ? fromPref(preference) : EMPTY_FORM)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState("")
  const [cityInput, setCityInput] = useState("")

  const set = (field, value) => setForm((f) => ({ ...f, [field]: value }))

  const toggleCity = (city) => {
    setForm((f) => ({
      ...f,
      cities: f.cities.includes(city) ? f.cities.filter((c) => c !== city) : [...f.cities, city],
    }))
  }

  async function handleSubmit(e) {
    e.preventDefault()
    if (!form.name.trim()) { setError("Name is required"); return }
    setLoading(true)
    setError("")
    try {
      const payload = toApiPayload(form)
      if (preference?.id) {
        await api.preferences.update(preference.id, payload)
      } else {
        await api.preferences.create(payload)
      }
      onSaved?.()
      onClose()
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const filteredCities = ISRAELI_CITIES.filter(
    (c) => c.toLowerCase().includes(cityInput.toLowerCase()) && !form.cities.includes(c)
  )

  return (
    <Dialog open={open} onOpenChange={(v) => !v && onClose()}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle>{preference ? "Edit Preference" : "New Search Preference"}</DialogTitle>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="space-y-5">
          {/* Name */}
          <div className="space-y-1">
            <Label>Preference Name *</Label>
            <Input placeholder="e.g. Tel Aviv 3 rooms" value={form.name} onChange={(e) => set("name", e.target.value)} />
          </div>

          {/* Price */}
          <div className="space-y-1">
            <Label>Price Range (₪/month)</Label>
            <div className="flex gap-2 items-center">
              <Input type="number" placeholder="Min" value={form.min_price} onChange={(e) => set("min_price", e.target.value)} className="w-32" />
              <span className="text-muted-foreground">–</span>
              <Input type="number" placeholder="Max" value={form.max_price} onChange={(e) => set("max_price", e.target.value)} className="w-32" />
            </div>
          </div>

          {/* Rooms */}
          <div className="space-y-1">
            <Label>Number of Rooms</Label>
            <div className="flex gap-2 items-center">
              <Input type="number" step="0.5" placeholder="Min" value={form.min_rooms} onChange={(e) => set("min_rooms", e.target.value)} className="w-28" />
              <span className="text-muted-foreground">–</span>
              <Input type="number" step="0.5" placeholder="Max" value={form.max_rooms} onChange={(e) => set("max_rooms", e.target.value)} className="w-28" />
            </div>
          </div>

          {/* Size */}
          <div className="space-y-1">
            <Label>Apartment Size (m²)</Label>
            <div className="flex gap-2 items-center">
              <Input type="number" placeholder="Min m²" value={form.min_size} onChange={(e) => set("min_size", e.target.value)} className="w-28" />
              <span className="text-muted-foreground">–</span>
              <Input type="number" placeholder="Max m²" value={form.max_size} onChange={(e) => set("max_size", e.target.value)} className="w-28" />
            </div>
          </div>

          {/* Cities */}
          <div className="space-y-1">
            <Label>Cities / Areas (leave empty for all Israel)</Label>
            {form.cities.length > 0 && (
              <div className="flex flex-wrap gap-1.5 mb-2">
                {form.cities.map((c) => (
                  <span key={c} className="flex items-center gap-1 bg-primary/10 text-primary text-xs px-2 py-1 rounded-full">
                    {c}
                    <button type="button" onClick={() => toggleCity(c)} className="hover:text-destructive">×</button>
                  </span>
                ))}
              </div>
            )}
            <Input
              placeholder="Search cities..."
              value={cityInput}
              onChange={(e) => setCityInput(e.target.value)}
            />
            {cityInput && filteredCities.length > 0 && (
              <div className="border rounded-md max-h-32 overflow-y-auto mt-1">
                {filteredCities.slice(0, 8).map((c) => (
                  <button
                    key={c} type="button" onClick={() => { toggleCity(c); setCityInput("") }}
                    className="w-full text-left px-3 py-1.5 text-sm hover:bg-accent"
                  >
                    {c}
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Min Floor */}
          <div className="space-y-1">
            <Label>Minimum Floor</Label>
            <Input type="number" placeholder="e.g. 2" value={form.min_floor} onChange={(e) => set("min_floor", e.target.value)} className="w-28" />
          </div>

          {/* Amenities */}
          <div className="space-y-2">
            <Label>Amenities</Label>
            <AmenityToggle label="Parking" value={form.has_parking} onChange={(v) => set("has_parking", v)} />
            <AmenityToggle label="Elevator" value={form.has_elevator} onChange={(v) => set("has_elevator", v)} />
            <AmenityToggle label="Pets OK" value={form.pet_friendly} onChange={(v) => set("pet_friendly", v)} />
          </div>

          {/* Schedule */}
          <div className="space-y-2">
            <Label>Scheduled Search</Label>
            <div className="flex gap-2">
              {[
                { val: null, label: "None" },
                { val: "interval", label: "Every X min" },
                { val: "cron", label: "Time of day" },
              ].map(({ val, label }) => (
                <button
                  key={String(val)}
                  type="button"
                  onClick={() => set("schedule_type", val)}
                  className={`px-3 py-1 rounded border text-sm transition-colors ${
                    form.schedule_type === val
                      ? "bg-primary text-primary-foreground border-primary"
                      : "border-border hover:bg-accent"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>

            {form.schedule_type === "interval" && (
              <div className="flex items-center gap-2">
                <Label>Every</Label>
                <Input
                  type="number"
                  min="5"
                  placeholder="30"
                  value={form.schedule_interval_min}
                  onChange={(e) => set("schedule_interval_min", e.target.value)}
                  className="w-24"
                />
                <span className="text-sm text-muted-foreground">minutes</span>
              </div>
            )}

            {form.schedule_type === "cron" && (
              <div className="space-y-1">
                <Input
                  placeholder='Cron expression, e.g. "0 9,13,18 * * *" (9am, 1pm, 6pm daily)'
                  value={form.schedule_cron}
                  onChange={(e) => set("schedule_cron", e.target.value)}
                />
                <p className="text-xs text-muted-foreground">
                  Format: minute hour day month weekday (Israel time, UTC+2/3)
                </p>
              </div>
            )}
          </div>

          {/* Active toggle */}
          <div className="flex items-center gap-2">
            <Switch
              id="is-active"
              checked={form.is_active}
              onCheckedChange={(v) => set("is_active", v)}
            />
            <Label htmlFor="is-active">Active (enable scheduled runs)</Label>
          </div>

          {error && <p className="text-sm text-destructive">{error}</p>}

          <DialogFooter>
            <Button type="button" variant="outline" onClick={onClose} disabled={loading}>Cancel</Button>
            <Button type="submit" disabled={loading}>
              {loading ? "Saving..." : preference ? "Save Changes" : "Create Preference"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
