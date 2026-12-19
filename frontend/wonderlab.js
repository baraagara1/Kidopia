const $ = id => document.getElementById(id);
const API = '/api/wonderlab';
const mode = new URLSearchParams(location.search).get('mode') === 'demo' ? 'demo' : 'camera';
const meta = {
 rainbow:{topic:'Light & colors',guide:'Bibi',accent:'#8150c8',objects:['🔴','🟡','🔵'],before:'The rainbow machine needs three energy crystals.',after:'The rainbow machine is glowing!'},
 kitchen:{topic:'Fruits & vegetables',guide:'Bunny',accent:'#d96d88',objects:['🍌','🥕','🍓'],before:'The picnic basket is empty!',after:'Bunny’s magical picnic is ready!'},
 forest:{topic:'Nature & biodiversity',guide:'Foxy',accent:'#399b75',objects:['🌳','🌸','🦋'],before:'The forest is waiting for your creations.',after:'The forest is full of life!'},
 space:{topic:'Space & flight',guide:'Wondi',accent:'#497dc9',objects:['✈️','⭐','🌙'],before:'The rocket needs its flight essentials.',after:'All systems ready! Your rocket can launch!'}
};
const icons = {apple:'🍎',sun:'☀️',butterfly:'🦋',banana:'🍌',carrot:'🥕',strawberry:'🍓',tree:'🌳',flower:'🌸',airplane:'✈️',star:'⭐',moon:'🌙'};
const colors={red:'#e74656',yellow:'#f4cf43',blue:'#3d80e4',orange:'#ff922e',green:'#46ab69',pink:'#eca0c1',purple:'#9868d6',gray:'#a0a2ad'};
const progressKey='wonderly.lab.finished.'+mode;
const mapUrl=()=> 'wonderlab.html?mode='+mode;
const levelUrl=id=>'wonderlab-level.html?level='+encodeURIComponent(id)+'&mode='+mode;
function progress(){try{const p=JSON.parse(localStorage.getItem(progressKey)||'[]');return Array.isArray(p)?p:[];}catch{return [];}}
function finish(id){try{localStorage.setItem(progressKey,JSON.stringify([...new Set([...progress(),id])]));}catch{}}
function unlocked(levels,i){return i===0||levels.slice(0,i).every(x=>progress().includes(x.id));}
async function getLevels(){const r=await fetch(API+'/levels');if(!r.ok)throw Error('WonderLab API unavailable. Check FastAPI and refresh.');return await r.json();}
