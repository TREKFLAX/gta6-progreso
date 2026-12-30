import {ICONOS} from './iconos.js';
export const S={d:null,des:0};
export const N=(x,d=0)=>Number(x).toLocaleString('es-ES',{maximumFractionDigits:d,minimumFractionDigits:d,useGrouping:'always'});
export const dur=s=>{const m=Math.floor(s/60);return m>=60?`${Math.floor(m/60)} h${m%60?` ${m%60} min`:''}`:`${m} min`};
export const hor=t=>new Date(t*1000).toLocaleTimeString('es-ES',{hour:'2-digit',minute:'2-digit'});
export const dia=(t,o={day:'numeric',month:'long'})=>new Date(t*1000).toLocaleDateString('es-ES',o);
export const ahora=()=>Date.now()/1000+S.des;
const dos=n=>String(n).padStart(2,'0');
export const reloj=s=>{s=Math.max(0,Math.floor(s));return `${Math.floor(s/3600)}:${dos(Math.floor(s/60)%60)}:${dos(s%60)}`};
export function h(t,p,...hijos){ // h('p.clase',{...},hijos)
  const[n,...c]=t.split('.'),e=document.createElement(n);if(c.length)e.className=c.join(' ');
  for(const[k,v]of Object.entries(p||{})){if(v==null||v===false)continue;if(k.startsWith('on'))e[k]=v;else if(k==='style')e.style.cssText=v;else if(['value','checked','disabled','htmlFor','className'].includes(k))e[k]=v;else e.setAttribute(k,v===true?'':v)}
  e.append(...hijos.flat(3).filter(x=>x!=null&&x!==false));return e;
}
export function ico(n){const s=document.createElementNS('http://www.w3.org/2000/svg','svg');s.setAttribute('viewBox','0 0 24 24');s.setAttribute('class','i');s.setAttribute('aria-hidden','true');s.innerHTML=ICONOS[n]||'';return s}
const MARCAS={};
export async function cargaMarcas(){await Promise.all(['kick','twitch','youtube','instagram','tiktok','discord','obsstudio'].map(async n=>{try{MARCAS[n]=(await(await fetch(`/marcas/${n}.svg`)).text()).match(/ d="([^"]+)"/)[1]}catch{}}))}
export function marca(n){const s=document.createElementNS('http://www.w3.org/2000/svg','svg');s.setAttribute('viewBox','0 0 24 24');s.setAttribute('class','m '+n);s.setAttribute('role','img');s.setAttribute('aria-label',n[0].toUpperCase()+n.slice(1));s.innerHTML=`<path d="${MARCAS[n]||''}"/>`;return s}
export async function manda(ruta,datos){const r=await fetch(ruta,{method:'POST',headers:{'X-Trekflax':'1','Content-Type':'application/json'},body:JSON.stringify(datos)});if(!r.ok)throw new Error(r.status);return r.json()}
let t;export function aviso(x){const a=document.getElementById('aviso');a.textContent=x;a.classList.add('ver');clearTimeout(t);t=setTimeout(()=>a.classList.remove('ver'),2600)}
export async function ajusta(c,texto='Guardado'){try{S.d.ajustes=await manda('/api/ajustes',c);if(texto)aviso(texto);return true}catch{aviso('No se ha guardado. Mira que el programa siga abierto.');return false}}
export async function copia(x){try{await navigator.clipboard.writeText(x);aviso('Copiado')}catch{aviso('Tu navegador no deja copiar. Selecciónalo a mano.')}}
export function memo(){const f={};return(k,v,fn)=>{v=JSON.stringify(v);if(f[k]===v)return;f[k]=v;fn()}} // repinta solo lo que cambia
export const seccion=(titulo,extra,...c)=>h('section',null,h('header',null,h('h2',null,titulo),extra),...c);
export const cabeza=(t,s)=>h('div.cabeza',null,h('h1',null,t),s&&h('p.sub',null,s));
export const SIT={cerrado:'FiveM está cerrado',menu:'En el menú de FiveM',otro:'En otro servidor de FiveM',conectando:'Conectando',cargando:'Entrando en la ciudad',dentro:'Jugando'};
export function tarjeta(){ // vista previa de Discord
  const im=h('div.im'),b=h('b',null,'GTAHUB'),l1=h('span'),l2=h('span'),t=h('em',{'data-reloj':'disc'}),bs=h('div.bs'),av=h('p.av'),m=memo();
  const el=h('div.dc',null,h('p',null,'Así te ven en Discord'),h('div.f',null,im,h('div.t',null,b,l1,l2,t)),bs,av);
  return{el,pinta(d){const a=d.ajustes,x=d.actividad;
    m('im',[a.imagen,a.servidor],()=>im.replaceChildren(...(a.imagen==='logo'?[h('img.logo',{src:'/oficial/logo.png',alt:'Logo de GTAHUB'})]:[h('img',{src:`/oficial/${a.servidor}.webp`,alt:d.servidor}),h('img',{src:'/oficial/logo.png',alt:''})])));
    l1.textContent=x?x.details:`${a.estado||'Jugando'} en GTAHUB ${d.servidor}`;l2.textContent=x?.state||d.frase?.[1]||'';
    const bot=x?.buttons?.map(y=>y.label)||[a.boton1,a.boton2].filter(y=>y.texto&&y.enlace).map(y=>y.texto);m('bs',bot,()=>bs.replaceChildren(...bot.map(y=>h('span',null,y))));
    const e=!a.activo?'La tienes apagada.':d.discord==='falta'?['Falta tu Application ID. ',location.hash!=='#discord'&&h('a',{href:'#discord'},'Ponerlo ahora')]:d.discord==='id'?'Discord no reconoce tu Application ID.':x&&d.discord==='cerrado'?'No encuentro Discord abierto.':!x?'Se enciende sola cuando entras en GTAHUB.':'';
    m('av',[a.activo,d.discord,!!x],()=>{av.replaceChildren(...[e].flat().filter(Boolean));av.hidden=!e})}};
}
