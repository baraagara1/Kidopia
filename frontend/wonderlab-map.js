$('camera-mode').classList.toggle('active',mode==='camera');
$('demo-mode').classList.toggle('active',mode==='demo');
$('camera-mode').onclick=()=>location.href='wonderlab.html?mode=camera';
$('demo-mode').onclick=()=>location.href='wonderlab.html?mode=demo';
$('demo-note').hidden=mode!=='demo';
(async()=>{
 try{
  const levels=await getLevels();
  $('map-progress').textContent=levels.filter(l=>progress().includes(l.id)).length+' of '+levels.length+' magical worlds restored';
  for(let i=0;i<levels.length;i++){
   const l=levels[i],m=meta[l.id],open=unlocked(levels,i),done=progress().includes(l.id);
   if(!m)continue;
   const el=document.createElement('article');el.className='world-card '+(!open?'locked':'');
   el.style.setProperty('--accent',m.accent);
   const img=document.createElement('img');img.src='wonderlab-assets/'+l.id+'.webp';img.alt=l.title;
   const body=document.createElement('div');body.className='world-body';
   const line=document.createElement('div');line.className='world-meta';line.textContent='Level '+(i+1)+' · '+m.topic;
   const h=document.createElement('h3');h.textContent=l.title;
   const p=document.createElement('p');p.textContent=l.story;
   const a=document.createElement(open?'a':'span');a.className='world-button';a.textContent=done?'Play again ↻':open?'Start drawing →':'🔒 Finish the previous world';
   if(open)a.href=levelUrl(l.id);
   body.append(line,h,p,a);el.append(img,body);$('worlds').append(el);
  }
 }catch(e){$('map-error').textContent=e.message;}
})();
