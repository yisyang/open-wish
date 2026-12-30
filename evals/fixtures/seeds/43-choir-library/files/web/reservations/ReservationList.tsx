import type { Copy } from '../api'

export function ReservationList({ copies }: { copies: Copy[] }) {
  return (
    <ul>
      {copies.map((copy) => (
        <li key={copy.id}>
          {copy.title} · copy {copy.number} · back {copy.due} <button>Reserve</button>
        </li>
      ))}
    </ul>
  )
}
