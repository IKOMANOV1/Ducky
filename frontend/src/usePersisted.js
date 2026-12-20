import { useEffect, useState } from 'react'

// Stan zapamiętywany w przeglądarce (localStorage), aby po odświeżeniu strony
// wybory i wpisane wartości nie znikały. `validate` odrzuca nieaktualne zapisy.
export default function usePersisted(key, initial, validate = () => true) {
  const storageKey = `ducky:${key}`
  const [value, setValue] = useState(() => {
    try {
      const raw = localStorage.getItem(storageKey)
      if (raw !== null) {
        const parsed = JSON.parse(raw)
        if (validate(parsed)) return parsed
      }
    } catch { /* brak dostępu do pamięci przeglądarki */ }
    return typeof initial === 'function' ? initial() : initial
  })
  useEffect(() => {
    try { localStorage.setItem(storageKey, JSON.stringify(value)) } catch { /* pomijamy */ }
  }, [storageKey, value])
  return [value, setValue]
}
