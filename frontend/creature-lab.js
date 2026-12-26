// Creature Lab (Eya Riahi, Objective 2): habitat -> 4 body parts judged by the AI -> drawing (SD 1.5 + LoRA)
const $ = s => document.querySelector(s);
const API = '/api/creature-lab';
let game = null, partIndex = 0, tried = [], chosen = [], firstTry = 0, busy = false;

async function api(path, body) {
  const r = await fetch(API + path, body === undefined ? {} :
    { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.detail || 'Something went wrong. Please try again.');
  return data;
}
function setError(msg) { $('#error').textContent = msg || ''; }
function busyText(el, text) { el.innerHTML = ''; const s = document.createElement('span'); s.className = 'busy'; s.textContent = text; el.append(s); }
function feedback(text, kind = '') { const f = $('#feedback'); f.className = 'feedback ' + kind; f.textContent = text; }
function logLine(text, kind = '') { const d = document.createElement('div'); d.className = 'feedback ' + kind; d.textContent = text; $('#log').prepend(d); return d; }

// ---------- start ----------
async function loadHabitats() {
  try {
    const list = await api('/habitats');
    const box = $('#habitats'); box.innerHTML = '';
    const random = document.createElement('button'); random.className = 'pick-card'; random.type = 'button';
    random.innerHTML = '<h3>🎲 Surprise me!</h3><p>Kidopia chooses a habitat for you.</p><small>Random</small>';
    random.onclick = () => start(null); box.append(random);
    for (const h of list) {
      const c = document.createElement('button'); c.className = 'pick-card'; c.type = 'button';
      const t = document.createElement('h3'); t.textContent = h.title; const p = document.createElement('p');
      p.textContent = 'Invent a creature that can survive here.'; c.append(t, p); c.onclick = () => start(h.key); box.append(c);
    }
  } catch (e) { setError(e.message); }
}

async function start(habitat) {
  setError('');
  try { game = await api('/start', { habitat }); } catch (e) { setError(e.message); return; }
  partIndex = 0; chosen = []; firstTry = 0;
  $('#start-view').hidden = true; $('#final').hidden = true; $('#game').hidden = false;
  $('#habitat-title').textContent = game.title; $('#log').innerHTML = '';
  showPart();
}

function renderParts() {
  const row = $('#parts'); row.innerHTML = '';
  game.parts.forEach((p, i) => {
    const s = document.createElement('span');
    s.className = 'part-pill' + (i < partIndex ? ' done' : i === partIndex ? ' current' : '');
    s.textContent = (i < partIndex ? '✅ ' : '') + p.label; row.append(s);
  });
  $('#progress').textContent = `Part ${Math.min(partIndex + 1, game.parts.length)}/${game.parts.length} · ⭐ ${firstTry}`;
}

async function showPart() {
  tried = []; renderParts();
  const part = game.parts[partIndex];
  $('#question').textContent = `Whose ${part.label.toUpperCase()} will your creature have?`;
  feedback('Choose an animal for this body part!'); $('#answer').value = ''; $('#answer').disabled = false; $('#send').disabled = false;
  busyText($('#ideas'), 'Kidopia is thinking of ideas…');
  try {
    const r = await api('/ideas', { habitat: game.habitat, part: part.key });
    const box = $('#ideas'); box.innerHTML = '';
    if (!r.ideas.length) box.textContent = 'Think of an animal you know!';
    r.ideas.forEach(a => { const b = document.createElement('button'); b.className = 'chip'; b.type = 'button'; b.textContent = a;
      b.onclick = () => { $('#answer').value = a; $('#answer').focus(); }; box.append(b); });
  } catch (e) { $('#ideas').textContent = ''; setError(e.message); }
  $('#answer').focus();
}

// ---------- the child's answer -> AI ----------
async function send() {
  const text = $('#answer').value.trim(); if (!text || busy) return;
  const part = game.parts[partIndex]; busy = true; setError(''); $('#send').disabled = true;
  busyText($('#feedback'), 'Kidopia is thinking… 🧠');
  try {
    const r = await api('/answer', { habitat: game.habitat, part: part.key, answer: text, tried });
    tried = r.tried || tried;
    if (r.animal && r.animal !== text.toLowerCase()) logLine(`🌍 I understood: ${text}${r.language ? ' (' + r.language + ')' : ''} → ${r.animal}`);
    if (r.thinking && $('#show-thinking').checked) { const d = logLine('🧠 ' + r.thinking); d.classList.add('thinking'); }
    if (r.status === 'correct') {
      if (tried.length === 0) firstTry++;
      feedback(r.message, 'good'); logLine(r.message, 'good'); chosen.push(r.choice); return nextPart();
    }
    feedback(r.message, 'retry'); logLine(r.message, 'retry');
    if (r.hint) logLine('💡 ' + r.hint + ' Try another animal!');
    if (r.solution) {
      const m = `💡 Let me help: the ${part.label} of a ${r.solution.animal}! ${r.solution.why}`;
      logLine(m, 'good'); chosen.push(r.solution); return nextPart();
    }
    $('#answer').value = '';
  } catch (e) { setError(e.message); feedback('Kidopia could not answer. Try again!', 'retry'); }
  finally { busy = false; $('#send').disabled = false; }
}
$('#send').onclick = send;
$('#answer').addEventListener('keydown', e => { if (e.key === 'Enter') send(); });

function nextPart() {
  partIndex++;
  if (partIndex < game.parts.length) { setTimeout(showPart, 900); return; }
  renderParts(); $('#game').hidden = true; $('#final').hidden = false;
  const ul = $('#summary'); ul.innerHTML = '';
  chosen.forEach(c => { const li = document.createElement('li');
    const label = game.parts.find(p => p.key === c.part)?.label || c.part;
    li.textContent = `• the ${label} of a ${c.animal}: ${c.why}`; ul.append(li); });
  $('#first-try').textContent = `🏆 Good choices at the first try: ${firstTry}/${game.parts.length}`;
  $('#creature').hidden = true; $('#scores').textContent = ''; $('#draw-status').textContent = ''; $('#draw').disabled = false;
  $('#name').focus();
}

// ---------- drawing ----------
$('#draw').onclick = async () => {
  const name = $('#name').value.trim() || 'Kidopia';
  const traits = chosen.map(c => c.drawing);
  $('#draw').disabled = true; setError('');
  busyText($('#draw-status'), `Kidopia is drawing ${name}… 🎨`);
  try {
    const r = await api('/draw', { habitat: game.habitat, name, traits });
    $('#creature').src = r.image; $('#creature').alt = name; $('#creature').hidden = false;
    $('#draw-status').textContent = `Here is ${r.name}! ✨`;
    const by = { openai: 'drawn by OpenAI', gemini: 'drawn by Gemini', colab: 'drawn by our cartoon LoRA (Colab GPU)', local: 'drawn by our cartoon LoRA' }[r.source] || '';
    $('#scores').textContent = r.scores
      ? `CLIP scores · cute ${Math.round(r.scores.cute * 100)}% · one creature ${Math.round(r.scores.one_creature * 100)}% · traits ${Math.round(r.scores.traits * 100)}% · best of ${r.drawings} drawing(s) · ${by}`
      : by;
  } catch (e) { setError(e.message); $('#draw-status').textContent = ''; }
  finally { $('#draw').disabled = false; }
};
$('#again').onclick = () => { $('#final').hidden = true; $('#start-view').hidden = false; window.scrollTo(0, 0); };

loadHabitats();
