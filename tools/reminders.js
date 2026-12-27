// Adds or removes reminders in the Mac's Reminders app. Run by reminders.py with:
//   osascript -l JavaScript reminders.js job.json
// It only touches its own list and the reminders whose ids are in the job. It never lists or reads any others.
// A second argument, "pretend", uses a stand-in instead of the real app, for testing.

function work(app, job) {
  const result = { added: [], removed: [], missing: [], account: '', listId: job.listId || '', error: '' }
  try {
    for (const id of job.remove || []) {
      const old = app.reminders.byId(id)
      if (old.exists()) {
        app.delete(old)
        result.removed.push(id)
      } else {
        result.missing.push(id) // already deleted by the person
      }
    }
    let list = job.listId ? app.lists.byId(job.listId) : null
    if (list && !list.exists()) list = null
    if ((job.add || []).length) {
      if (!list) {
        list = app.List({ name: job.listName })
        app.lists.push(list)
        result.listId = list.id()
      }
      for (const item of job.add) {
        const when = new Date(item.y, item.mo - 1, item.d, item.h, item.mi, 0)
        const reminder = app.Reminder({ name: item.title, body: item.note, dueDate: when, remindMeDate: when })
        list.reminders.push(reminder)
        result.added.push({ key: item.key, id: reminder.id() })
      }
    }
    if (list) {
      if (job.removeEmptyList && list.reminders.length === 0) {
        app.delete(list)
        result.listId = ''
      } else {
        try { result.account = list.container().name() } catch (e) { result.account = '' }
      }
    } else {
      result.listId = ''
    }
  } catch (e) {
    result.error = String((e && e.errorNumber) || '') + ' ' + String((e && e.message) || e)
  }
  return result
}

// A stand-in with the few parts of the Reminders app that work() uses.
function pretendApp(store) {
  const wrap = (kind, rec) => ({
    rec, kind,
    id: () => rec.id,
    exists: () => store[kind].indexOf(rec) >= 0,
    container: () => ({ name: () => 'iCloud' }),
    reminders: {
      push: (r) => { r.rec.id = 'pretend-' + (++store.n); r.rec.list = rec.id; store.reminders.push(r.rec) },
      get length() { return store.reminders.filter((r) => r.list === rec.id).length },
    },
  })
  const find = (kind) => ({
    byId: (id) => wrap(kind, store[kind].find((x) => x.id === id) || {}),
    push: (x) => { x.rec.id = 'pretend-list-' + (++store.n); store[kind].push(x.rec) },
  })
  return {
    lists: find('lists'), reminders: find('reminders'),
    List: (p) => wrap('lists', Object.assign({}, p)),
    Reminder: (p) => wrap('reminders', { title: p.name, note: p.body, due: local(p.dueDate), alert: local(p.remindMeDate) }),
    delete: (x) => store[x.kind].splice(store[x.kind].indexOf(x.rec), 1),
  }
}

function local(d) {
  const two = (n) => String(n).padStart(2, '0')
  return d.getFullYear() + '-' + two(d.getMonth() + 1) + '-' + two(d.getDate()) + 'T' + two(d.getHours()) + ':' + two(d.getMinutes())
}

function run(argv) {
  ObjC.import('Foundation')
  const text = $.NSString.stringWithContentsOfFileEncodingError($(argv[0]), $.NSUTF8StringEncoding, null)
  const job = JSON.parse(ObjC.unwrap(text))
  if (argv[1] === 'pretend') {
    const store = Object.assign({ n: 0, lists: [], reminders: [] }, job.store)
    const result = work(pretendApp(store), job)
    return JSON.stringify(Object.assign(result, { store }))
  }
  return JSON.stringify(work(Application('Reminders'), job))
}
