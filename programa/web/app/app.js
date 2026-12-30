import {S,h,ico,reloj,ahora,memo,cargaMarcas} from './nucleo.js';
import inicio from './inicio.js';import ciudad from './ciudad.js';import actividad from './actividad.js';import discord from './discord.js';import obs from './obs.js';import creador from './creador.js';import ajustes from './ajustes.js';
const VISTAS={inicio:['Inicio',inicio],ciudad:['La ciudad',ciudad],actividad:['Mi actividad',actividad],discord:['Discord',discord],obs:['Directo y OBS',obs],creador:['Creador',creador],ajustes:['Ajustes',ajustes]};
const main=document.getElementById('vista'),menu=document.getElementById('menu'),luces=document.getElementById('luces');let actual=null,m=memo(),con=true;
menu.append(...Object.entries(VISTAS).map(([k,[n]])=>h('a',{href:'#'+k},ico(k),n)));
function monta(foco){const k=VISTAS[location.hash.slice(1)]?location.hash.slice(1):'inicio';
  for(const a of menu.children)a.getAttribute('href')==='#'+k?a.setAttribute('aria-current','page'):a.removeAttribute('aria-current');
  menu.querySelector('[aria-current]').scrollIntoView({block:'nearest',inline:'center'});
  document.title=(k==='inicio'?'':VISTAS[k][0]+' - ')+'TREKFLAX GTAHUB';main.replaceChildren();actual=VISTAS[k][1](main);
  main.append(h('footer.pie',null,h('p',null,`Versión ${S.d.version}. Funciona por fuera de FiveM: lee el registro que FiveM escribe en este PC y los datos públicos de gtahub.gg. No toca el juego.`),h('p',null,'Hecho por ',h('a',{href:'https://www.youtube.com/@TREKFLAX',target:'_blank',rel:'noopener'},'TREKFLAX'),' con ayuda de Claude. El logo y las imágenes son de GTAHUB. No es un programa oficial de GTAHUB ni de FiveM.')));
  pinta();if(foco){scrollTo(0,0);main.focus({preventScroll:true})}}
function pinta(){const d=S.d;actual?.pinta(d);tic();const a=d.ajustes;
  m('quien',[a.nombre,d.puesto,a.codigo],()=>document.getElementById('quien').replaceChildren(a.nombre||'Mi GTAHUB',h('small',null,a.organizacion||(a.codigo?'Creador de GTAHUB':'Hecho por TREKFLAX'))));
  m('nueva',d.nueva,()=>{document.getElementById('nueva')?.remove();if(d.nueva)menu.after(h('a',{id:'nueva',href:d.web,target:'_blank',rel:'noopener'},ico('bajar'),`Versión ${d.nueva} disponible`))});
  m('luces',[d.situacion,d.discord,d.fallo_web,!!Object.keys(d.gente).length,d.ajustes.activo],()=>{const L=(c,t)=>h('li',null,h('i.luz.'+c),t);luces.replaceChildren(
    L(d.situacion==='dentro'?'si':d.situacion==='cerrado'?'x':'casi',{cerrado:'FiveM cerrado',menu:'FiveM abierto',otro:'En otro servidor',conectando:'Conectando',cargando:'Entrando',dentro:'Dentro de GTAHUB'}[d.situacion]),
    L({conectado:'si',espera:'x',cerrado:'no',id:'no',falta:'casi'}[d.discord],{conectado:'Discord conectado',espera:'Discord en espera',cerrado:'Discord cerrado',id:'ID de Discord incorrecto',falta:'Falta configurar Discord'}[d.discord]),
    L(Object.keys(d.gente).length?'si':d.fallo_web?'no':'casi',Object.keys(d.gente).length?'gtahub.gg responde':d.fallo_web?'gtahub.gg no responde':'Preguntando a gtahub.gg'))})}
function tic(){const d=S.d;if(!d)return;for(const e of document.querySelectorAll('[data-reloj]')){const t=e.dataset.reloj==='disc'?d.actividad?.timestamps?.start:d.inicio;const x=t?reloj(ahora()-t)+(e.dataset.reloj==='disc'?' transcurrido':''):'';if(e.textContent!==x&&(x||e.dataset.reloj==='disc'))e.textContent=x}}
async function pide(){try{const d=await(await fetch('/api/estado')).json(),primera=!S.d;S.d=d;S.des=d.ahora-Date.now()/1000;if(!primera&&d.oficial&&!con){location.reload();return}con=d.oficial;primera?monta():pinta()}catch(e){if(!S.d&&e instanceof TypeError)main.replaceChildren(h('p.cargando',null,'El programa está cerrado. Ábrelo con el icono TREKFLAX GTAHUB del escritorio.'));else if(!(e instanceof TypeError))console.error(e)}}
addEventListener('hashchange',()=>S.d&&monta(true));
await cargaMarcas();await pide();setInterval(pide,3000);setInterval(tic,500);
