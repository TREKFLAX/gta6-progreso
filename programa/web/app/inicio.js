import {h,ico,marca,hor,memo,tarjeta,seccion,SIT,N} from './nucleo.js';import {chips,servidores,vivos,metaSemana,logro} from './piezas.js';
export default function(v){const m=memo(),luz=h('i.luz'),don=h('span'),pu=h('p.puesto'),cr=h('p.crono'),lin=h('p.linea'),ac=h('div.acciones'),t=tarjeta(),c=chips(),s=servidores(),vv=vivos(4),me=metaSemana(),lg=h('ul.logros');
  v.append(h('div.hero',null,h('div',null,h('div',null,h('p.donde',null,luz,don),cr,pu,lin,ac),t.el)),
    h('section.chapas',null,h('h2',null,'¿Qué estás haciendo?'),c.el,h('p.nota',null,'Lo ve todo el mundo en Discord. No pongas nada que dé pistas de tu rol.')),
    seccion('Elige tu servidor',h('p.sub',null,'FiveM no dice en cuál estás: marca el tuyo.'),s.el),
    h('div.dos',null,seccion('Tu semana',h('a.txt',{href:'#actividad'},'Ver toda tu actividad'),me.el),seccion('En directo ahora',h('a.txt',{href:'#ciudad'},'Ver todos'),vv.el)),
    seccion('Tus logros',h('a.txt',{href:'#actividad'},'Ver los demás'),lg));
  return{pinta(d){const den=d.situacion==='dentro'||d.situacion==='cargando';
    luz.className='luz '+(den?'si':d.situacion==='cerrado'?'x':'casi');don.textContent=d.situacion==='dentro'?`${d.ajustes.estado||'Jugando'} en ${d.servidor}`:SIT[d.situacion];
    m('pu',d.puesto,()=>{pu.hidden=!d.puesto;pu.replaceChildren(ico('escudo'),h('b',null,d.ajustes.organizacion||d.ajustes.rango),d.ajustes.organizacion&&d.ajustes.rango||'')});
    m('cr',[!!d.inicio,d.situacion==='otro'],()=>{cr.classList.toggle('quieto',!d.inicio);if(d.inicio)cr.dataset.reloj='ses';else{delete cr.dataset.reloj;cr.textContent=d.situacion==='otro'?'Hoy toca otra ciudad':'La ciudad te espera'}});
    const r=d.resumen,u=d.sesiones.at(-1);lin.textContent=d.inicio?`Dentro desde las ${hor(d.inicio)}. Es tu sesión número ${N(r?.sesiones||1)}.`:u?`Tu última vez fue el ${new Date(u.inicio*1000).toLocaleDateString('es-ES',{weekday:'long',day:'numeric',month:'long'})}, de ${hor(u.inicio)} a ${hor(u.fin)}.`:'Entra en GTAHUB y tu primera sesión se apuntará sola.';
    m('ac',[d.mio,den],()=>ac.replaceChildren(...[!den&&h('a.b.oro',{href:'https://gtahub.gg/',target:'_blank',rel:'noopener'},ico('rayo'),'Jugar en GTAHUB'),d.mio&&h('a.b.oro',{href:d.mio.enlace,target:'_blank',rel:'noopener noreferrer'},marca(d.mio.web),`En directo: ${N(d.mio.viendo)} viendo`),h('a.b.disc',{href:'https://discord.gg/gtahub',target:'_blank',rel:'noopener'},marca('discord'),'Discord de GTAHUB')].filter(Boolean)));
    m('lg',[d.logro_ultimo?.nombre,d.logro_siguiente],()=>{const f=d.logros.filter(x=>!x.hecho).sort((a,b)=>b.llevas/b.meta-a.llevas/a.meta);lg.replaceChildren(...[d.logro_ultimo,...f].filter(Boolean).slice(0,3).map(x=>logro(x)))});
    for(const x of[t,c,s,vv,me])x.pinta(d)}}}
