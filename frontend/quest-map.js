let mode=getMode(), missions=[];
function render(){
 const done=progress(mode);
 $("map-progress").textContent=done.length+" of "+LEVELS.length+" wonders discovered";
 $("map-meter").style.width=(done.length/LEVELS.length*100)+"%";
 document.querySelectorAll("[data-mode]").forEach(b=>{b.classList.toggle("selected",b.dataset.mode===mode);b.setAttribute("aria-pressed",String(b.dataset.mode===mode))});
 $("mode-note").textContent=mode==="demo"?"Developer demo: simulated predictions. Demo rewards are saved separately.":"Use your camera or upload a short video to complete missions.";
 $("levels").replaceChildren();
 LEVELS.forEach((l,i)=>{
  const m=missions.find(x=>x.id===l.id);if(!m)return;
  const open=unlocked(l.id,mode), complete=done.includes(l.id);
  const a=document.createElement("article");a.className="level-card "+l.color+(open?"":" locked");
  const img=document.createElement("img");img.src="quest-assets/"+l.art;img.alt=l.subtitle;img.className="level-image";
  const body=document.createElement("div");body.className="level-content";
  const top=document.createElement("div");top.className="level-meta";
  const number=document.createElement("span");number.textContent="LEVEL "+(i+1);top.append(number);
  const badge=document.createElement("span");badge.className="level-state";badge.textContent=complete?"⭐ Discovered":open?"✓ Ready":"🔒 Locked";top.append(badge);
  const h=document.createElement("h3");h.textContent=m.title;
  const sub=document.createElement("p");sub.textContent=l.subtitle+" · "+l.topic;
  const story=document.createElement("p");story.className="level-story";story.textContent=m.story;
  const action=document.createElement(open?"a":"button");action.className="level-button";action.textContent=complete?"Play again":open?"Start level":"Complete previous level";
  if(open)action.href=levelLink(l.id,mode);else action.disabled=true;
  body.append(top,h,sub,story,action);a.append(img,body);$("levels").append(a);
 });
}
document.querySelectorAll("[data-mode]").forEach(b=>b.onclick=()=>{mode=b.dataset.mode;history.replaceState(null,"",mapLink(mode));render()});
api("/missions").then(data=>{missions=data;if(!LEVELS.every(l=>missions.some(m=>m.id===l.id)))throw new Error("Update backend/app/missions.py and restart FastAPI.");render()}).catch(e=>{$("map-error").textContent=e.message});
