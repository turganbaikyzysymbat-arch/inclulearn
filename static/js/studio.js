/* AI Adaptation Studio */
(function () {
  'use strict';
  const IL = window.IL, T = window.STUDIO_T, OPT = window.STUDIO_OPT;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const data = JSON.parse($('#studio-data').textContent);
  const examples = Object.fromEntries(data.examples.map(e => [e.id, e]));
  const S = { exampleId: null, sourceMaterialId: null, result: null, generated: '', edited: null, savedId: null, editing: false, diffMode: 'orig' };

  const text = $('#src-text'), banner = $('#source-banner');
  const fields = { title: $('#m-title'), subject: $('#m-subject'), grade: $('#m-grade'), topic: $('#m-topic'), objective: $('#m-objective') };

  /* ---------- tabs ---------- */
  function showTab(name) {
    $$('[data-src-tab]').forEach(b => { const on = b.dataset.srcTab === name; b.classList.toggle('on', on); b.setAttribute('aria-selected', on); });
    $$('.src-panel').forEach(p => { p.hidden = p.id !== 'tab-' + name; });
  }
  $$('[data-src-tab]').forEach(b => b.addEventListener('click', () => showTab(b.dataset.srcTab)));
  $('[role=tablist]').addEventListener('keydown', e => {
    if (!['ArrowRight', 'ArrowLeft'].includes(e.key)) return;
    const tabs = $$('[data-src-tab]'); const i = tabs.indexOf(document.activeElement); if (i < 0) return;
    const n = tabs[(i + (e.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length]; n.focus(); n.click();
  });

  /* ---------- word counter + banner ---------- */
  const countWords = s => (s.trim().match(/\S+/g) || []).length;
  function updateCount() {
    $('#src-count').textContent = countWords(text.value) + ' ' + T.words + ' · ' + text.value.length + ' ' + T.chars;
  }
  text.addEventListener('input', updateCount);
  function setBanner(kind, html) { banner.hidden = !html; banner.className = 'source-banner sb-' + kind; banner.innerHTML = html; }
  $('#clear-text').addEventListener('click', () => { text.value = ''; S.exampleId = null; S.sourceMaterialId = null; setBanner('', ''); markGallery(); markRecommended([]); updateCount(); text.focus(); });

  function confirmReplace() { return !text.value.trim() || confirm(T.replace_text_q); }

  /* ---------- gallery ---------- */
  function markGallery() { $$('.ex-card').forEach(c => c.classList.toggle('on', c.dataset.example === S.exampleId)); }
  function markRecommended(list) {
    $$('.support-card').forEach(c => { c.querySelector('.sc-rec').hidden = !list.includes(c.dataset.opt); });
    $('#use-recommended').hidden = !list.length; S.recommended = list;
  }
  function loadExample(id, silent) {
    const e = examples[id]; if (!e) return;
    if (!silent && text.value.trim() && text.value.trim() !== e.original.trim() && !confirmReplace()) return;
    S.exampleId = id; S.sourceMaterialId = null;
    text.value = e.original; fields.title.value = e.topic; fields.subject.value = e.subject; fields.grade.value = String(e.grade);
    fields.topic.value = e.topic; fields.objective.value = e.objective;
    setBanner('demo', '<b>' + IL.esc(T.example_selected) + ':</b> ' + IL.esc(e.subject + ' · ' + e.topic) + (data.isDemo ? '' : ' — ' + IL.esc(T.example_live_note)));
    markGallery(); markRecommended(e.recommended); updateCount(); showTab('text');
    if (!silent) IL.toast(T.example_loaded, 'info', 2500);
  }
  $$('.ex-card').forEach(c => c.addEventListener('click', () => loadExample(c.dataset.example)));
  $('#use-recommended').addEventListener('click', () => { $$('.support-card input').forEach(i => { i.checked = (S.recommended || []).includes(i.value); }); updateSupports(); });

  /* ---------- my materials ---------- */
  $$('[data-load-material]').forEach(b => b.addEventListener('click', async () => {
    if (!confirmReplace()) return;
    const r = await IL.api('/api/materials/' + b.dataset.loadMaterial + '/text', undefined, { method: 'GET' });
    if (!r.ok) { IL.toast(r.error, 'error'); return; }
    const m = r.material; S.exampleId = null; S.sourceMaterialId = m.id;
    text.value = m.text; fields.title.value = m.title; fields.subject.value = m.subject; fields.grade.value = String(m.grade || ''); fields.topic.value = m.topic;
    setBanner('info', '<b>' + IL.esc(T.material_loaded) + ':</b> ' + IL.esc(m.title)); markGallery(); markRecommended([]); updateCount(); showTab('text');
  }));

  /* ---------- upload + local extraction ---------- */
  const fileIn = $('#studio-file'), status = $('#extract-status');
  fileIn.addEventListener('change', async () => {
    const f = fileIn.files[0]; if (!f) return;
    status.className = 'extract-status busy'; status.innerHTML = '<span class="spinner"></span> ' + IL.esc(T.extracting) + ' <b>' + IL.esc(f.name) + '</b>…';
    const fd = new FormData(); fd.append('file', f); fd.append('keep', $('#keep-upload').checked ? '1' : '0');
    const r = await IL.api('/api/extract', fd);
    if (!r.ok) { status.className = 'extract-status err'; status.textContent = r.error; IL.toast(r.error, 'error'); return; }
    status.className = 'extract-status ok';
    status.textContent = T.extracted + ': ' + r.info.words + ' ' + T.words + (r.info.pages ? ' · ' + r.info.pages + ' p.' : '');
    if (text.value.trim() && !confirmReplace()) return;
    S.exampleId = null; S.sourceMaterialId = r.material_id;
    text.value = r.text; if (!fields.title.value) fields.title.value = r.name.replace(/\.[^.]+$/, '');
    setBanner('info', '<b>' + IL.esc(T.from_upload) + ':</b> ' + IL.esc(r.name) + ' — ' + IL.esc(T.review));
    markGallery(); markRecommended([]); updateCount(); showTab('text'); text.focus();
    IL.toast(T.extracted + ' (' + r.info.words + ' ' + T.words + ')', 'success');
  });

  /* ---------- support cards ---------- */
  function supports() { return $$('.support-card input:checked').map(i => i.value); }
  function updateSupports() {
    const n = supports().length; $('#sel-count').textContent = n + ' ' + T.selected;
    $$('.support-card').forEach(c => c.classList.toggle('on', c.querySelector('input').checked));
  }
  $$('.support-card input').forEach(i => i.addEventListener('change', updateSupports));
  $('#clear-supports').addEventListener('click', () => { $$('.support-card input').forEach(i => { i.checked = false; }); updateSupports(); });

  /* ---------- adapt ---------- */
  const btn = $('#adapt-btn'), loading = $('#studio-loading'), err = $('#studio-error'), result = $('#result');
  btn.addEventListener('click', () => run(false));
  async function run(forceDemo) {
    err.hidden = true;
    if (!text.value.trim()) { showTab('text'); text.focus(); IL.toast(T.need_text, 'warning'); text.setAttribute('aria-invalid', 'true'); return; }
    text.removeAttribute('aria-invalid');
    if (!supports().length) { IL.toast(T.need_support, 'warning'); $('.support-card input').focus(); return; }
    btn.disabled = true; result.hidden = true; loading.hidden = false; loading.scrollIntoView({ behavior: 'smooth', block: 'center' });
    const lis = $$('.loading-steps li', loading); lis.forEach(l => l.classList.remove('done'));
    lis.forEach((l, i) => setTimeout(() => l.classList.add('done'), 350 * (i + 1)));
    const started = Date.now();
    const payload = { text: text.value, supports: supports(), example_id: S.exampleId, force_demo: forceDemo,
      title: fields.title.value, subject: fields.subject.value, grade: fields.grade.value, topic: fields.topic.value, objective: fields.objective.value };
    const r = await IL.api('/api/adapt', payload);
    await new Promise(ok => setTimeout(ok, Math.max(0, 1200 - (Date.now() - started))));
    loading.hidden = true; btn.disabled = false;
    if (!r.ok) { IL.showError(err, r, () => run(true)); return; }
    S.result = r; S.generated = r.text; S.edited = null; S.savedId = null; S.payload = payload;
    render(r); IL.toast(T.adapted_ok, 'success');
  }

  /* ---------- rendering ---------- */
  const mark = s => IL.esc(s).replace(/==(.+?)==/g, '<mark>$1</mark>');
  const chips = opts => opts.map(o => '<span class="opt-chip o-' + o + '">' + IL.esc(OPT[o] || o) + '</span>').join('');
  function sectionHTML(s) {
    let body = '';
    switch (s.kind) {
      case 'text': case 'callout':
        body = s.body.split('\n').filter(Boolean).map(p => '<p>' + mark(p) + '</p>').join(''); break;
      case 'pre': body = '<pre class="visual">' + mark(s.body) + '</pre>'; break;
      case 'list': body = '<ul>' + s.body.map(x => '<li>' + mark(x) + '</li>').join('') + '</ul>'; break;
      case 'steps': body = '<ol class="steps">' + s.body.map(x => '<li>' + mark(x) + '</li>').join('') + '</ol>'; break;
      case 'checklist': body = '<ul class="checklist">' + s.body.map((x, i) => '<li><label><input type="checkbox"> ' + mark(x) + '</label></li>').join('') + '</ul>'; break;
      case 'chunks': body = s.body.map((c, i) => '<div class="chunk"><span class="chunk-n">' + IL.esc(T.part) + ' ' + (i + 1) + '</span><p>' + mark(c.text) +
        '</p><p class="pause">⏸ <b>' + IL.esc(T.pause_check) + ':</b> ' + IL.esc(c.check) + '</p></div>').join(''); break;
      case 'glossary':
        body = '<div class="table-wrap"><table class="table glossary"><thead><tr><th>EN</th><th>KK</th><th>RU</th><th>' + IL.esc(T.definition) + '</th></tr></thead><tbody>' +
          s.body.rows.map(r => '<tr><td><b>' + IL.esc(r[0]) + '</b></td><td lang="kk">' + IL.esc(r[1]) + '</td><td lang="ru">' + IL.esc(r[2]) + '</td><td>' + IL.esc(r[3]) + '</td></tr>').join('') + '</tbody></table></div>' +
          (s.body.summary_kk ? '<p class="summary" lang="kk"><b>' + IL.esc(T.kk_summary) + ':</b> ' + IL.esc(s.body.summary_kk) + '</p>' : '') +
          (s.body.summary_ru ? '<p class="summary" lang="ru"><b>' + IL.esc(T.ru_summary) + ':</b> ' + IL.esc(s.body.summary_ru) + '</p>' : ''); break;
      case 'audio':
        body = '<div class="audio-box"><button type="button" class="btn btn-soft btn-sm" data-tts-text="' + IL.esc(s.body) + '">▶ ' + IL.esc(T.listen) + '</button><p>' + IL.esc(s.body) + '</p></div>'; break;
    }
    return '<section class="ad-sec k-' + s.key + '"><header><h4>' + IL.esc(s.title) + '</h4><div class="opt-chips">' + chips(s.options) + '</div></header>' + body + '</section>';
  }
  function render(r) {
    $('#orig-view').innerHTML = r.original.split(/\n+/).map(p => '<p>' + IL.esc(p) + '</p>').join('');
    $('#adapt-view').innerHTML = '<h3 class="ad-title">' + IL.esc(r.title) + '</h3>' + r.sections.map(sectionHTML).join('');
    $('#method-line').innerHTML = r.mode === 'demo' ? '' : '<span class="pill pill-live">LIVE AI</span> ' + IL.esc(T.method_live_ai);
    const b = r.stats.before, a = r.stats.after;
    const cell = (lbl, x, y, better) => '<div class="ss"><small>' + IL.esc(lbl) + '</small><b>' + x + ' → ' + y + '</b>' + (better ? '<span class="ss-good">✓</span>' : '') + '</div>';
    $('#stat-strip').innerHTML = cell(T.words_lbl, b.words, a.words, a.words < b.words) + cell(T.avg_sentence, b.avg_sentence, a.avg_sentence, a.avg_sentence < b.avg_sentence) +
      cell(T.reading_time, b.minutes + ' ' + T.min, a.minutes + ' ' + T.min, false) + '<div class="ss"><small>' + IL.esc(T.selected) + '</small><b>' + r.applied.length + '</b></div>';
    $('#ex-changed').innerHTML = r.changes.map(c => '<li>' + IL.esc(c) + '</li>').join('');
    $('#ex-why').innerHTML = r.why.map(c => '<li>' + IL.esc(c) + '</li>').join('');
    $('#ex-explanation').textContent = r.explanation || '';
    $('#ex-applied').innerHTML = r.applied.length ? chips(r.applied) : '<span class="muted">' + IL.esc(T.applied_none) + '</span>';
    $('#ex-notes').innerHTML = (r.notes || []).map(n => '<p class="note">' + IL.esc(n) + '</p>').join('');
    $('#saved-chip').hidden = true; setEditing(false); $('#diff-view').hidden = true; $('[data-act=compare]').setAttribute('aria-pressed', 'false');
    $('#cmp-view').hidden = false; result.hidden = false; result.focus({ preventScroll: true }); result.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
  const current = () => (S.edited != null ? S.edited : S.generated);

  /* ---------- edit ---------- */
  function setEditing(on) {
    S.editing = on; $('#edit-wrap').hidden = !on; $('#adapt-view').hidden = on;
    $('[data-act=edit]').setAttribute('aria-pressed', on ? 'true' : 'false');
    if (on) { $('#adapt-edit').value = current(); $('#adapt-edit').focus(); }
  }
  function commitEdit() {
    const v = $('#adapt-edit').value;
    if (v.trim() !== S.generated.trim()) { S.edited = v; $('#adapt-view').innerHTML = '<div class="edited-view">' + v.split(/\n/).map(l => l.startsWith('## ') ? '<h4>' + IL.esc(l.slice(3)) + '</h4>' : (l.trim() ? '<p>' + IL.esc(l) + '</p>' : '')).join('') + '</div>'; }
    $('#saved-chip').hidden = true; setEditing(false);
  }

  /* ---------- word diff ---------- */
  function diff(a, b) {
    const A = a.split(/\s+/).filter(Boolean), B = b.split(/\s+/).filter(Boolean);
    if (A.length * B.length > 2.5e6) return '<p>' + IL.esc(b) + '</p>';
    const n = A.length, m = B.length, dp = Array.from({ length: n + 1 }, () => new Uint16Array(m + 1));
    for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--) dp[i][j] = A[i] === B[j] ? dp[i + 1][j + 1] + 1 : Math.max(dp[i + 1][j], dp[i][j + 1]);
    let i = 0, j = 0, out = [];
    while (i < n && j < m) {
      if (A[i] === B[j]) { out.push(IL.esc(A[i])); i++; j++; }
      else if (dp[i + 1][j] >= dp[i][j + 1]) { out.push('<del>' + IL.esc(A[i]) + '</del>'); i++; }
      else { out.push('<ins>' + IL.esc(B[j]) + '</ins>'); j++; }
    }
    while (i < n) out.push('<del>' + IL.esc(A[i++]) + '</del>');
    while (j < m) out.push('<ins>' + IL.esc(B[j++]) + '</ins>');
    return out.join(' ').replace(/<\/del> <del>/g, ' ').replace(/<\/ins> <ins>/g, ' ');
  }
  function showDiff() {
    const body = $('#diff-body');
    if (S.diffMode === 'edit') body.innerHTML = S.edited == null ? '<p class="muted">' + IL.esc(T.no_edit_yet) + '</p>' : diff(S.generated, S.edited);
    else body.innerHTML = diff(S.result.original, current().replace(/==/g, ''));
    $$('[data-diff]').forEach(b => b.classList.toggle('on', b.dataset.diff === S.diffMode));
  }
  $$('[data-diff]').forEach(b => b.addEventListener('click', () => { S.diffMode = b.dataset.diff; showDiff(); }));

  /* ---------- save / assign ---------- */
  async function save(silent) {
    if (S.editing) commitEdit();
    const r = await IL.api('/api/studio/save', { material_id: S.savedId, title: fields.title.value || S.result.title, subject: fields.subject.value,
      grade: fields.grade.value, topic: fields.topic.value, objective: fields.objective.value, original: S.result.original,
      adapted: current().replace(/==/g, ''), supports: S.result.applied, mode: S.result.mode, method: S.edited != null ? 'edited' : S.result.method });
    if (!r.ok) { IL.toast(r.error, 'error'); return null; }
    S.savedId = r.material_id; $('#saved-chip').hidden = false;
    if (!silent) IL.toast(r.message, 'success');
    return r;
  }
  const modal = $('#assign-modal'), classSel = $('#as-class'), stuSel = $('#as-student');
  function fillStudents() {
    if (!stuSel) return; stuSel.innerHTML = '';
    const list = data.members.filter(m => String(m.class_id) === classSel.value);
    if (!list.length) { const o = document.createElement('option'); o.value = ''; o.textContent = T.no_students_in_class; stuSel.appendChild(o); }
    list.forEach(m => { const o = document.createElement('option'); o.value = m.id; o.textContent = m.name; stuSel.appendChild(o); });
  }
  function openAssign(individual) {
    S.assignIndividual = individual; $('#as-title').textContent = individual ? T.assign_student : T.assign_class;
    if (classSel) { $('#as-student-wrap').hidden = !individual; fillStudents(); $('#as-title-in').value = fields.title.value || S.result.title; }
    modal.showModal();
  }
  if (classSel) classSel.addEventListener('change', fillStudents);
  $('#assign-form').addEventListener('submit', async e => {
    e.preventDefault(); if (!classSel) return;
    if (S.assignIndividual && !stuSel.value) { IL.toast(T.choose_student, 'warning'); return; }
    const saved = S.savedId ? { ok: true } : await save(true); if (!saved) return;
    const r = await IL.api('/api/studio/assign', { material_id: S.savedId, class_id: classSel.value, student_id: S.assignIndividual ? stuSel.value : null,
      title: $('#as-title-in').value, due_date: $('#as-due').value, instructions: $('#as-instr').value });
    if (!r.ok) { IL.toast(r.error, 'error'); return; }
    modal.close(); IL.toast(r.message, 'success', 6000);
  });

  /* ---------- toolbar ---------- */
  $('.result-tools').addEventListener('click', async e => {
    const b = e.target.closest('[data-act]'); if (!b || !S.result) return;
    const act = b.dataset.act, plain = () => current().replace(/==/g, '');
    if (act === 'preview') { $('#pv-body').innerHTML = S.edited != null ? IL.md(S.edited.replace(/^## /gm, '### ')) : $('#adapt-view').innerHTML; $('#preview-modal').showModal(); }
    if (act === 'edit') { S.editing ? commitEdit() : setEditing(true); }
    if (act === 'copy') IL.copy(plain());
    if (act === 'txt') { const blob = new Blob([plain()], { type: 'text/plain;charset=utf-8' }); const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = (fields.title.value || 'adapted-material').replace(/[^\w\-а-яА-ЯәғқңөұүһіӘҒҚҢӨҰҮҺІ ]+/g, '') + '.txt'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); }
    if (act === 'pdf') { const f = $('#pdf-form'); f.title.value = fields.title.value || S.result.title; f.text.value = plain(); f.subtitle.value = [fields.subject.value, fields.grade.value].filter(Boolean).join(' · ') + ' · IncluLearn AI'; f.submit(); }
    if (act === 'compare') { const on = $('#diff-view').hidden; $('#diff-view').hidden = !on; b.setAttribute('aria-pressed', on); if (on) { showDiff(); $('#diff-view').scrollIntoView({ behavior: 'smooth', block: 'nearest' }); } }
    if (act === 'listen') IL.speak(plain());
    if (act === 'save') await save(false);
    if (act === 'assign-student') openAssign(true);
    if (act === 'assign-class') openAssign(false);
  });
  $('[data-act=edit-done]').addEventListener('click', commitEdit);

  /* ---------- preload ---------- */
  updateSupports(); updateCount();
  if (data.preload) {
    const m = data.preload; S.sourceMaterialId = m.material_id;
    text.value = m.text; fields.title.value = m.title; fields.subject.value = m.subject; fields.grade.value = String(m.grade || ''); fields.topic.value = m.topic; fields.objective.value = m.objective;
    setBanner('info', '<b>' + IL.esc(T.material_loaded) + ':</b> ' + IL.esc(m.title)); updateCount();
  } else if (data.preloadExample) { loadExample(data.preloadExample, true); }
})();
