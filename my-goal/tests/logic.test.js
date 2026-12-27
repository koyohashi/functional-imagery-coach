// node --test tests/logic.test.js
const test = require('node:test')
const assert = require('node:assert')
const fs = require('node:fs')
const path = require('node:path')
const vm = require('node:vm')
const L = require('../logic.js')
const here = (f) => fs.readFileSync(path.join(__dirname, '..', f), 'utf8')

test('any shape of data becomes a full, safe object', () => {
  for (const raw of [undefined, null, 5, 'x', [], {}, { reasons: 4, goalImage: [], plan: 'x', ratings: {}, practice: [null, 3, {}], checkins: 'no', cue: null, audio: 7 }]) {
    const d = L.clean(raw)
    assert.equal(d.goal, '')
    assert.deepEqual([d.ratings, d.practice, d.checkins], [[], [], []])
    assert.doesNotMatch(JSON.stringify(d), /undefined|\[object/)
  }
  assert.deepEqual(L.clean({ reasons: 'just one' }).reasons, ['just one'])
})

test('hostile text stays plain text', () => {
  assert.equal(L.clean({ goal: '<script>alert(1)</script>' }).goal, '<script>alert(1)</script>')
  assert.equal(L.clean({ goal: 'a\u202eb' }).goal, 'ab')
  assert.doesNotMatch(here('app.js') + here('store.js'), /innerHTML|outerHTML|insertAdjacentHTML|document\.write|eval\(/)
})

test('the page loads nothing from the internet', () => {
  const all = here('index.html') + here('app.js') + here('store.js') + here('style.css')
  assert.deepEqual(all.match(/https?:\/\/[^\s'"]+/g), ['http://www.w3.org/2000/svg'])
})

test('no text under 15px', () => {
  for (const m of here('style.css').matchAll(/font(?:-size)?:[^;]*?([\d.]+)px/g)) assert.ok(+m[1] >= 15, m[0])
})

test('audio paths', () => {
  for (const ok of ['a.mp3', 'audio/my file.mp3', '../audio/a.mp3', 'it’s.mp3', 'a..b.mp3']) assert.equal(L.audioPath(ok), ok)
  for (const bad of ['', '/etc/a.mp3', '../../a.mp3', 'x/../a.mp3', 'http://x/a.mp3', 'javascript:1', '..\\a.mp3', '//x/a.mp3', 'a.mp3?x', null]) assert.equal(L.audioPath(bad), '')
})

test('days: real dates only, and time stamps use the local day', () => {
  assert.equal(L.toDay('2026-02-30'), '')
  assert.equal(L.toDay('2028-02-29'), '2028-02-29')
  assert.equal(L.toDay('tomorrow'), '')
  const { execFileSync } = require('node:child_process')
  const run = (tz, code) => execFileSync(process.execPath, ['-e', `const L=require(${JSON.stringify(path.join(__dirname, '../logic.js'))});console.log(${code})`], { env: { ...process.env, TZ: tz } }).toString().trim()
  assert.equal(run('Asia/Tokyo', `L.toDay('2026-12-26T23:30:00Z')`), '2026-12-27')
  assert.equal(run('America/New_York', `L.toDay('2026-12-26T03:30:00Z')`), '2026-12-25')
  // one minute each side of local midnight
  assert.equal(run('Asia/Tokyo', `[L.dayOf(new Date('2026-12-26T14:59:00Z')),L.dayOf(new Date('2026-12-26T15:01:00Z'))].join()`), '2026-12-26,2026-12-27')
  // clocks change on 8 March and 1 November 2026 in New York, and at midnight in Santiago
  assert.equal(run('America/New_York', `[L.addDays('2026-03-08',1),L.addDays('2026-03-08',-1),L.addDays('2026-11-01',1),L.dayOf(L.noon('2026-03-08'))].join()`), '2026-03-09,2026-03-07,2026-11-02,2026-03-08')
  assert.equal(run('America/Santiago', `[L.addDays('2026-09-05',1),L.dayOf(L.noon('2026-09-06')),L.monthCells('2026-09',1).filter(Boolean).length].join()`), '2026-09-06,2026-09-06,30')
})

test('month cells', () => {
  const dec = L.monthCells('2026-12', 1) // 1 December 2026 is a Tuesday
  assert.equal(dec.indexOf('2026-12-01'), 1)
  assert.equal(dec.length, 32)
  assert.equal(L.monthCells('2026-12', 0).indexOf('2026-12-01'), 2)
  assert.equal(L.monthCells('2028-02', 1).filter(Boolean).length, 29)
})

const merged = (practice, days) => L.mergePractice(L.clean({ practice }), { days })


test('a day in both files counts once, and so does one listed twice', () => {
  const m = merged([{ date: '2026-12-19', done: true }, { date: '2026-12-19', done: false, note: 'a' }, { date: '2026-12-19', done: true, note: 'a' }],
    { '2026-12-19': { done: true, changedAt: '2026-12-19T08:00:00Z' } })
  assert.deepEqual(m, { '2026-12-19': { done: true, note: 'a' } })
})

test('practice.json wins for a day, and data.js fills in what it leaves out', () => {
  const day = '2026-12-19'
  const both = [{ date: day, done: true, note: 'told Claude' }]
  assert.deepEqual(merged(both, { [day]: { done: false, note: '' } })[day], { done: false, note: '' })
  assert.deepEqual(merged(both, { [day]: { done: false } })[day], { done: false, note: 'told Claude' })
  assert.deepEqual(merged(both, { [day]: { note: 'mine' } })[day], { done: true, note: 'mine' })
})

test('odd entries in practice.json are skipped', () => {
  assert.deepEqual(merged([], { nope: { done: true }, '2026-12-01': 5, '2026-12-02': { done: 'yes', note: 4 } }), { '2026-12-02': { done: false, note: '' } })
  assert.deepEqual(L.mergePractice(L.clean({}), null), {})
})

test('next check-in, ratings and clock', () => {
  const c = L.clean({ checkins: [{ date: '2026-12-30' }, { date: '2026-12-10', done: true }, { date: '2026-12-20' }] }).checkins
  assert.equal(L.nextCheckin(c).date, '2026-12-20')
  assert.equal(L.nextCheckin([]), null)
  assert.deepEqual(L.clean({ ratings: [{ date: '2026-12-01', importance: 80, confidence: 101, vividness: 11 }, { date: '2026-12-02' }] }).ratings,
    [{ date: '2026-12-01', importance: 80, confidence: null, confidenceAbout: '', vividness: null }])
  const seen = L.clean({ ratings: [{ date: '2026-12-01', confidence: 75, confidenceAbout: 'the first step', vividness: 8 }, { date: '2026-12-08', confidence: 80 }] }).ratings
  assert.deepEqual(L.ratingColumns(seen).map((c) => c.label), ['Confident', 'Vivid']) // nobody was asked how much it matters
  assert.equal(seen[0].confidenceAbout, 'the first step')
  assert.equal(L.clock(305.7), '5:05')
  assert.equal(L.clock(NaN), '0:00')
})

test('the whole plan, with the older single step still working', () => {
  const plan = (p) => L.clean({ plan: p }).plan
  assert.deepEqual(plan({ nextStep: 'a', when: 'b', obstacle: 'c', ifThen: 'd' }), { steps: [{ what: 'a', when: 'b', date: '' }], obstacles: [{ obstacle: 'c', ifThen: 'd' }] })
  assert.equal(plan({ nextStep: 'old', steps: [{ what: 'a' }, { what: 'b' }, { when: 'x' }] }).steps.length, 2)
  assert.deepEqual(plan(null), { steps: [], obstacles: [] })
  assert.equal(L.hasContent(L.clean({ plan: { steps: [{ what: 'a' }] } })), true)
})

test('a dated step is current until its day is over', () => {
  const s = [{ what: 'swim', date: '' }, { what: 'text', date: '2026-12-26' }, { what: 'buy', date: '2026-12-25' }]
  const names = (day) => { const { current, past } = L.splitSteps(s, day); return [current.map((x) => x.what).join(), past.map((x) => x.what).join()] }
  assert.deepEqual(names('2026-12-25'), ['buy,text,swim', ''])
  assert.deepEqual(names('2026-12-26'), ['text,swim', 'buy'])
  assert.deepEqual(names('2026-12-27'), ['swim', 'buy,text'])
})

test('the cue and the reminder time are kept apart', () => {
  const now = L.clean({ cue: { text: 'coffee' }, reminder: { time: '21:00', until: '2027-01-23' } })
  assert.deepEqual([now.cue, now.reminder], ['coffee', { time: '21:00', until: '2027-01-23', pretend: false }])
  assert.deepEqual(L.clean({ cue: { text: 'coffee', time: '21:00' } }).reminder, { time: '21:00', until: '', pretend: false })
  assert.doesNotMatch(here('app.js'), /cue\.text, data\.cue\.time/)
})

test('a pretend day comes only from data.js, and is a real day or nothing', () => {
  assert.equal(L.clean({ today: '2027-01-02' }).today, '2027-01-02')
  assert.equal(L.clean({ today: 'soon' }).today, '')
  assert.equal(L.clean({}).today, '')
})
