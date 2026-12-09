/* Ayla AI chat */
(function () {
  'use strict';
  const IL = window.IL, A = window.AYLA;
  const $ = (s, r = document) => r.querySelector(s);
  const log = $('#chat-log'), form = $('#chat-form'), input = $('#chat-text');
  let conv = A.conversation, busy = false;

  const scrollDown = () => { log.scrollTop = log.scrollHeight; };
  scrollDown();
  input.addEventListener('input', () => { input.style.height = 'auto'; input.style.height = Math.min(input.scrollHeight, 160) + 'px'; });
  input.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); form.requestSubmit(); } });

  function addUser(text) {
    const d = document.createElement('div'); d.className = 'msg user';
    d.innerHTML = '<div class="bubble"></div>'; d.querySelector('.bubble').textContent = text; log.appendChild(d); scrollDown();
  }
  function addTyping() {
    const d = document.createElement('div'); d.className = 'msg assistant typing';
    d.innerHTML = '<img class="msg-av" src="' + A.avatar + '" alt="" width="34" height="34"><div class="bubble"><span class="dots" aria-label="' + IL.esc(A.t.typing) + '"><i></i><i></i><i></i></span></div>';
    log.appendChild(d); scrollDown(); return d;
  }
  function addAssistant(r) {
    log.querySelectorAll('.followups').forEach(f => f.remove());
    const d = document.createElement('div'); d.className = 'msg assistant';
    const tag = r.mode === 'demo' ? '<span class="tag-space"></span>' : '<span class="tag-live">LIVE AI</span>';
    const fu = (r.followups || []).map(f => '<button type="button" class="chip-btn" data-ask="' + IL.esc(f.question) + '">' + IL.esc(f.question) + '</button>').join('');
    d.innerHTML = '<img class="msg-av" src="' + A.avatar + '" alt="Ayla" width="34" height="34"><div class="bubble"><div class="md">' + IL.md(r.reply) + '</div>' +
      '<div class="msg-foot">' + tag + '<button type="button" class="icon-btn xs" data-tts-closest aria-label="' + IL.esc(A.t.listen) + '">🔊</button>' +
      '<button type="button" class="icon-btn xs" data-copy-closest aria-label="' + IL.esc(A.t.copy) + '">⧉</button></div>' + (fu ? '<div class="followups">' + fu + '</div>' : '') + '</div>';
    log.appendChild(d); scrollDown();
  }

  async function send(text) {
    text = (text || '').trim(); if (!text || busy) return;
    busy = true; const w = $('#chat-welcome'); if (w) w.remove();
    addUser(text); input.value = ''; input.style.height = 'auto';
    const typing = addTyping(); const t0 = Date.now();
    const r = await IL.api('/api/ayla/send', { message: text, conversation_id: conv });
    await new Promise(ok => setTimeout(ok, Math.max(0, 700 - (Date.now() - t0))));
    typing.remove(); busy = false;
    if (!r.ok) {
      IL.toast(r.error, 'error');
      const d = document.createElement('div'); d.className = 'msg assistant';
      d.innerHTML = '<img class="msg-av" src="' + A.avatar + '" alt="Ayla" width="34" height="34"><div class="bubble bubble-error" role="alert"></div>';
      d.querySelector('.bubble').textContent = r.error; log.appendChild(d); scrollDown();
      if (r.conversation_id && !conv) conv = r.conversation_id;
      return;
    }
    if (!conv && r.conversation_id) {
      conv = r.conversation_id; history.replaceState(null, '', '/ayla/' + conv);
      // show the new conversation in the history list straight away
      const list = document.querySelector('.conv-list');
      if (list) {
        const empty = list.querySelector('li.muted'); if (empty) empty.remove();
        list.querySelectorAll('li.on').forEach(li => li.classList.remove('on'));
        const li = document.createElement('li'); li.className = 'on';
        const a = document.createElement('a'); a.href = '/ayla/' + conv; a.innerHTML = '💬 <span></span>';
        a.querySelector('span').textContent = text.slice(0, 60); li.appendChild(a); list.prepend(li);
      }
    }
    addAssistant(r); input.focus();
  }
  form.addEventListener('submit', e => { e.preventDefault(); send(input.value); });
  document.addEventListener('click', e => { const b = e.target.closest('[data-ask]'); if (b) send(b.dataset.ask); });
})();
