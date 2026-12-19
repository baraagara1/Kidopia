let failedAttempts = 0;
let assistedCount = 0;

const explanations = {
    apple: "An apple is a round fruit that grows on trees.",
    sun: "The Sun is a star that gives Earth light and warmth.",
    butterfly: "A butterfly is an insect with large colorful wings.",
    banana: "A banana is a long, curved fruit with a peel.",
    carrot: "A carrot is a vegetable that grows underground.",
    strawberry: "A strawberry is a small fruit with seeds on its surface.",
    tree: "A tree has a trunk, branches and leaves.",
    flower: "A flower has petals and grows on a plant.",
    airplane: "An airplane has wings that help it fly.",
    star: "Stars are glowing objects in the night sky.",
    moon: "The Moon is Earth's natural satellite."
};

function revealAnswer(task) {

    $('help-panel').hidden = false;

    $('help-icon').textContent =
        icons[task.object] || '🎨';

    $('help-object').textContent =
        "This is a " + task.object;

    $('help-explanation').textContent =
        explanations[task.object] ||
        "This is the object we asked you to draw.";

    $('help-color').style.background =
        colors[task.color] || task.color;

    $('help-color-name').textContent =
        "This color is " + task.color + ".";

    $('help-panel').scrollIntoView({
        behavior: "smooth",
        block: "nearest"
    });
}
const colorRiddles = {
    red: "The color of a fire truck.",
    yellow: "The color of a ripe banana.",
    blue: "The color of the sky on a clear day.",
    green: "The color of fresh grass.",
    orange: "The color of a pumpkin.",
    pink: "The color of strawberry milk.",
    purple: "The color of an amethyst crystal.",
    gray: "The color of an elephant.",
    brown: "The color of chocolate.",
    black: "The color of the night sky without stars.",
    white: "The color of fresh snow."
};
let levels=[], level=null, index=0, taskIndex=0, stream=null, pending=false, recording=false, leaving=false, completed=false, finalFact='';
const levelId=new URLSearchParams(location.search).get('level');
const dialog=$('celebration');
$('map-link').href = mapUrl();
function setBusy(b){pending=b;$('enable').disabled=b||!!stream;$('record').disabled=b||!stream;$('stop').disabled=b||!stream;$('clip').disabled=b;document.querySelectorAll('[data-result]').forEach(x=>x.disabled=b);}
function stopCamera(){stream?.getTracks().forEach(t=>t.stop());stream=null;$('preview').srcObject=null;$('camera-placeholder').hidden=false;$('paper-guide').hidden=true;setBusy(pending);}
function say(msg,kind=''){$('feedback').textContent=msg;$('feedback').className='feedback '+kind;}
function display(){
 const m=meta[level.id],total=level.tasks.length;
 $('progress').textContent=taskIndex+' / '+total+' drawings';
 $('scene').style.filter='saturate('+ (0.30+0.70*taskIndex/total) +')';
 $('stage-text').textContent=taskIndex===total?m.after:taskIndex===0?m.before:level.tasks[taskIndex-1].reward;
 $('treasures').replaceChildren();
 level.tasks.forEach((t,i)=>{
  const item=document.createElement('div');item.className='treasure '+(i<taskIndex?'unlocked':i===taskIndex?'current':'');
  item.style.setProperty('--gem',colors[t.color]||'#bfb0dd');
  const icon=document.createElement('span');icon.textContent=i<taskIndex?m.objects[i]:'✧';
  const label=document.createElement('small');label.textContent=i<taskIndex?t.color+' '+t.object:i===taskIndex?'Draw next':'Locked';
  item.append(icon,label);$('treasures').append(item);
 });
 $('play-grid').hidden=completed;$('final-card').hidden=!completed;
 if(completed){
  $('final-story').textContent=m.after;$('fact').textContent=finalFact;const next=levels[index+1];
  $('next-link').href=next?levelUrl(next.id):mapUrl();$('next-link').textContent=next?'Next adventure →':'Back to all worlds →';return;
 }
 const t=level.tasks[taskIndex];
 $('task-title').textContent='Draw a '+t.color+' '+t.object+'!';
 $('target-icon').textContent=icons[t.object]||'🎨';
$('swatch').hidden = true;

$('color-label').textContent =
    "Color clue: " + colorRiddles[t.color];
}
function showReward(result,t,i){
 const m=meta[level.id];
 $('reward-icon').textContent=m.objects[i]||'⭐';
 $('reward-label').textContent=completed?'Adventure complete!':'Magic unlocked!';
 $('reward-title').textContent=result.reward||t.reward;
 $('reward-message').textContent=result.message||'Wonderful drawing!';
 $('reward-fact').hidden=!completed;$('reward-fact-text').textContent=finalFact;
 $('continue').textContent=completed?'See your discovery →':'Continue adventure →';
 dialog.showModal();
}
function handle(result) {

    const task = level.tasks[taskIndex];

    if (result.status !== 'correct') {

        failedAttempts++;

        const prediction = result.prediction;

        let message =
            result.message || "Let's try again!";

        if (prediction && result.status === 'retry') {

            message =
                `I think I see a ${prediction.color} ` +
                `${prediction.object}. ` +
                `This time we're looking for a ` +
                `${task.color} ${task.object}!`;
        }

        if (failedAttempts >= 3) {

            say(
                "That's okay! Let's learn the answer together.",
                "retry"
            );

            revealAnswer(task);

        } else {

            say(message, "retry");
        }

        return;
    }

    advanceChallenge(result);
}


function advanceChallenge(result, assisted = false) {

    const i = taskIndex;
    const task = level.tasks[i];

    if (assisted) {
        assistedCount++;
    }

    taskIndex++;

    failedAttempts = 0;

    $('help-panel').hidden = true;

    completed = taskIndex === level.tasks.length;

    if (completed) {

        finalFact = result.fact || level.fact;

        finish(level.id);

        stopCamera();
    }

    display();

    if (completed && assistedCount > 0) {

        $('final-story').textContent +=
            ` You completed ${assistedCount} of the ` +
            `${level.tasks.length} challenges with help.`;
    }

    say(
        result.message || "Well done!",
        "good"
    );

    showReward(result, task, i);

    if (assisted) {

        $('reward-label').textContent =
            'Discovery unlocked with help!';
    }
}


$('continue-with-help').onclick = () => {

    if (failedAttempts < 3 || completed ||
        pending || dialog.open) {
        return;
    }

    const task = level.tasks[taskIndex];

    advanceChallenge({

        message: "Wonderful learning! Let's explore something new.",

        reward: task.reward,

        fact: taskIndex === level.tasks.length - 1
            ? level.fact
            : null

    }, true);
};
$('continue').onclick=()=>dialog.close();
dialog.addEventListener('close',()=>{if(completed)$('final-card').scrollIntoView({block:'center',behavior:'smooth'});else say('Ready for your next drawing!');});
async function attempt(blob){
 if(!level||completed||pending||dialog.open||leaving)return;
 if(blob.size>15*1024*1024){say('This video is too large. Try a shorter video.','retry');return;}
 showDrawingPreview(blob);setBusy(true);say('Bibi is checking your drawing…');
 try{
  const form=new FormData();form.append('level_id',level.id);form.append('task_index',String(taskIndex));form.append('clip',blob,blob.name|| (blob.type.startsWith('video/mp4')?'drawing.mp4':'drawing.webm'));
  const res=await fetch(API+'/attempt',{method:'POST',body:form});
  const data=await res.json();if(!res.ok)throw Error(typeof data.detail==='string'?data.detail:'Could not check video.');
  if(!leaving)handle(data);
 }catch(e){say(e.message,'retry');}finally{setBusy(false);}
}
document.querySelectorAll('[data-result]').forEach(btn=>btn.onclick=()=>{
 if(mode!=='demo'||completed||dialog.open)return;
 const status=btn.dataset.result,t=level.tasks[taskIndex];
 const messages={correct:'Wonderful drawing! (Demo)',wrong_color:'Lovely '+t.object+'! Try coloring it '+t.color+'.',wrong_object:'Great color! Try drawing a '+t.object+'.',uncertain:'Hold the drawing a little closer.'};
 handle({status,message:messages[status],reward:t.reward,fact:taskIndex===level.tasks.length-1?level.fact:null});
});
$('enable').onclick=async()=>{
 setBusy(true);
 try{const next=await navigator.mediaDevices.getUserMedia({video:{width:{ideal:640},height:{ideal:480}},audio:false});if(leaving){next.getTracks().forEach(t=>t.stop());return;}stream=next;$('preview').srcObject=stream;$('camera-placeholder').hidden=true;$('paper-guide').hidden=false;say('Hold your drawing inside the guide.');}
 catch{say('Camera unavailable. Check permission or upload a video.','retry');}finally{setBusy(false);}
};
$('stop').onclick=()=>{if(!recording)stopCamera();};
$('record').onclick=()=>{
 if(!stream||recording||pending||dialog.open)return;
 if(typeof MediaRecorder==='undefined'){say('Recording is not available. Upload a video instead.','retry');return;}
 let recorder;try{const mime=['video/webm;codecs=vp8','video/webm','video/mp4'].find(m=>MediaRecorder.isTypeSupported(m));recorder=mime?new MediaRecorder(stream,{mimeType:mime}):new MediaRecorder(stream);}catch{say('Recording is not available. Upload a video instead.','retry');return;}
 const parts=[];recording=true;setBusy(true);$('record-label').hidden=false;say('Hold your drawing steady for three seconds.');
 recorder.ondataavailable=e=>{if(e.data.size)parts.push(e.data);};
 recorder.onstop=()=>{recording=false;$('record-label').hidden=true;setBusy(false);if(parts.length&&!leaving)attempt(new Blob(parts,{type:recorder.mimeType||'video/webm'}));};
 recorder.onerror=()=>{recording=false;$('record-label').hidden=true;setBusy(false);say('Recording failed. Try uploading a video.','retry');};
 try{recorder.start();setTimeout(()=>{if(recorder.state==='recording')recorder.stop();},3000);}catch{recording=false;$('record-label').hidden=true;setBusy(false);say('Recording failed. Try uploading a video.','retry');}
};
$('clip').onchange=e=>{const f=e.target.files[0];if(f)attempt(f);e.target.value='';};
window.addEventListener('pagehide',()=>{leaving=true;stopCamera();});
(async()=>{try{
 levels=await getLevels();index=levels.findIndex(x=>x.id===levelId);level=levels[index];
 if(!level||!meta[level.id]||!unlocked(levels,index))throw Error('This adventure is locked or missing. Return to the adventure map.');
 const m=meta[level.id];$('world-kicker').textContent='Level '+(index+1)+' · '+m.topic+(mode==='demo'?' · Developer demo':'');$('world-title').textContent=level.title;$('story').textContent=level.story;
 $('scene').src='wonderlab-assets/'+level.id+'.webp';$('celebrate-top').style.backgroundImage='url(wonderlab-assets/'+level.id+'.webp)';$('stage').style.setProperty('--accent',m.accent);
 $('camera-card').hidden=mode==='demo';$('demo-card').hidden=mode!=='demo';$('game').hidden=false;display();
 }catch(e){$('error').textContent=e.message;}})();
let previewUrl = null;

function showDrawingPreview(file) {

    if (previewUrl) {
        URL.revokeObjectURL(previewUrl);
    }

    previewUrl = URL.createObjectURL(file);

    const image = $('uploaded-image');
    const video = $('uploaded-video');

    video.pause();

    image.hidden = true;
    video.hidden = true;

    image.removeAttribute('src');
    video.removeAttribute('src');

    const isImage =
        file.type.startsWith('image/') ||
        /\.(jpg|jpeg|png|webp|bmp)$/i.test(file.name || '');

    if (isImage) {

        image.src = previewUrl;
        image.hidden = false;

    } else {

        video.src = previewUrl;
        video.hidden = false;

    }

    $('drawing-preview').hidden = false;
}

window.addEventListener('pagehide', () => {

    if (previewUrl) {
        URL.revokeObjectURL(previewUrl);
    }

});