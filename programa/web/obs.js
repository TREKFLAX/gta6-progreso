const $=i=>document.getElementById(i),N=(x,d=0)=>Number(x).toLocaleString('es-ES',{maximumFractionDigits:d,useGrouping:'always'}),dos=n=>String(n).padStart(2,'0'),reloj=s=>{s=Math.max(0,Math.floor(s));return `${Math.floor(s/3600)}:${dos(Math.floor(s/60)%60)}:${dos(s%60)}`},Q=new URLSearchParams(location.search);
let D=null,des=0;const pon=(e,t)=>{if(e.textContent!==String(t))e.textContent=t};
function tic(){if(D&&$('t'))pon($('t'),D.inicio?reloj(Date.now()/1000+des-D.inicio):'0:00:00')}
function frase(){const sin=document.body.dataset.sin,o=D.lista.filter(x=>x[0]!==sin),p=$('p'),f=(D.frase&&D.frase[0]===sin?o[Math.floor(Date.now()/20000)%(o.length||1)]:D.frase)?.[1]||'';if(p&&p.dataset.f!==f){p.dataset.f=f;p.style.opacity=0;setTimeout(()=>{p.textContent=f;p.style.opacity=1},350)}}
async function pide(){try{D=await(await fetch('/api/estado')).json();des=D.ahora-Date.now()/1000;window.pinta?.(D);frase();tic()}catch{}}
pide();setInterval(pide,3000);setInterval(tic,500);
