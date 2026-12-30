import { sortCopies } from './sortCopies'
import type { Copy } from '../api'

export function LoanList({ copies }: { copies: Copy[] }) {
  return (
    <ul>
      {sortCopies(copies).map((copy) => (
        <li key={copy.id}>
          {copy.title} · copy {copy.number} {copy.singer ? `· with ${copy.singer}` : <button>Borrow</button>}
        </li>
      ))}
    </ul>
  )
}
