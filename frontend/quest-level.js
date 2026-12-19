const mode=getMode(), id=new URLSearchParams(location.search).get("level");
const level=LEVELS.find(l=>l.id===id);
let session=null, stream=null, recording=false, pending=false, leaving=false, discoveries=[];
const celebration=$("task-celebration");
$("map-back").href=$("return-map").href=mapLink(mode);
function stopCamera(){
 stream?.getTracks().forEach(t=>t.stop());stream=null;
 $("preview").srcObject=null;$("camera-placeholder").hidden=false;
 $("capture").disabled=true;$("enable-camera").disabled=false;
}
function setBusy(value){pending=value;document.querySelectorAll("[data-action]").forEach(b=>b.disabled=value);$("capture").disabled=value||!stream;$("clip").disabled=value;$("enable-camera").disabled=value||!!stream;$("stop-camera").disabled=value;}
function revealDiscovery(step,s){
 const discovery={icon:step.reward_icon||"⭐",title:step.reward_title||"Wonderful discovery!",story:step.reward_story||s.message||"You did it!"};
 discoveries.push(discovery);
 $("celebration-icon").textContent=discovery.icon;
 $("celebration-label").textContent=s.complete?"Level complete!":"Discovery unlocked!";
 $("celebration-title").textContent=discovery.title;
 $("celebration-story").textContent=discovery.story;
 $("celebration-feedback").textContent=s.message||"";
 $("celebration-fact").hidden=!s.complete;
 $("celebration-fact-text").textContent=s.fact||"";
 $("celebration-progress").textContent=discoveries.map(d=>d.icon).join("  ")+"  ·  "+s.step_index+" of "+s.total_steps+" discoveries";
 $("continue-story").textContent=s.complete?"See your reward →":"Continue adventure →";
 celebration.showModal();
}
function updateCollection(total){
 $("story-collection").replaceChildren();
 for(let i=0;i<total;i++){
  const item=document.createElement("div");item.className="discovery-chip"+(discoveries[i]?" found":"");
  const icon=document.createElement("span");icon.textContent=discoveries[i]?.icon||"🔒";
  const label=document.createElement("span");label.textContent=discoveries[i]?.title||"Hidden discovery";
  item.append(icon,label);$("story-collection").append(item);
 }
}
$("continue-story").onclick=()=>celebration.close();
celebration.addEventListener("close",()=>{
 if(session?.complete) $("reward").scrollIntoView({block:"center",behavior:"smooth"});
 else $("play-area").scrollIntoView({block:"start",behavior:"smooth"});
});
function display(s){
 session=s;
 updateCollection(s.total_steps);
 $("mission-title").textContent=s.title;
 $("progress-label").textContent=s.step_index+" of "+s.total_steps+" tasks completed";
 $("steps").replaceChildren();
 for(let j=0;j<s.total_steps;j++){
  const el=document.createElement("div");el.className="step"+(j<s.step_index?" done":j===s.step_index?" current":"");
  const mark=document.createElement("span");mark.textContent=j<s.step_index?"✓":String(j+1);
  const label=document.createElement("span");label.textContent=j<s.step_index?"Done":j===s.step_index?"Your task":"Next task";el.append(mark,label);$("steps").append(el);
 }
 $("play-area").hidden=s.complete;$("reward").hidden=!s.complete;
 if(s.complete){
  stopCamera();finishLevel(id,mode);$("fact").textContent=s.fact;$("reward-message").textContent=s.message||"Wonderful job, explorer!";
  const next=LEVELS[LEVELS.findIndex(l=>l.id===id)+1];
  $("next-level").href=next?levelLink(next.id,mode):mapLink(mode);
  $("next-level").textContent=next?"Explore the next level":"See all your wonders";
  
 }else{
  $("action-name").textContent=s.step.action_name;$("prompt").textContent=s.step.prompt;
  $("action-demo").textContent=s.step.action==="clapping"?"👏":s.step.action==="squatting"?"🧎":s.step.action==="jumping_jacks"?"🙆":"✨";
 }
 if(s.message){
  $("feedback").textContent=s.message;
  $("feedback").className="feedback "+((s.status==="correct"||s.status==="complete")?"good":s.status==="retry"?"retry":"");
  $("feedback-source").textContent=mode==="demo"?"Simulated model result":s.feedback_source==="qwen"?"Qwen feedback":"Built-in encouragement";
 }
}
let attemptPreviewUrl = null;

function showAttemptPreview(blob) {

    const video = $("attempt-preview");

    video.onerror = null;
    video.pause();

    if (attemptPreviewUrl) {
        URL.revokeObjectURL(attemptPreviewUrl);
    }

    const originalUrl = URL.createObjectURL(blob);

    attemptPreviewUrl = originalUrl;

    $("attempt-preview-section").hidden = false;

    // If the original video cannot be played,
    // convert only its preview to WebM.

    video.onerror = async () => {

        if (attemptPreviewUrl !== originalUrl) return;

        video.onerror = null;

        console.log("Converting video preview to WebM...");

        try {

            const form = new FormData();

            form.append(
                "clip",
                blob,
                blob.name || "attempt.webm"
            );

            const response = await fetch("/api/video-preview", {
                method: "POST",
                body: form
            });

            if (!response.ok) {
                throw new Error("Preview conversion failed");
            }

            const convertedVideo = await response.blob();

            // Ignore an old conversion if another video was uploaded.
            if (attemptPreviewUrl !== originalUrl) return;

            URL.revokeObjectURL(originalUrl);

            attemptPreviewUrl =
                URL.createObjectURL(convertedVideo);

            video.src = attemptPreviewUrl;

            video.load();

            console.log("Compatible video preview loaded!");

        } catch (error) {

            console.error(error);

        }
    };

    // Always try playing the original video first.

    video.src = originalUrl;
    video.load();
}
async function attempt(action,blob){

    if(!session||pending||session.complete||leaving||celebration.open)return;

    if(blob){
        showAttemptPreview(blob);
    }

    const previous=session.step;
 setBusy(true);$("feedback").textContent="Checking your move…";$("feedback").className="feedback";
 try{
  let s;
  if(blob){
   const form=new FormData();form.append("clip",blob,blob.name||"attempt.webm");
   s=await api("/sessions/"+session.session_id+"/attempt",{method:"POST",body:form});
  }else s=await post("/sessions/"+session.session_id+"/demo",{action});
  if(!leaving){
   if(s.status==="correct"||s.status==="complete"){
    display(s);
    revealDiscovery(previous,s);
    updateCollection(s.total_steps);
   }else display(s);
  }
 }catch(e){$("feedback").textContent=e.message;$("feedback").className="feedback retry";}
 finally{setBusy(false);}
}
async function start(){
 try{
  if(!level||!unlocked(id,mode))throw new Error("Finish the previous level first. Go back to the adventure map.");
  const missions=await api("/missions"),m=missions.find(x=>x.id===id);
  if(!m)throw new Error("Level not found. Install the updated missions.py and restart FastAPI.");
  const n=LEVELS.findIndex(l=>l.id===id)+1, art="quest-assets/"+level.art;
  $("level-banner").classList.add(level.color);$("level-banner-art").style.backgroundImage="url("+art+")";
  $("reward-art").style.backgroundImage="url("+art+")";
  $("celebration-art").style.backgroundImage="url("+art+")";
  $("guide").src=art;$("guide").alt=level.subtitle;
  $("level-kicker").textContent="Level "+n+" · "+level.subtitle;
  $("story").textContent=m.story;$("topic").textContent=level.icon+" "+level.topic;
  $("fact-heading").textContent=level.topic+" · Did you know?";
  $("mode-tag").textContent=mode==="demo"?"Developer demo":"Camera play";
  $("demo-controls").hidden=mode!=="demo";$("camera-controls").hidden=mode!=="model";
  const s=await post("/sessions",{mission_id:id,mode});
  $("game").hidden=false;display(s);
 }catch(e){$("load-error").textContent=e.message;}
}
document.querySelectorAll("[data-action]").forEach(b=>b.onclick=()=>attempt(b.dataset.action));
$("enable-camera").onclick=async()=>{
 try{
  const newStream=await navigator.mediaDevices.getUserMedia({video:{width:{ideal:640},height:{ideal:480}},audio:false});
  if(leaving){newStream.getTracks().forEach(t=>t.stop());return;}
  stream=newStream;$("preview").srcObject=stream;$("camera-placeholder").hidden=true;$("enable-camera").disabled=true;$("capture").disabled=false;
 }catch{$("feedback").textContent="Camera unavailable. Check permissions or upload a clip.";}
};
$("stop-camera").onclick=()=>{if(!recording)stopCamera()};
$("capture").onclick=()=>{
 if(!stream||recording||pending)return;
 if(typeof MediaRecorder==="undefined"){$("feedback").textContent="Recording is unsupported. Upload a clip instead.";return;}
 let recorder;
 try{const mime=["video/webm;codecs=vp8","video/webm","video/mp4"].find(x=>MediaRecorder.isTypeSupported(x));recorder=mime?new MediaRecorder(stream,{mimeType:mime}):new MediaRecorder(stream);}
 catch{$("feedback").textContent="Recording failed. Upload a clip instead.";return;}
 recording=true;setBusy(true);
 const chunks=[];
 recorder.ondataavailable=e=>{if(e.data.size)chunks.push(e.data)};
 recorder.onstop=()=>{recording=false;setBusy(false);if(chunks.length&&!leaving)attempt(null,new Blob(chunks,{type:recorder.mimeType||"video/webm"}));};
 recorder.onerror=()=>{recording=false;setBusy(false);$("feedback").textContent="Recording failed. Please try again.";};
 $("feedback").textContent="Perform the action now!";
 recorder.start();setTimeout(()=>{if(recorder.state==="recording")recorder.stop()},3000);
};
$("clip").onchange = function(e) {

    const file = e.target.files[0];

    if (file) {
        attempt(null, file);
    }

    e.target.value = "";
};
window.addEventListener("pagehide",()=>{leaving=true;stopCamera()});
start();
