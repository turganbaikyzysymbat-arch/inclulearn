/* Quiz Generator */
(function () {
  'use strict';
  const IL = window.IL;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const wait = ms => new Promise(r => setTimeout(r, ms));

  /* ===================== QUIZ ===================== */
  const qf = $('#quiz-form');
  if (qf) {
    const T = window.QZ_T; let quiz = null;
    function qHTML(q, i) {
      const type = '<span class="pill pill-muted">' + IL.esc(T['qt_' + q.type]) + '</span>';
      let answer = '';
      if (q.type === 'mc') answer = '<label class="field"><span>' + IL.esc(T.options_hint) + '</span><textarea data-k="options" rows="3">' + IL.esc(q.options.join('\n')) + '</textarea></label>' +
        '<label class="field"><span>' + IL.esc(T.answer) + '</span><input data-k="answer" value="' + IL.esc(q.answer) + '"></label>';
      else if (q.type === 'tf') answer = '<label class="field"><span>' + IL.esc(T.answer) + '</span><select data-k="answer"><option value="true"' + (q.answer === 'true' ? ' selected' : '') + '>' + IL.esc(T.true) + '</option><option value="false"' + (q.answer === 'false' ? ' selected' : '') + '>' + IL.esc(T.false) + '</option></select></label>';
      else answer = '<label class="field"><span>' + IL.esc(T.answer) + ' — ' + IL.esc(T.accepted_hint) + '</span><input data-k="answer" value="' + IL.esc(q.answer) + '"></label>';
      return '<li class="q-edit-item" data-i="' + i + '"><div class="qe-head"><span class="q-num">' + (i + 1) + '</span>' + type +
        '<button type="button" class="btn btn-ghost btn-sm" data-del>' + IL.esc(T.delete) + '</button></div>' +
        '<label class="field"><span>' + IL.esc(T.question) + '</span><textarea data-k="q" rows="2">' + IL.esc(q.q) + '</textarea></label>' + answer +
        '<label class="field"><span>' + IL.esc(T.explanation) + '</span><textarea data-k="explanation" rows="2">' + IL.esc(q.explanation || '') + '</textarea></label></li>';
    }
    function draw() {
      $('#qz-list').innerHTML = quiz.questions.map(qHTML).join('');
      $('#qz-count-lbl').textContent = quiz.questions.length + ' ' + T.n_q;
    }
    function collect() {
      $$('.q-edit-item').forEach(li => {
        const q = quiz.questions[+li.dataset.i];
        $$('[data-k]', li).forEach(f => { if (f.dataset.k === 'options') q.options = f.value.split('\n').map(s => s.trim()).filter(Boolean); else q[f.dataset.k] = f.value.trim(); });
      });
    }
    $('#qz-list').addEventListener('click', e => { if (e.target.closest('[data-del]')) { collect(); quiz.questions.splice(+e.target.closest('li').dataset.i, 1); draw(); } });
    qf.addEventListener('submit', e => { e.preventDefault(); genQuiz(false); });
    async function genQuiz(forceDemo) {
      $('#qz-empty').hidden = true; $('#qz-result').hidden = true; $('#qz-loading').hidden = false;
      const t0 = Date.now();
      const r = await IL.api('/api/quiz/generate', { subject: $('#qz-subject').value, grade: $('#qz-grade').value, difficulty: $('#qz-diff').value,
        topic: $('#qz-topic').value, count: $('#qz-count').value, qtype: $('#qz-type').value, force_demo: forceDemo });
      await wait(Math.max(0, 900 - (Date.now() - t0)));
      $('#qz-loading').hidden = true;
      $('#qz-error').hidden = true;
      if (!r.ok) { $('#qz-empty').hidden = false; IL.showError($('#qz-error'), r, () => genQuiz(true)); return; }
      quiz = r; $('#qz-title').value = r.title;
      $('#qz-method').hidden = r.mode === 'demo'; $('#qz-method').className = 'pill pill-live'; $('#qz-method').textContent = 'LIVE AI';
      const notes = [];
      if (!r.subject_matched) notes.push(T.nomatch_subject);
      else if ($('#qz-topic').value && !r.topic_matched) notes.push(T.nomatch_topic);
      if (r.available < r.requested) notes.push(T.fewer.replace('{n}', r.available));
      $('#qz-match').hidden = !notes.length; $('#qz-match').textContent = notes.join(' ');
      draw(); $('#qz-result').hidden = false; IL.toast(IL.i18n.success, 'success', 1800);
    }
    $('#qz-save').addEventListener('click', async () => {
      collect();
      if (!quiz.questions.length) { IL.toast(T.empty, 'warning'); return; }
      const r = await IL.api('/api/quiz/save', { title: $('#qz-title').value, subject: quiz.subject, grade: quiz.grade || $('#qz-grade').value,
        topic: quiz.topic, difficulty: quiz.difficulty, questions: quiz.questions, mode: quiz.mode, demo_key: quiz.demo_key });
      if (!r.ok) { IL.toast(r.error, 'error'); return; }
      IL.toast(r.message, 'success'); setTimeout(() => { location.href = r.url; }, 600);
    });
  }

})();
