import { useEffect, useRef, useState } from 'react'
import { api } from '../api.js'

const REASONS = [
  ['fake', 'Fałszywa informacja'],
  ['wrong_coin', 'Błędnie przypisana kryptowaluta'],
  ['spam', 'Spam lub reklama'],
  ['other', 'Inny powód'],
]

export default function ReportDialog({ news, onClose, onDone }) {
  const ref = useRef(null)
  const [reason, setReason] = useState('fake')
  const [comment, setComment] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    const d = ref.current
    if (news && !d.open) { setReason('fake'); setComment(''); setError(''); d.showModal() }
    if (!news && d.open) d.close()
  }, [news])

  const submit = async (e) => {
    e.preventDefault()
    try {
      await api.report(news.id, reason, comment)
      onDone(news.id)
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <dialog ref={ref} className="dialog" onClose={onClose}>
      <form onSubmit={submit}>
        <h2>Zgłoś wiadomość</h2>
        <p className="muted">{news?.title}</p>
        <fieldset className="radios">
          <legend className="sr-only">Powód</legend>
          {REASONS.map(([key, text]) => (
            <label key={key}><input type="radio" name="reason" value={key} checked={reason === key} onChange={() => setReason(key)} /> {text}</label>
          ))}
        </fieldset>
        <label>Komentarz dla moderatora (opcjonalnie)
          <textarea rows={3} maxLength={500} value={comment} onChange={(e) => setComment(e.target.value)} />
        </label>
        {error && <p className="error" role="alert">{error}</p>}
        <div className="row-end">
          <button type="button" className="btn" onClick={onClose}>Anuluj</button>
          <button type="submit" className="btn btn-primary">Wyślij zgłoszenie</button>
        </div>
      </form>
    </dialog>
  )
}
