import { useState } from "react"
import { ExternalLink, Car, Layers, PawPrint, ChevronLeft, ChevronRight, MapPin, Home, Maximize2 } from "lucide-react"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { cn } from "@/lib/utils"

function formatPrice(price) {
  if (!price) return "Price unlisted"
  return `${price.toLocaleString()} ₪/month`
}

function ChangeDiff({ changes }) {
  if (!changes || Object.keys(changes).length === 0) return null
  const labels = {
    price: "Price", rooms: "Rooms", size_sqm: "Size", floor: "Floor",
    description: "Description", has_parking: "Parking", has_elevator: "Elevator", pet_friendly: "Pets",
  }
  return (
    <div className="mt-2 p-2 bg-orange-50 border border-orange-200 rounded-md text-xs">
      <p className="font-semibold text-orange-700 mb-1">What changed:</p>
      {Object.entries(changes).map(([field, { old: oldVal, new: newVal }]) => (
        <div key={field} className="text-orange-600">
          <span className="font-medium">{labels[field] || field}:</span>{" "}
          <span className="line-through text-gray-400">{String(oldVal ?? "?")}</span>
          {" → "}
          <span className="font-semibold">{String(newVal ?? "?")}</span>
          {field === "price" && oldVal && newVal && (
            <span className={cn("ml-1", newVal < oldVal ? "text-green-600" : "text-red-600")}>
              ({newVal < oldVal ? "▼" : "▲"} {Math.abs(newVal - oldVal).toLocaleString()} ₪)
            </span>
          )}
        </div>
      ))}
    </div>
  )
}

function ImageCarousel({ images }) {
  const [idx, setIdx] = useState(0)
  if (!images || images.length === 0) {
    return (
      <div className="h-48 bg-gray-100 flex items-center justify-center rounded-t-lg">
        <Home className="h-12 w-12 text-gray-300" />
      </div>
    )
  }
  return (
    <div className="relative h-48 bg-gray-900 rounded-t-lg overflow-hidden">
      <img
        src={images[idx]}
        alt="Apartment"
        className="w-full h-full object-cover"
        onError={(e) => { e.target.style.display = "none" }}
      />
      {images.length > 1 && (
        <>
          <button
            onClick={() => setIdx((i) => (i - 1 + images.length) % images.length)}
            className="absolute left-1 top-1/2 -translate-y-1/2 bg-black/50 text-white rounded-full p-1 hover:bg-black/75"
          >
            <ChevronLeft className="h-4 w-4" />
          </button>
          <button
            onClick={() => setIdx((i) => (i + 1) % images.length)}
            className="absolute right-1 top-1/2 -translate-y-1/2 bg-black/50 text-white rounded-full p-1 hover:bg-black/75"
          >
            <ChevronRight className="h-4 w-4" />
          </button>
          <div className="absolute bottom-2 left-1/2 -translate-x-1/2 flex gap-1">
            {images.map((_, i) => (
              <div key={i} className={cn("w-1.5 h-1.5 rounded-full", i === idx ? "bg-white" : "bg-white/50")} />
            ))}
          </div>
        </>
      )}
    </div>
  )
}

export function ApartmentCard({ apartment }) {
  const { status, changes, images, price, rooms, size_sqm, floor, total_floors,
    address, city, neighborhood, has_parking, has_elevator, pet_friendly,
    url, title, description } = apartment

  const location = [neighborhood, city].filter(Boolean).join(", ") || "Israel"
  const floorStr = floor != null
    ? `Floor ${floor}${total_floors ? `/${total_floors}` : ""}`
    : null

  return (
    <Card className="overflow-hidden flex flex-col h-full">
      <div className="relative">
        <ImageCarousel images={images} />
        {status === "new" && (
          <Badge className="absolute top-2 left-2 bg-green-500 text-white border-0">New</Badge>
        )}
        {status === "changed" && (
          <Badge className="absolute top-2 left-2 bg-orange-500 text-white border-0">Updated</Badge>
        )}
      </div>

      <CardContent className="p-4 flex flex-col gap-2 flex-1">
        {/* Price */}
        <div className="text-xl font-bold text-primary">{formatPrice(price)}</div>

        {/* Location */}
        <div className="flex items-center gap-1 text-sm text-muted-foreground">
          <MapPin className="h-3.5 w-3.5 shrink-0" />
          <span>{location}</span>
          {address && <span className="text-xs">— {address}</span>}
        </div>

        {/* Key stats */}
        <div className="flex flex-wrap gap-3 text-sm">
          {rooms != null && (
            <span className="flex items-center gap-1">
              <Home className="h-3.5 w-3.5" /> {rooms} rooms
            </span>
          )}
          {size_sqm != null && (
            <span className="flex items-center gap-1">
              <Maximize2 className="h-3.5 w-3.5" /> {size_sqm} m²
            </span>
          )}
          {floorStr && (
            <span className="flex items-center gap-1">
              <Layers className="h-3.5 w-3.5" /> {floorStr}
            </span>
          )}
        </div>

        {/* Amenities */}
        <div className="flex flex-wrap gap-1.5">
          {has_parking && <Badge variant="secondary"><Car className="h-3 w-3 mr-1" />Parking</Badge>}
          {has_elevator && <Badge variant="secondary"><Layers className="h-3 w-3 mr-1" />Elevator</Badge>}
          {pet_friendly && <Badge variant="secondary"><PawPrint className="h-3 w-3 mr-1" />Pets OK</Badge>}
        </div>

        {/* Description snippet */}
        {description && (
          <p className="text-xs text-muted-foreground line-clamp-2">{description}</p>
        )}

        {/* Change diff */}
        {status === "changed" && <ChangeDiff changes={changes} />}

        {/* CTA */}
        <div className="mt-auto pt-2">
          <a href={url} target="_blank" rel="noopener noreferrer" className="w-full">
            <Button variant="outline" size="sm" className="w-full">
              <ExternalLink className="h-3.5 w-3.5" />
              View on Yad2
            </Button>
          </a>
        </div>
      </CardContent>
    </Card>
  )
}
