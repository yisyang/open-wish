import { useEffect, useState } from 'react'
import { Marker, Tiles } from './map'
import type { Station } from './types'

export function StationMap() {
  const [stations, setStations] = useState<Station[]>([])
  useEffect(() => {
    const load = () => fetch('/api/stations').then((r) => r.json()).then(setStations)
    load()
    const timer = setInterval(load, 5000)
    return () => clearInterval(timer)
  }, [])
  return (
    <Tiles>
      {stations.map((s) => {
        const last = s.observations[s.observations.length - 1]
        return <Marker key={s.id} at={[s.lat, s.lon]} label={`${s.name}: ${last?.count ?? 0} on ${last?.day ?? ''}`} />
      })}
    </Tiles>
  )
}
