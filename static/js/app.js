/* IncluLearn AI 5.0 — shared UI behaviour (no external libraries) */
(function () {
  'use strict';
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const IL = window.IL || {};

  /* ---------------- toasts ---------------- */
  IL.toast = function (msg, type = 'success', ms = 4200) {
    const box = $('#toasts'); if (!box || !msg) return;
    const el = document.createElement('div');
    el.className = 'toast toast-' + type;
    el.setAttribute('role', type === 'error' ? 'alert' : 'status');
    const icons = { success: '✓', error: '!', warning: '!', info: 'i' };
    el.innerHTML = '<span class="t-ic" aria-hidden="true"></span><span class="t-msg"></span><button type="button" class="t-x" aria-label="' + (IL.i18n.close || 'Close') + '">×</button>';
    el.querySelector('.t-ic').textContent = icons[type] || 'i';
    el.querySelector('.t-msg').textContent = msg;
    el.querySelector('.t-x').onclick = () => el.remove();
    box.appendChild(el);
    setTimeout(() => { el.classList.add('out'); setTimeout(() => el.remove(), 400); }, ms);
  };
  const flash = $('#flash-data');
  if (flash) { try { JSON.parse(flash.textContent).forEach(([cat, msg]) => IL.toast(msg, cat === 'message' ? 'info' : cat)); } catch (e) {} }

  /* ---------------- fetch helper (CSRF header) ---------------- */
  IL.api = async function (url, body, opts = {}) {
    const init = { method: opts.method || 'POST', headers: { 'X-CSRFToken': IL.csrf }, credentials: 'same-origin' };
    if (body instanceof FormData) init.body = body;
    else if (body !== undefined) { init.headers['Content-Type'] = 'application/json'; init.body = JSON.stringify(body); }
    let res, data;
    try { res = await fetch(url, init); } catch (e) { return { ok: false, error: IL.i18n.network }; }
    try { data = await res.json(); } catch (e) { data = { ok: false, error: IL.i18n.error }; }
    if (!res.ok && data.ok === undefined) data.ok = false;
    return data;
  };
  /* Error banner. After a LIVE AI failure, offer the clearly labelled demo instead. */
  IL.showError = function (box, r, demoFn) {
    IL.toast(r.error, 'error');
    if (!box) return;
    box.hidden = false; box.innerHTML = '';
    const span = document.createElement('span'); span.textContent = r.error; box.appendChild(span);
    if (r.live_error && demoFn) {
      const b = document.createElement('button'); b.type = 'button'; b.className = 'btn btn-soft btn-sm';
      b.textContent = IL.i18n.use_demo; b.onclick = () => { box.hidden = true; demoFn(); }; box.appendChild(b);
    }
  };
  IL.esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  /* Minimal, safe markdown: escape first, then **bold**, `code`, headings, lists, ==mark== */
  IL.md = function (src) {
    const lines = IL.esc(src).split('\n'); let out = '', list = null;
    const inline = s => s.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>').replace(/\*(.+?)\*/g, '<em>$1</em>')
      .replace(/`(.+?)`/g, '<code>$1</code>').replace(/==(.+?)==/g, '<mark>$1</mark>');
    const close = () => { if (list) { out += '</' + list + '>'; list = null; } };
    lines.forEach(l => {
      let m;
      if ((m = l.match(/^###\s+(.*)/))) { close(); out += '<h4>' + inline(m[1]) + '</h4>'; }
      else if ((m = l.match(/^\s*[-•]\s+(.*)/))) { if (list !== 'ul') { close(); out += '<ul>'; list = 'ul'; } out += '<li>' + inline(m[1]) + '</li>'; }
      else if ((m = l.match(/^\s*\d+[.)]\s+(.*)/))) { if (list !== 'ol') { close(); out += '<ol>'; list = 'ol'; } out += '<li>' + inline(m[1]) + '</li>'; }
      else if (l.trim() === '') { close(); }
      else { close(); out += '<p>' + inline(l) + '</p>'; }
    });
    close(); return out;
  };
  $$('[data-md]').forEach(el => { el.innerHTML = IL.md(el.textContent); });

  /* ---------------- sidebar (mobile) ---------------- */
  const sb = $('#sidebar'), toggle = $('[data-sidebar-toggle]');
  if (toggle && sb) {
    toggle.addEventListener('click', () => { const open = !document.body.classList.contains('sb-open'); document.body.classList.toggle('sb-open', open); toggle.setAttribute('aria-expanded', open); });
    $$('[data-sidebar-close]').forEach(e => e.addEventListener('click', () => { document.body.classList.remove('sb-open'); toggle.setAttribute('aria-expanded', 'false'); }));
  }

  /* ---------------- modals (<dialog>) ---------------- */
  $$('[data-open-modal]').forEach(b => b.addEventListener('click', () => { const d = document.getElementById(b.dataset.openModal); if (d && d.showModal) d.showModal(); }));
  document.addEventListener('click', e => { const c = e.target.closest('[data-close-modal]'); if (c) { const d = c.closest('dialog'); if (d) d.close(); } });
  $$('dialog.modal').forEach(d => d.addEventListener('click', e => { if (e.target === d) d.close(); }));

  /* ---------------- confirm forms ---------------- */
  document.addEventListener('submit', e => { const f = e.target; if (f.dataset && f.dataset.confirm && !confirm(f.dataset.confirm)) e.preventDefault(); }, true);
  $$('[data-autosubmit]').forEach(s => s.addEventListener('change', () => s.form && s.form.submit()));

  /* ---------------- language menu: close on outside click ---------------- */
  document.addEventListener('click', e => { $$('details.lang-menu[open]').forEach(d => { if (!d.contains(e.target)) d.removeAttribute('open'); }); });

  /* ---------------- copy ---------------- */
  IL.copy = async function (text) {
    try { await navigator.clipboard.writeText(text); }
    catch (e) { const ta = document.createElement('textarea'); ta.value = text; document.body.appendChild(ta); ta.select(); document.execCommand('copy'); ta.remove(); }
    IL.toast(IL.i18n.copied, 'success', 2200);
  };
  document.addEventListener('click', e => {
    const b = e.target.closest('[data-copy-target]'); if (b) { const el = document.getElementById(b.dataset.copyTarget); if (el) IL.copy(el.innerText.trim()); }
    const c = e.target.closest('[data-copy-closest]'); if (c) { const md = c.closest('.bubble').querySelector('.md'); if (md) IL.copy(md.innerText.trim()); }
  });

  /* ---------------- demo account quick fill ---------------- */
  $$('[data-fill-email]').forEach(b => b.addEventListener('click', () => {
    const em = $('#email'), pw = $('#password'); if (!em) return;
    em.value = b.dataset.fillEmail; pw.value = b.dataset.fillPassword; $$('.demo-acc').forEach(x => x.classList.remove('on')); b.classList.add('on');
    em.form.querySelector('button[type=submit]').focus();
  }));

  /* ---------------- dropzone file name ---------------- */
  $$('[data-dropzone]').forEach(z => {
    const input = z.querySelector('input[type=file]'), name = z.querySelector('[data-file-name]');
    ['dragenter', 'dragover'].forEach(ev => z.addEventListener(ev, e => { e.preventDefault(); z.classList.add('drag'); }));
    ['dragleave', 'drop'].forEach(ev => z.addEventListener(ev, e => { e.preventDefault(); z.classList.remove('drag'); }));
    z.addEventListener('drop', e => { if (e.dataTransfer.files.length) { input.files = e.dataTransfer.files; input.dispatchEvent(new Event('change', { bubbles: true })); } });
    input.addEventListener('change', () => { if (input.files[0] && name) { name.textContent = input.files[0].name; z.classList.add('has-file'); } });
  });

  /* ---------------- text-to-speech ---------------- */
  const voiceLang = { kk: 'kk-KZ', ru: 'ru-RU', en: 'en-US' };
  IL.speak = function (text) {
    if (!('speechSynthesis' in window)) { IL.toast(IL.i18n.tts_unavailable, 'warning'); return; }
    speechSynthesis.cancel();
    const clean = String(text).replace(/==/g, '').replace(/^#+\s*/gm, '').replace(/[│┌└─┐┘☐•⏸■□→►↓↑]/g, ' ').replace(/[ \t]{2,}/g, ' ').slice(0, 6000);
    const cyr = (clean.match(/[А-Яа-яЁёӘәҒғҚқҢңӨөҰұҮүҺһІі]/g) || []).length, lat = (clean.match(/[A-Za-z]/g) || []).length;
    const kk = (clean.match(/[ӘәҒғҚқҢңӨөҰұҮүҺһІі]/g) || []).length;
    const lang = lat > cyr ? 'en-US' : (kk > 3 ? 'kk-KZ' : (cyr ? 'ru-RU' : voiceLang[IL.lang]));
    const u = new SpeechSynthesisUtterance(clean); u.lang = lang; u.rate = 0.92;
    const voices = speechSynthesis.getVoices();
    let v = voices.find(v => v.lang && v.lang.toLowerCase().startsWith(lang.slice(0, 2)));
    if (!v && lang === 'kk-KZ') {
      // many computers have no Kazakh voice: use a Russian voice (closest pronunciation of Cyrillic) and say so
      v = voices.find(v => v.lang && v.lang.toLowerCase().startsWith('ru'));
      if (voices.length && !IL._kkWarned) { IL.toast(IL.i18n.no_kk_voice, 'info', 6000); IL._kkWarned = true; }
      if (v) u.lang = v.lang;
    }
    if (v) u.voice = v;
    speechSynthesis.speak(u);
  };
  if ('speechSynthesis' in window) { speechSynthesis.getVoices(); speechSynthesis.onvoiceschanged = () => speechSynthesis.getVoices(); }
  IL.stopSpeak = () => { if ('speechSynthesis' in window) speechSynthesis.cancel(); };
  document.addEventListener('click', e => {
    const t = e.target.closest('[data-tts-target]'); if (t) { const el = document.getElementById(t.dataset.ttsTarget); if (el) IL.speak(el.innerText); }
    const tt = e.target.closest('[data-tts-text]'); if (tt) IL.speak(tt.dataset.ttsText);
    const tc = e.target.closest('[data-tts-closest]'); if (tc) { const md = tc.closest('.bubble').querySelector('.md'); if (md) IL.speak(md.innerText); }
    if (e.target.closest('[data-tts-stop]')) IL.stopSpeak();
    if (e.target.closest('[data-tts-page]')) { const m = $('#main'); if (m) IL.speak(m.innerText); }
    const fm = e.target.closest('[data-focus-mode]'); if (fm) { const el = document.getElementById(fm.dataset.focusMode); if (el) { el.classList.toggle('focus-reading'); fm.classList.toggle('on'); } }
  });

  /* ---------------- accessibility settings ---------------- */
  const KEY = 'il-a11y';
  const load = () => { try { return JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) { return {}; } };
  const save = s => { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch (e) {} };
  function apply(s) {
    const h = document.documentElement;
    h.style.setProperty('--fs-scale', s.fs || 1);
    ['hc', 'rm', 'dys', 'ls'].forEach(k => h.classList.toggle(k, !!s[k]));
    $$('[data-a11y]').forEach(i => { i.checked = !!s[i.dataset.a11y]; });
    $$('#fs-out, [data-fs-out]').forEach(o => { o.textContent = Math.round((s.fs || 1) * 100) + '%'; });
  }
  let st = load(); apply(st);
  $$('[data-a11y]').forEach(i => i.addEventListener('change', () => { st[i.dataset.a11y] = i.checked; save(st); apply(st); }));
  $$('[data-fs]').forEach(b => b.addEventListener('click', () => { const v = Math.min(1.5, Math.max(0.85, (st.fs || 1) + 0.1 * Number(b.dataset.fs))); st.fs = Math.round(v * 100) / 100; save(st); apply(st); }));
  $$('[data-a11y-reset]').forEach(b => b.addEventListener('click', () => { st = {}; save(st); apply(st); }));
  const panel = $('#a11y-panel');
  const openPanel = () => { if (!panel) return; panel.hidden = false; panel.querySelector('button, input').focus(); };
  const closePanel = () => { if (panel) panel.hidden = true; };
  $$('[data-a11y-open]').forEach(b => b.addEventListener('click', () => panel.hidden ? openPanel() : closePanel()));
  $$('[data-a11y-close]').forEach(b => b.addEventListener('click', closePanel));
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape') { closePanel(); document.body.classList.remove('sb-open'); IL.stopSpeak(); }
    if (e.altKey && (e.key === 'a' || e.key === 'A')) { e.preventDefault(); panel && panel.hidden ? openPanel() : closePanel(); }
  });

  /* ---------------- assignment form: kind + class → student list ---------------- */
  const an = $('#assign-new');
  if (an) {
    const members = JSON.parse(($('#members-data') || {}).textContent || '[]');
    const cls = $('#an-class'), stu = $('#an-student');
    const fill = () => { const keep = stu.options[0].outerHTML; stu.innerHTML = keep; members.filter(m => String(m.class_id) === cls.value).forEach(m => { const o = document.createElement('option'); o.value = m.id; o.textContent = m.name; stu.appendChild(o); }); };
    const kind = () => { const k = (an.querySelector('input[name=kind]:checked') || {}).value; $$('[data-kind-field]', an).forEach(f => { const on = f.dataset.kindField === k; f.hidden = !on; f.querySelector('select').disabled = !on; }); };
    cls.addEventListener('change', fill); $$('input[name=kind]', an).forEach(r => r.addEventListener('change', kind)); fill(); kind();
  }

  /* ---------------- quiz-taking progress ---------------- */
  const qt = $('#quiz-take');
  if (qt) {
    const total = $$('fieldset.take-q', qt).length;
    const upd = () => { const done = $$('fieldset.take-q', qt).filter(f => { const r = f.querySelector('input[type=radio]:checked'); const tx = f.querySelector('input:not([type=radio])'); return r || (tx && tx.value.trim()); }).length; $('#qp-text').textContent = done + ' / ' + total; $('#qp-bar').style.setProperty('--w', (done * 100 / total) + '%'); };
    qt.addEventListener('input', upd); qt.addEventListener('change', upd);
  }

  /* AI connection test (settings page) */
  const aiTest = $('[data-ai-test]');
  if (aiTest) aiTest.addEventListener('click', async () => {
    const out = $('#ai-test-out'); out.className = 'extract-status busy'; out.innerHTML = '<span class="spinner"></span> ' + IL.esc(IL.i18n.loading);
    const r = await IL.api(aiTest.dataset.aiTest, {});
    if (r.ok) { out.className = 'extract-status ok'; out.textContent = '✓ ' + r.provider + ' · ' + r.model + ' · ' + r.ms + ' ms · "' + r.reply + '"'; }
    else { out.className = 'extract-status err'; out.textContent = r.error; }
  });

  window.IL = IL;
})();
