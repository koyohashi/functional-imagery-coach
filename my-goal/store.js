// The only place that knows where ticks and notes are kept. To keep them somewhere else, write another
// object with the same three parts and return it from openStore():
//   canSave              true if ticks can be saved
//   load()               -> { practice, dataVersion }   practice is the content of practice.json
//   saveDay(date, patch) -> the same; patch is { done?: boolean, note?: string }
// Both reject with an Error whose .code is one of: offline, restarted, unreadable, failed.
(function () {
  'use strict'

  const fail = (code) => Object.assign(new Error(code), { code })

  function localServer(token) {
    let queue = Promise.resolve() // one request at a time, so an old answer can't replace a newer one
    const call = (options) => {
      const run = async () => {
        let res
        try {
          res = await fetch('api/practice', { ...options, cache: 'no-store', headers: { 'X-Goal-Token': token, ...(options.headers || {}) } })
        } catch { throw fail('offline') }
        if (res.status === 403) throw fail('restarted')
        if (res.status === 409) throw fail('unreadable')
        if (!res.ok) throw fail('failed')
        return res.json()
      }
      const result = queue.then(run)
      queue = result.catch(() => {})
      return result
    }
    return {
      canSave: true,
      load: () => call({}),
      saveDay: (date, patch) => call({ method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ date, ...patch }) }),
    }
  }

  const readOnly = {
    canSave: false,
    load: async () => ({ practice: { version: 1, days: {} }, dataVersion: '' }),
    saveDay: async () => { throw fail('offline') },
  }

  // serve.py puts a new token in the page each time it starts. Opened as a plain file, there is none.
  window.openStore = () => {
    const token = document.querySelector('meta[name="goal-token"]').content
    return token ? localServer(token) : readOnly
  }
  window.goalToken = () => document.querySelector('meta[name="goal-token"]').content
})()
