/* Shared map and game functions. Progress is local to this browser, not a user account. */
const $ = id => document.getElementById(id);
const LEVELS = [
 {id:"forest",topic:"Plant science",subtitle:"Forest of wonders",art:"forest.webp",color:"mint",icon:"🌱"},
 {id:"ocean",topic:"Ocean life",subtitle:"The blue kingdom",art:"ocean.webp",color:"blue",icon:"🐢"},
 {id:"garden",topic:"Pollination",subtitle:"Buzzy's blossom garden",art:"garden.webp",color:"peach",icon:"🐝"},
 {id:"moon",topic:"Space discovery",subtitle:"Beyond the stars",art:"moon.webp",color:"purple",icon:"🌙"}
];
const getMode = () => new URLSearchParams(location.search).get("mode")==="demo"?"demo":"model";
function progress(mode) {
 try {const p=JSON.parse(localStorage.getItem("wonderly.motion.v2."+mode)||"[]");return Array.isArray(p)?p.filter(x=>LEVELS.some(l=>l.id===x)):[];}catch{return [];}
}
function unlocked(id,mode) {
 const index=LEVELS.findIndex(l=>l.id===id);
 return index>=0 && (index===0||LEVELS.slice(0,index).every(l=>progress(mode).includes(l.id)));
}
function finishLevel(id,mode) {
 try{localStorage.setItem("wonderly.motion.v2."+mode,JSON.stringify([...new Set([...progress(mode),id])]));}catch{}
}
function mapLink(mode){return "motion-quest.html?mode="+encodeURIComponent(mode)}
function levelLink(id,mode){return "quest-level.html?level="+encodeURIComponent(id)+"&mode="+encodeURIComponent(mode)}
async function api(path,options={}){
 const r=await fetch("/api"+path,options);
 if(!r.ok){let body={};try{body=await r.json()}catch{}throw new Error(typeof body.detail==="string"?body.detail:"Request failed.");}
 return r.json();
}
function post(path,body){return api(path,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)})}
