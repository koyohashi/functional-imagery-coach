// Pure helpers: cleaning the data, dates, and merging. No page or storage code here.
// Days are always plain "YYYY-MM-DD" text in the person's own time zone, so midnight and
// clock changes cannot shift a tick to another day.
(function (root) {
  'use strict'

  const isObj = (v) => v !== null && typeof v === 'object' && !Array.isArray(v)
  const obj = (v) => (isObj(v) ? v : {})
  const list = (v) => (Array.isArray(v) ? v : v === undefined || v === null ? [] : [v])
  // Without the marks that flip text direction for everything after them.
  const text = (v) =>
    typeof v === 'string' ? v.replace(/[\u202a-\u202e\u2066-\u2069]/g, '').trim() : typeof v === 'number' && Number.isFinite(v) ? String(v) : ''
  const pad = (n) => String(n).padStart(2, '0')

  /** The local calendar day of a Date. */
  const dayOf = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`

  const validDay = (s) => {
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s)
    if (!m) return false
    const d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3]))
    return d.getUTCMonth() === +m[2] - 1 && d.getUTCDate() === +m[3]
  }

  /** A day, or a time stamp turned into the local day. Anything else gives ''. */
  const toDay = (v) => {
    const s = text(v)
    if (validDay(s)) return s
    if (!validDay(s.slice(0, 10)) || !/^[T ]\d{2}:\d{2}/.test(s.slice(10))) return ''
    if (!/(Z|[+-]\d{2}:?\d{2})$/i.test(s)) return s.slice(0, 10)
    const d = new Date(s)
    return isNaN(d) ? '' : dayOf(d)
  }

  /** Move by whole calendar days. Uses UTC only for the sums, so a 23 or 25 hour day is still one day. */
  const addDays = (day, n) => {
    const [y, m, d] = day.split('-').map(Number)
    return new Date(Date.UTC(y, m - 1, d + n)).toISOString().slice(0, 10)
  }

  /** A Date at local noon, for showing a day's name. */
  const noon = (day) => {
    const [y, m, d] = day.split('-').map(Number)
    return new Date(y, m - 1, d, 12)
  }

  /** Month cells: null for the blanks before day 1. firstDay: 0 Sunday, 1 Monday. */
  const monthCells = (month, firstDay) => {
    const [y, m] = month.split('-').map(Number)
    const lead = (new Date(Date.UTC(y, m - 1, 1)).getUTCDay() - firstDay + 7) % 7
    const count = new Date(Date.UTC(y, m, 0)).getUTCDate()
    return Array(lead).fill(null).concat(Array.from({ length: count }, (_, i) => `${month}-${pad(i + 1)}`))
  }

  /** Same limits as write_data.py: inside this folder, or one level up. No links, no full paths. */
  const audioPath = (v) => {
    const s = text(v)
    const rest = s.startsWith('../') ? s.slice(3) : s
    if (!rest || /[\\:?#\u0000-\u001f]/.test(s) || rest.split('/').some((p) => p === '' || p === '..')) return ''
    return s
  }

  const score = (v, max) => (typeof v === 'number' && v >= 0 && v <= max ? v : null)

  /** Every step and every if-then pair. The older single fields count as a list of one. */
  const cleanPlan = (plan) => {
    const steps = list(plan.steps).map(obj).map((x) => ({ what: text(x.what), when: text(x.when), date: toDay(x.date) })).filter((x) => x.what)
    const obstacles = list(plan.obstacles).map(obj).map((x) => ({ obstacle: text(x.obstacle), ifThen: text(x.ifThen) })).filter((x) => x.obstacle || x.ifThen)
    const one = { what: text(plan.nextStep), when: text(plan.when), date: '' }
    const pair = { obstacle: text(plan.obstacle), ifThen: text(plan.ifThen) }
    return {
      steps: steps.length || !(one.what || one.when) ? steps : [one],
      obstacles: obstacles.length || !(pair.obstacle || pair.ifThen) ? obstacles : [pair],
    }
  }

  /** Steps with a date that has gone are no longer current. Dated ones come in order; the rest keep their place after them. */
  const splitSteps = (steps, today) => {
    const byDate = (a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : 0)
    return {
      current: steps.filter((s) => s.date && s.date >= today).sort(byDate).concat(steps.filter((s) => !s.date)),
      past: steps.filter((s) => s.date && s.date < today).sort(byDate),
    }
  }

  /** Every field present and of the right type, whatever came in. */
  const clean = (raw) => {
    const r = obj(raw)
    const image = obj(r.goalImage), cue = obj(r.cue), reminder = obj(r.reminder), audio = obj(r.audio)
    const byDay = (a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : 0)
    return {
      today: toDay(r.today), // only while a developer is testing with a pretend date
      name: text(r.name),
      goal: text(r.goal),
      reasons: list(r.reasons).map(text).filter(Boolean),
      goalImage: { text: text(image.text), senses: list(image.senses).map(text).filter(Boolean) },
      plan: cleanPlan(obj(r.plan)),
      cue: text(cue.text),
      reminder: { time: text(reminder.time) || text(cue.time), until: toDay(reminder.until), pretend: reminder.pretend === true },
      ratings: list(r.ratings).map(obj).map((x) => ({
        date: toDay(x.date), importance: score(x.importance, 100), confidence: score(x.confidence, 100), confidenceAbout: text(x.confidenceAbout), vividness: score(x.vividness, 10),
      })).filter((x) => x.date && (x.importance !== null || x.confidence !== null || x.vividness !== null)).sort(byDay),
      checkins: list(r.checkins).map(obj).map((x) => ({ date: toDay(x.date), label: text(x.label), done: x.done === true })).filter((x) => x.date).sort(byDay),
      practice: list(r.practice).map(obj).map((x) => ({ date: toDay(x.date), done: x.done === true, note: text(x.note) })).filter((x) => x.date),
      audio: { file: audioPath(audio.file), title: text(audio.title) },
    }
  }

  const hasContent = (d) => !!(d.goal || d.goalImage.text || d.goalImage.senses.length || d.reasons.length || d.plan.steps.length || d.plan.obstacles.length || d.cue)

  /**
   * One entry per day from both files, so a day in both counts once.
   * What practice.json says about a day always wins; data.js fills in the rest.
   */
  const mergePractice = (data, saved) => {
    const days = {}
    for (const p of data.practice) {
      const had = days[p.date]
      const notes = had && had.note ? [had.note] : []
      if (p.note && !notes.includes(p.note)) notes.push(p.note)
      days[p.date] = { done: p.done || !!(had && had.done), note: notes.join('\n') }
    }
    for (const [date, raw] of Object.entries(obj(obj(saved).days))) {
      if (!validDay(date) || !isObj(raw)) continue
      const day = { done: false, note: '', ...days[date] }
      if (typeof raw.done === 'boolean') day.done = raw.done
      if (typeof raw.note === 'string') day.note = text(raw.note)
      days[date] = day
    }
    return days
  }

  /** The next one still to do. If one was missed, that one, with no fuss. */
  const nextCheckin = (checkins) => checkins.find((c) => !c.done) || null

  /** Only the columns that have a number in them. */
  const ratingColumns = (ratings) => [
    { key: 'importance', label: 'Matters', max: 100 }, { key: 'confidence', label: 'Confident', max: 100 }, { key: 'vividness', label: 'Vivid', max: 10 },
  ].filter((c) => ratings.some((r) => r[c.key] !== null))

  const clock = (s) => {
    if (!Number.isFinite(s) || s < 0) return '0:00'
    return `${Math.floor(s / 60)}:${pad(Math.floor(s % 60))}`
  }

  const Logic = { dayOf, validDay, toDay, addDays, noon, monthCells, audioPath, clean, splitSteps, hasContent, mergePractice, nextCheckin, ratingColumns, clock }
  root.GoalLogic = Logic
  if (typeof module !== 'undefined') module.exports = Logic
})(typeof window !== 'undefined' ? window : globalThis)
