// review-save.js: the review-page skill's save queue. serve.py serves it at /review-save.js.
//
//   load it with a script tag whose src is "/review-save.js" (or inline this file), then:
//   const saver = ReviewSaver({ onSaved: (id, entry) => { ... } });
//   saver.save(id, { pick: 'f' });   // returns at once; move to the next item now
//
// Every pick reaches the server, however fast the reviewer goes:
// - Saves go out one at a time, in order. Fields queued for an item that is not yet
//   sent are merged, so the latest value per field wins and nothing is dropped.
// - A failed save is retried with backoff until it succeeds (and at once when the
//   browser comes back online). The queue is kept in localStorage, so a reload or a
//   closed tab re-sends what had not been confirmed.
// - Until the server confirms an item, every element with data-review-id="<id>" carries
//   data-save="pending" (or "failed" after a failed try); default styles mark it.
//   An element with id="review-save-status" shows the number of unsaved items.
// - Leaving the page with unsaved items asks for confirmation.
//
// Options: url (default '/api/answer'), onSaved(id, entry) called with the server's
// copy once an item has no newer change queued, onChange(saver) after any state change.
// Keep this file free of a closing script tag so it can be inlined.
(function () {
  const CSS = `
[data-save="pending"] { box-shadow: inset 3px 0 0 #d9a400; }
[data-save="failed"] { box-shadow: inset 3px 0 0 #c0262d; }
[data-save="pending"]::after { content: " · saving"; color: #8a5a00; font-size: 11px; }
[data-save="failed"]::after { content: " · not saved, retrying"; color: #c0262d; font-size: 11px; }
#review-save-status { font-size: 12.5px; color: #6b6a66; font-variant-numeric: tabular-nums; }
#review-save-status.pending { color: #8a5a00; }
#review-save-status.failed { color: #c0262d; font-weight: 600; }`;

  window.ReviewSaver = function (opts = {}) {
    const url = opts.url || '/api/answer';
    const storeKey = 'review-save-queue:' + location.pathname;
    const queue = new Map();   // id -> fields not yet confirmed (insertion order = send order)
    const failed = new Set();  // ids whose last try failed
    let inFlight = null, timer = null, delay = 1000;

    if (!document.getElementById('review-save-css')) {
      const s = document.createElement('style');
      s.id = 'review-save-css';
      s.textContent = CSS;
      document.head.prepend(s);  // first, so the page's own styles override it
    }

    try { for (const [id, f] of JSON.parse(localStorage.getItem(storeKey) || '[]')) queue.set(id, f); } catch {}

    function persist() {
      try { queue.size ? localStorage.setItem(storeKey, JSON.stringify([...queue])) : localStorage.removeItem(storeKey); } catch {}
    }

    function status(id) {
      if (failed.has(id)) return 'failed';
      if (queue.has(id) || inFlight?.id === id) return 'pending';
      return null;
    }

    function mark() {
      document.querySelectorAll('[data-review-id]').forEach(el => {
        const st = status(el.dataset.reviewId);
        if (st) el.dataset.save = st; else delete el.dataset.save;
      });
      const box = document.getElementById('review-save-status');
      if (box) {
        const n = api.pendingCount();
        box.className = failed.size ? 'failed' : n ? 'pending' : '';
        box.textContent = failed.size ? `${n} unsaved (retrying)` : n ? `${n} saving…` : 'all saved';
      }
      opts.onChange?.(api);
    }

    async function pump() {
      if (inFlight || !queue.size) return;
      const [id, fields] = queue.entries().next().value;
      queue.delete(id);
      inFlight = { id, fields };
      let entry = null;
      try {
        const res = await fetch(url, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ ...fields, id }) });
        if (!res.ok) throw new Error('HTTP ' + res.status);
        entry = await res.json();
      } catch (e) {
        // Put the fields back at the front; anything queued for it since is newer and wins.
        const rest = [...queue];
        queue.clear();
        queue.set(id, { ...fields, ...(rest.find(([k]) => k === id)?.[1] || {}) });
        for (const [k, v] of rest) if (k !== id) queue.set(k, v);
        failed.add(id);
        inFlight = null;
        persist(); mark();
        clearTimeout(timer);
        timer = setTimeout(pump, delay);
        delay = Math.min(delay * 2, 15000);
        return;
      }
      inFlight = null;
      failed.delete(id);
      delay = 1000;
      persist();
      if (!queue.has(id)) opts.onSaved?.(id, entry);
      mark();
      pump();
    }

    const api = {
      save(id, fields) {
        id = String(id);
        queue.set(id, { ...(queue.get(id) || {}), ...fields });
        persist(); mark(); pump();
      },
      status,
      pendingCount: () => new Set([...queue.keys(), ...(inFlight ? [inFlight.id] : [])]).size,
      failedCount: () => failed.size,
      queued: id => ({ ...(inFlight?.id === id ? inFlight.fields : {}), ...(queue.get(id) || {}) }),
      mark,  // call after redrawing elements that carry data-review-id
      retry() { clearTimeout(timer); delay = 1000; pump(); },
    };

    addEventListener('beforeunload', e => { if (api.pendingCount()) { e.preventDefault(); e.returnValue = ''; } });
    addEventListener('online', () => api.retry());
    if (queue.size) setTimeout(pump, 0);  // re-send what a previous visit left unconfirmed
    setTimeout(mark, 0);
    return api;
  };
})();
