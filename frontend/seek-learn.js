// Seek & Learn (Eya Riahi, Objective 1): mission -> photo -> vision models -> AI judge -> explanation + hint
const $ = s => document.querySelector(s);
const API = '/api/seek-learn';
let lesson = null, index = 0, score = 0, tried = [], chosen = null, busy = false;

async function api(path, options = {}) {
  const r = await fetch(API + path, options);
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.detail || 'Something went wrong. Please try again.');
  return data;
}
function setError(msg) { $('#error').textContent = msg || ''; }
function feedback(text, kind = '') {
  const f = $('#feedback'); f.className = 'feedback ' + kind; f.textContent = text;
}
function waiting(text) {
  const f = $('#feedback'); f.className = 'feedback'; f.innerHTML = '';
  const s = document.createElement('span'); s.className = 'busy'; s.textContent = text; f.append(s);
}

// ---------- lessons ----------
async function loadLessons() {
  try {
    const list = await api('/lessons');
    const box = $('#lessons'); box.innerHTML = '';
    for (const L of list) {
      const card = document.createElement('button'); card.className = 'pick-card'; card.type = 'button';
      const h = document.createElement('h3'); h.textContent = L.title;
      const p = document.createElement('p'); p.textContent = L.intro;
      const s = document.createElement('small'); s.textContent = `${L.missions} missions${L.experiment ? ' · 🥣 experiment' : ''}`;
      card.append(h, p, s); card.onclick = () => startLesson(L.key); box.append(card);
    }
  } catch (e) { setError(e.message); }
}

async function startLesson(key) {
  setError('');
  try { lesson = await api('/lessons/' + key); } catch (e) { setError(e.message); return; }
  index = 0; score = 0;
  $('#lessons-view').hidden = true; $('#final').hidden = true; $('#game').hidden = false;
  $('#lesson-title').textContent = lesson.title; $('#lesson-intro').textContent = lesson.intro;
  showMission();
}

function showMission() {
  tried = []; chosen = null;
  const m = lesson.missions[index];
  $('#progress').textContent = `Mission ${index + 1}/${lesson.missions.length} · ⭐ ${score}`;
  $('#mission').textContent = m.text;
  feedback('Find an object and take a photo!');
  $('#hint').hidden = true; $('#experiment').hidden = true; $('#next').hidden = true;
  $('#photo').value = ''; $('#photo').disabled = false;
  $('#photo-box').innerHTML = '<span>No photo yet</span>'; $('#seen').textContent = ''; $('#choices').innerHTML = '';
}

// ---------- photo -> objects ----------
function drawBoxes(img, result) {
  const c = document.createElement('canvas');
  const scale = Math.min(1, 900 / img.width);
  c.width = img.width * scale; c.height = img.height * scale;
  const ctx = c.getContext('2d'); ctx.drawImage(img, 0, 0, c.width, c.height);
  const k = c.width / result.width;
  result.objects.forEach((o, i) => {
    if (!o.box) return;                                  // the online model did not give a position
    const [x1, y1, x2, y2] = o.box.map(v => v * k);
    ctx.lineWidth = 4; ctx.strokeStyle = '#ffd84d'; ctx.strokeRect(x1, y1, x2 - x1, y2 - y1);
    const label = result.objects.length > 1 ? `${i + 1}` : o.label;
    ctx.font = 'bold 20px Trebuchet MS'; const w = ctx.measureText(label).width + 14;
    ctx.fillStyle = '#ffd84d'; ctx.fillRect(x1, y1, w, 28); ctx.fillStyle = '#32244b'; ctx.fillText(label, x1 + 7, y1 + 21);
  });
  $('#photo-box').innerHTML = ''; $('#photo-box').append(c);
}

function materialText(o) {
  if (o.material === 'food') return 'food';
  if (o.material === 'unsure') return 'material not sure';
  return `${o.material} ${Math.round(o.material_conf * 100)}%`;
}

$('#photo').addEventListener('change', async e => {
  const file = e.target.files[0]; if (!file || busy) return;
  setError(''); busy = true; $('#photo').disabled = true; $('#choices').innerHTML = ''; $('#seen').textContent = '';
  $('#hint').hidden = true;
  waiting('Kidopia is looking at your photo… 👀');
  const img = new Image(); img.src = URL.createObjectURL(file);
  const preview = new Image(); preview.src = img.src; preview.style.cssText = 'width:100%;display:block;opacity:.75';
  $('#photo-box').innerHTML = ''; $('#photo-box').append(preview);   // show the photo at once
  try {
    const form = new FormData(); form.append('photo', file);
    const result = await api('/analyze', { method: 'POST', body: form });
    await img.decode().catch(() => {});
    drawBoxes(img, result);
    if (result.status === 'face') { feedback(result.message, 'retry'); return; }
    if (!result.objects.length) { feedback("🤔 I can't see an object. Try again, closer and with more light!", 'retry'); return; }
    if (result.objects.length === 1) { await judge(result.objects[0]); return; }
    feedback('I can see several things! Which one are you showing me? 👇');
    result.objects.forEach((o, i) => {
      const b = document.createElement('button'); b.className = 'chip'; b.type = 'button';
      b.textContent = `${i + 1}. ${o.label} (${materialText(o)})`;
      b.onclick = () => { if (!busy) { busy = true; judge(o).finally(() => { busy = false; }); } };
      $('#choices').append(b);
    });
  } catch (err) { setError(err.message); feedback('Try another photo!', 'retry'); }
  finally { busy = false; if ($('#next').hidden) $('#photo').disabled = false; $('#photo').value = ''; }
});

// ---------- AI judge ----------
async function judge(o) {
  chosen = o; $('#choices').innerHTML = '';
  $('#seen').textContent = `🔎 I see: ${o.label} (${materialText(o)})`;
  waiting('Kidopia is thinking… 🧠');
  try {
    const r = await api('/judge', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ lesson: lesson.key, mission: index, label: o.label,
                             material: ['unsure', 'food'].includes(o.material) ? null : o.material, tried }) });
    tried = r.tried;
    if (r.status === 'correct') {
      score++; $('#progress').textContent = `Mission ${index + 1}/${lesson.missions.length} · ⭐ ${score}`;
      feedback('🎉 ' + r.message, 'good');
      if (r.experiment) { $('#experiment').hidden = false; } else { finishMission(); }
      return;
    }
    feedback((r.status === 'wrong' ? '❌ ' : '🤔 ') + r.message, 'retry');
    if (r.hint) { $('#hint-text').textContent = r.hint; $('#hint').hidden = false; }
    if (r.last_try) { $('#hint-text').textContent = 'No problem! ' + (r.hint || ''); finishMission(); }
  } catch (err) { setError(err.message); feedback('Kidopia could not answer. Try again!', 'retry'); }
}

function finishMission() {
  $('#photo').disabled = true; $('#next').hidden = false;
  $('#next').textContent = index + 1 < lesson.missions.length ? 'Next mission →' : 'See what we learned →';
}

document.querySelectorAll('[data-floated]').forEach(b => b.addEventListener('click', async () => {
  if (!chosen || busy) return; busy = true;
  waiting('Kidopia is looking at your experiment… 🔬');
  try {
    const r = await api('/experiment', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ lesson: lesson.key, mission: index, label: chosen.label,
                             material: ['unsure', 'food'].includes(chosen.material) ? null : chosen.material,
                             floated: b.dataset.floated === 'true' }) });
    feedback(r.message, 'good');
  } catch (err) { setError(err.message); }
  finally { busy = false; $('#experiment').hidden = true; finishMission(); }
}));
$('#skip-exp').onclick = () => { $('#experiment').hidden = true; finishMission(); };

$('#next').onclick = () => {
  index++;
  if (index < lesson.missions.length) { showMission(); return; }
  $('#game').hidden = true; $('#final').hidden = false;
  $('#score').textContent = `Missions completed: ${score}/${lesson.missions.length}`;
  $('#conclusion').textContent = lesson.conclusion;
};
$('#other').onclick = () => { $('#final').hidden = true; $('#lessons-view').hidden = false; window.scrollTo(0, 0); };

loadLessons();
