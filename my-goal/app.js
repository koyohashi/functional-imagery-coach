// Draws the page. All values from data.js and practice.json go in as plain text (textContent), never as HTML.
(function () {
  'use strict'
  const L = window.GoalLogic
  const $ = (id) => document.getElementById(id)
  const store = window.openStore()
  const locale = 'en-GB' // one style of date everywhere, the same as in the reminders and the chat: Saturday 26 December
  const fmt = (day, options) => new Intl.DateTimeFormat(locale, options).format(L.noon(day))
  const longDay = (day) => fmt(day, { weekday: 'long', day: 'numeric', month: 'long' }).replace(',', '')
  const today = () => data.today || L.dayOf(new Date())
  const firstDay = (() => {
    try {
      const l = new Intl.Locale(navigator.language || locale)
      return (l.getWeekInfo ? l.getWeekInfo() : l.weekInfo).firstDay % 7
    } catch { return 1 }
  })()

  let data = L.clean(window.GOAL_DATA)
  let dataOk = window.GOAL_DATA !== undefined
  let practice = { version: 1, days: {} }
  let days = {}
  let now = today()
  let selected = now
  let month = now.slice(0, 7)
  let problem = ''
  let dataVersion = null
  let saving = false
  let noteBase = '' // the note as last shown, to tell if the person has typed

  const put = (el, value) => { el.textContent = value; el.hidden = !value }
  const el = (tag, value, cls) => {
    const e = document.createElement(tag)
    if (value !== undefined) e.textContent = value
    if (cls) e.className = cls
    return e
  }
  const li = (value) => { const e = el('li', value); e.dir = 'auto'; return e }
  const entry = (day) => days[day] || { done: false, note: '' }
  const dirty = () => store.canSave && $('note').value.trim() !== noteBase.trim()

  const PROBLEMS = {
    offline: 'Not connected, so nothing new is being saved. Start serve.py again (or ask your coach to), then open the page it gives you.',
    restarted: 'This page was opened before the last restart. Copy any unsaved note, then reload the page.',
    unreadable: 'practice.json can’t be read, so nothing is being saved over it. Ask your coach to repair the file.',
    failed: 'That didn’t save. Please try again.',
  }

  // ---------- the parts that come from data.js ----------
  function drawData() {
    const any = L.hasContent(data)
    document.title = data.goal || 'My goal'
    $('goal').textContent = data.goal || 'My goal'
    $('goal').dataset.long = data.goal.length > 90 ? 'yes' : 'no'
    put($('owner'), data.name)
    $('intro').hidden = any

    const image = data.goalImage
    $('picture-sec').hidden = !any && !data.audio.file
    $('picture').textContent = image.text || (image.senses.length ? '' : 'Your picture isn’t here yet. You’ll build it with your coach.')
    $('picture').hidden = !$('picture').textContent
    $('picture').classList.toggle('empty', !image.text)
    $('senses').replaceChildren(...image.senses.map(li))
    $('senses').hidden = !image.senses.length
    drawAudio(any)

    $('reasons-sec').hidden = !data.reasons.length
    $('reasons').replaceChildren(...data.reasons.map(li))

    $('plan-sec').hidden = !any
    put($('whole-goal'), data.plan.steps.length && data.goal ? `Working towards: ${data.goal}` : '')
    $('snags').replaceChildren(...data.plan.obstacles.map((x) => {
      const item = el('li')
      const line = (label, value) => { if (value) { const v = el('p', value); v.dir = 'auto'; item.append(el('h4', label), v) } }
      line('If this happens', x.obstacle)
      line('I’ll do this', x.ifThen)
      return item
    }))
    $('snags-box').hidden = !data.plan.obstacles.length

    $('ratings-sec').hidden = data.ratings.length < 2
    const cell = (v) => (v === null ? '–' : String(v))
    const columns = L.ratingColumns(data.ratings)
    $('ratings-head').replaceChildren(...['Date', ...columns.map((c) => c.label)].map((x) => { const h = el('th', x); h.scope = 'col'; return h }))
    $('ratings-note').textContent = columns.map((c) => `${c.label} is out of ${c.max}.`).join(' ')
    $('ratings').replaceChildren(...data.ratings.flatMap((r) => {
      const row = el('tr')
      const d = el('th', fmt(r.date, { day: 'numeric', month: 'short', year: '2-digit' }))
      d.scope = 'row'
      row.append(d, ...columns.map((c) => el('td', cell(r[c.key]))))
      if (r.confidence === null || !r.confidenceAbout) return [row]
      const about = el('tr', undefined, 'about')
      const what = el('td', `Confident about: ${r.confidenceAbout}`)
      what.colSpan = columns.length + 1
      what.dir = 'auto'
      about.append(what)
      row.className = 'has-about'
      return [row, about]
    }))
  }

  /** The cue and the reminder are two different things, so each has its own line. */
  function drawCue() {
    const { time, until, pretend } = data.reminder
    const over = until && until < now
    const row = (label, value) => { const v = el('dd', value); v.dir = 'auto'; return [el('dt', label), v] }
    $('cue').replaceChildren(
      ...(data.cue ? row('Your cue', data.cue) : []),
      ...(over ? row('Daily reminder', `Ended on ${longDay(until)}. A check-in with your coach adds more.`)
        : time ? row('Daily reminder', time + (until ? `, until ${longDay(until)}` : '') + (pretend ? '. Pretend only: this is a test copy, so nothing will arrive.' : '')) : []))
    $('cue').hidden = !$('cue').childElementCount
  }

  /** Drawn again after midnight, so a step for "tonight" stops looking current the next day. */
  function drawSteps() {
    const { current, past } = L.splitSteps(data.plan.steps, now)
    const item = (s, gone) => {
      const e = el('li')
      const what = el('p', s.what, 'what')
      what.dir = 'auto'
      const day = !s.date ? '' : s.date === now ? `Today, ${longDay(s.date)}` : longDay(s.date)
      const when = el('p', [gone ? `Planned for ${day}` : day, s.when].filter(Boolean).join(day ? ', ' : ''), 'when')
      when.dir = 'auto'
      e.append(what, ...(when.textContent ? [when] : []))
      return e
    }
    $('steps').replaceChildren(...current.map((s) => item(s, false)))
    $('steps').hidden = !current.length
    put($('no-step'), current.length ? '' : past.length ? 'No step coming up. You can choose the next one with your coach.' : 'No next step yet. You can choose one with your coach.')
    $('past').replaceChildren(...past.map((s) => item(s, true)))
    $('past-box').hidden = !past.length
  }

  function drawNextCheckin() {
    const c = L.nextCheckin(data.checkins)
    $('next-sec').hidden = !L.hasContent(data) && !c
    $('next-date').classList.toggle('empty', !c)
    if (!c) {
      $('next-date').textContent = data.checkins.length ? 'Nothing planned. Open a chat with your coach any time.' : 'No date yet. You can set one with your coach.'
      put($('next-label'), '')
      return
    }
    const full = fmt(c.date, { weekday: 'long', day: 'numeric', month: 'long', ...(c.date.slice(0, 4) !== now.slice(0, 4) ? { year: 'numeric' } : {}) }).replace(',', '')
    $('next-date').textContent = c.date === now ? 'Today' : c.date === L.addDays(now, 1) ? 'Tomorrow' : c.date < now ? 'Whenever you’re ready' : full
    put($('next-label'), [c.label, c.date < now ? `It was planned for ${full}.` : ''].filter(Boolean).join(' · '))
  }

  // ---------- audio ----------
  const audio = $('audio')
  let audioFor = null
  function drawAudio(any) {
    const { file, title } = data.audio
    $('audio-title').textContent = title || 'Your guided practice'
    if (file === audioFor) return
    audioFor = file
    $('player').hidden = !file
    put($('audio-note'), !file && any ? 'Your guided audio will play here once it’s made.' : '')
    if (!file) { audio.removeAttribute('src'); audio.load(); return }
    const token = window.goalToken()
    audio.src = token ? `audio?k=${token}&v=${encodeURIComponent(file)}` : file.split('/').map(encodeURIComponent).join('/')
  }
  function drawTime() {
    const total = Number.isFinite(audio.duration) ? audio.duration : 0
    $('seek').max = Math.max(1, Math.floor(total))
    $('seek').value = Math.floor(audio.currentTime)
    $('seek').setAttribute('aria-valuetext', `${L.clock(audio.currentTime)} of ${L.clock(total)}`)
    $('audio-time').textContent = `${L.clock(audio.currentTime)} / ${L.clock(total)}`
  }
  for (const e of ['timeupdate', 'loadedmetadata', 'durationchange', 'seeked']) audio.addEventListener(e, drawTime)
  for (const e of ['play', 'pause', 'ended']) audio.addEventListener(e, () => {
    $('player').dataset.playing = audio.paused ? 'no' : 'yes'
    $('play').setAttribute('aria-label', audio.paused ? 'Play' : 'Pause')
  })
  audio.addEventListener('error', () => {
    if (!audioFor) return
    $('player').hidden = true
    put($('audio-note'), 'Your audio file can’t be opened. Ask your coach to check where it’s saved.')
  })
  $('play').addEventListener('click', () => { if (audio.paused) audio.play().catch(() => {}); else audio.pause() })
  $('seek').addEventListener('input', () => { audio.currentTime = Number($('seek').value) })

  // ---------- the check-in and the calendar ----------
  function drawCheckin(keepNote) {
    const e = entry(selected)
    const isToday = selected === now
    $('day').textContent = isToday ? `Today, ${longDay(selected)}` : longDay(selected)
    $('tick').setAttribute('aria-pressed', String(e.done))
    $('tick-label').textContent = e.done ? 'Practice done' : 'I did my practice'
    $('tick').disabled = !store.canSave
    $('note-box').hidden = !store.canSave
    put($('note-text'), store.canSave ? '' : e.note)
    if (!keepNote) { $('note').value = e.note; noteBase = e.note }
    $('to-today').hidden = isToday
    drawNoteButton()
  }
  const drawNoteButton = () => { $('save-note').hidden = !store.canSave; $('save-note').disabled = !dirty() }
  const say = (message) => { $('status').textContent = message }

  function drawCalendar() {
    $('cal-h').textContent = fmt(`${month}-01`, { month: 'long', year: 'numeric' })
    $('next').disabled = month >= now.slice(0, 7)
    $('prev').disabled = month <= '2000-01'
    const focusDay = selected.startsWith(month) ? selected : month === now.slice(0, 7) ? now : `${month}-01`
    $('cal').replaceChildren(...L.monthCells(month, firstDay).map((day) => {
      if (!day) return el('span')
      const n = String(Number(day.slice(8)))
      if (day > now) return el('span', n, 'day later')
      const e = entry(day)
      const b = el('button', n, 'day')
      b.type = 'button'
      b.dataset.day = day
      if (e.done) b.dataset.done = ''
      if (e.note) b.dataset.note = ''
      if (day === selected) b.setAttribute('aria-current', 'date')
      b.tabIndex = day === focusDay ? 0 : -1
      b.setAttribute('aria-label', [longDay(day), day === now && 'today', e.done && 'practice done', e.note && 'has a note'].filter(Boolean).join(', '))
      return b
    }))
    const total = Object.entries(days).filter(([d, e]) => e.done && d <= now).length
    $('cal-hint').textContent = (total ? `${total} ${total === 1 ? 'day' : 'days'} of practice so far. ` : '') + (store.canSave ? 'Choose any day to see or change it.' : 'Choose any day to see it.')
  }

  function drawWeekdays() {
    // 1 January 2023 was a Sunday
    $('weekdays').replaceChildren(...Array.from({ length: 7 }, (_, i) => el('span', fmt(L.addDays('2023-01-01', firstDay + i), { weekday: 'short' }).slice(0, 2))))
  }

  function drawNotice() {
    const message = !store.canSave ? 'You can look but not tick yet. To save, ask your coach to “open my goal page”, or run python3 serve.py in this folder.'
      : problem ? PROBLEMS[problem]
      : !dataOk ? 'Your goal isn’t showing, because data.js isn’t here yet or can’t be read. Ask your coach to open your goal page.' : ''
    if ($('notice').textContent !== message) put($('notice'), message)
  }

  function draw(keepNote) {
    days = L.mergePractice(data, practice)
    const focused = document.activeElement && document.activeElement.dataset.day
    drawCheckin(keepNote)
    drawCalendar()
    if (focused) focusDay(focused)
    drawCue()
    drawSteps()
    drawNextCheckin()
    drawNotice()
    $('foot').textContent = store.canSave ? 'Your ticks and notes are saved in practice.json on this computer. Your coach reads them when you next chat, and not before.' : ''
  }
  const focusDay = (day) => { const b = $('cal').querySelector(`[data-day="${day}"]`); if (b) b.focus() }

  // ---------- saving and loading ----------
  async function save(date, patch, done) {
    saving = true
    $('tick').setAttribute('aria-busy', 'true')
    try {
      const got = await store.saveDay(date, patch)
      practice = got.practice
      problem = ''
      if (patch.note !== undefined && date === selected) noteBase = patch.note
      draw(date === selected && dirty())
      say(done)
      return true
    } catch (e) {
      problem = PROBLEMS[e.code] ? e.code : 'failed'
      drawNotice()
      say('Not saved.')
      return false
    } finally {
      saving = false
      $('tick').removeAttribute('aria-busy')
    }
  }
  const noteValue = () => $('note').value.trim()
  const flushNote = async () => (dirty() ? save(selected, { note: noteValue() }, 'Note saved.') : true)

  function loadDataFile(version) {
    return new Promise((resolve) => {
      const s = document.createElement('script')
      const finish = () => {
        s.remove()
        dataOk = window.GOAL_DATA !== undefined
        if (dataOk) data = L.clean(window.GOAL_DATA) // if it is broken, keep showing the last good one
        drawData()
        resolve()
      }
      window.GOAL_DATA = undefined
      s.onload = s.onerror = finish
      s.src = `data.js?k=${window.goalToken()}&v=${encodeURIComponent(version)}`
      document.head.append(s)
    })
  }

  let loading = false
  async function refresh() {
    rollOver()
    if (!store.canSave || loading || saving) return
    loading = true
    try {
      const got = await store.load()
      practice = got.practice
      problem = ''
      if (dataVersion !== null && got.dataVersion !== dataVersion) { await loadDataFile(got.dataVersion); rollOver() }
      dataVersion = got.dataVersion
    } catch (e) { problem = PROBLEMS[e.code] ? e.code : 'failed' } finally { loading = false }
    draw(dirty())
  }

  /** After midnight, move on to the new day, unless a note for the old one is still being written. */
  function rollOver() {
    const t = today()
    if (t === now) return
    const wasToday = selected === now
    const monthWasNow = month === now.slice(0, 7)
    now = t
    if (selected > now || (wasToday && !dirty())) selected = now
    if (monthWasNow) month = now.slice(0, 7)
    draw(dirty())
  }

  async function choose(day) {
    if (!(await flushNote())) return
    selected = day
    month = day.slice(0, 7)
    say('')
    draw()
  }

  $('tick').addEventListener('click', async () => {
    if (saving) return
    if (selected === now && today() !== now && !dirty()) rollOver()
    const done = !entry(selected).done
    const patch = dirty() ? { done, note: noteValue() } : { done }
    await save(selected, patch, done ? 'Saved. Press the tick again to undo.' : 'Tick removed.')
  })
  $('note').addEventListener('input', () => { drawNoteButton(); say('') })
  $('save-note').addEventListener('click', async () => { if (!saving && (await flushNote())) $('note').focus() })
  $('to-today').addEventListener('click', async () => { await choose(today()); $('day').focus() })
  const turn = (by) => { const [y, m] = month.split('-').map(Number); month = new Date(Date.UTC(y, m - 1 + by, 1)).toISOString().slice(0, 7); drawCalendar() }
  $('prev').addEventListener('click', () => turn(-1))
  $('next').addEventListener('click', () => turn(1))
  $('cal').addEventListener('click', async (ev) => {
    const b = ev.target.closest('[data-day]')
    if (!b || saving) return
    const day = b.dataset.day
    await choose(day)
    if (selected !== day) return
    $('day').focus({ preventScroll: true })
    const calm = matchMedia('(prefers-reduced-motion: reduce)').matches
    $('day').scrollIntoView({ block: 'nearest', behavior: calm ? 'auto' : 'smooth' })
  })
  $('cal').addEventListener('keydown', (ev) => {
    const by = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 }[ev.key]
    const from = ev.target.dataset.day
    if (!by || !from) return
    ev.preventDefault()
    const to = L.addDays(from, by)
    if (to > now || to < '2000-01-01') return
    if (!to.startsWith(month)) { month = to.slice(0, 7); drawCalendar() }
    for (const b of $('cal').querySelectorAll('[data-day]')) b.tabIndex = b.dataset.day === to ? 0 : -1
    focusDay(to)
  })
  addEventListener('beforeunload', (ev) => { if (dirty()) ev.preventDefault() })
  addEventListener('focus', refresh)
  document.addEventListener('visibilitychange', () => { if (!document.hidden) refresh() })
  setInterval(() => { if (!document.hidden) refresh() }, 20000)

  // On a phone the calendar comes straight after today; on a wide screen it sits beside it.
  const narrow = matchMedia('(max-width: 780px)')
  const placeCalendar = () => { if (narrow.matches) $('today').after($('cal-sec')); else $('side').prepend($('cal-sec')) }
  narrow.addEventListener('change', placeCalendar)

  placeCalendar()
  drawWeekdays()
  drawData()
  draw()
  refresh()
})()
