'use strict';
const $=i=>document.getElementById(i),E=(t,c,...h)=>{const e=document.createElement(t);if(c)e.className=c;for(const x of h)if(x!=null)e.append(x);return e};
const N=(v,d=0)=>v==null?'—':Number(v).toLocaleString('es-ES',{maximumFractionDigits:d,useGrouping:'always'});
const dur=s=>{const m=Math.floor(s/60);return m<60?m+' min':Math.floor(m/60)+' h '+(m%60)+' min'};
const reloj=s=>{s=Math.max(0,Math.floor(s));const h=Math.floor(s/3600),p=x=>String(x).padStart(2,'0');return(h?h+':':'')+p(Math.floor(s/60)%60)+':'+p(s%60)};
const fecha=(t,h)=>new Date(t*1000).toLocaleString('es-ES',h?{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'}:{day:'numeric',month:'short'});
const orden=(l,k='valor')=>[...l].sort((a,b)=>b[k]-a[k]);
let marca=null,tocando=0,frase='',inicio=0,desfase=0;

const cifras=(...l)=>{const c=E('div','cifras');for(const x of l)if(x)c.append(E('div','',E('b','',String(x[0]).replace(/ (?=[%$]|km|min|h\b)/g,'\u00a0')),E('span','',x[1])));return c};
const bloque=(t,...h)=>E('div','',E('h3','',t),...h);
const sec=(id,t,...h)=>{const s=E('section','s',E('h2','',t),...h);s.id=id;return s};
const sep=()=>E('div','sep');
function barras(l,o={}){const m=o.max||Math.max(1,...l.map(x=>x.valor)),c=E('div');
  for(const x of l){const t=x.texto??N(x.valor)+(o.u||''),i=E('i'),r=E('div','r');i.style.width=Math.max(0,Math.min(100,100*x.valor/m))+'%';if(x.valor>0)r.append(i);
    const b=E('div','barra'+(o.max&&x.valor>=o.max?' hecha':x.valor>0?'':' cero'),E('span','',x.nombre),E('span','v',t),r);b.title=x.nombre+': '+t;c.append(b)}return c}
function lista(l){const c=E('div');for(const[a,b]of l)c.append(E('div','barra linea',E('span','',a),E('span','v',b)));return c}
function duelo(l){const c=E('div','duelo',E('div','cab',E('b','','Jason'),E('span'),E('b','','Lucia')));
  for(const[n,p,u='',d=0]of l){const m=Math.max(p.jason,p.lucia)||1,lado=v=>{const i=E('i');i.style.width=`calc((100% - 86px)*${v/m})`;return E('div','l',i,N(v,d)+u)};
    const f=E('div','d',lado(p.jason),E('span','',n),lado(p.lucia));f.title=`${n}: Jason ${N(p.jason,d)}${u}, Lucia ${N(p.lucia,d)}${u}`;c.append(f)}return c}
function tabla(cols,filas){let o=1,s=-1;const b=E('tbody'),h=E('tr'),ths=[];
  const pinta=()=>{ths.forEach((t,i)=>t.ariaSort=i===o?(s<0?'descending':'ascending'):'none');const k=cols[o][1];
    b.replaceChildren(...[...filas].sort((x,y)=>(typeof x[k]==='string'?x[k].localeCompare(y[k],'es'):(x[k]??-1)-(y[k]??-1))*s).map(f=>E('tr','',...cols.map(([,k,d])=>E('td','',typeof f[k]==='string'?f[k]:N(f[k],d||0))))))};
  cols.forEach(([n],i)=>{const k=E('button','',n);k.type='button';k.onclick=()=>{s=o===i?-s:(i?-1:1);o=i;pinta()};const t=E('th','',k);ths.push(t);h.append(t)});
  const w=E('div','tabla',E('table','',E('thead','',h),b));w.tabIndex=0;pinta();return w}
function grafica(H){const S='http://www.w3.org/2000/svg',w=E('div');w.id='graf';const g=E('div');g.id='globo';const s=document.createElementNS(S,'svg'),W=1200,A=270,an=innerWidth<=980?innerWidth-40:Math.min(innerWidth,1240)*.6,L=W*46/an,R=W*9/an,T=14,B=30;
  s.setAttribute('viewBox',`0 0 ${W} ${A}`);s.setAttribute('preserveAspectRatio','none');s.setAttribute('role','img');s.setAttribute('aria-label',`Progreso total, de ${N(H[0].total,2)} % a ${N(H.at(-1).total,2)} %`);
  const t0=H[0].t,t1=H.at(-1).t,mx=Math.min(100,Math.ceil((Math.max(...H.map(h=>h.total))+3)/20)*20),X=t=>L+(W-L-R)*(t1>t0?(t-t0)/(t1-t0):1),Y=v=>T+(A-T-B)*(1-v/mx);
  const el=(n,a)=>{const e=document.createElementNS(S,n);for(const k in a)e.setAttribute(k,a[k]);e.setAttribute('vector-effect','non-scaling-stroke');s.append(e);return e},py=v=>100*Y(v)/A+'%',px=t=>100*X(t)/W+'%';
  w.append(s,g);const et=(o,t)=>{const e=E('span','',t);Object.assign(e.style,o);w.append(e)};
  for(let v=0;v<=mx;v+=mx/4){el('line',{x1:L,x2:W-R,y1:Y(v),y2:Y(v),stroke:'#2d5566','stroke-width':1});et({left:0,top:py(v),transform:'translateY(-50%)'},N(v)+' %')}
  const pts=H.map(h=>X(h.t)+','+Y(h.total)).join(' ');el('polygon',{points:`${X(t0)},${Y(0)} ${pts} ${X(t1)},${Y(0)}`,fill:'#e0a23a','fill-opacity':.1});el('polyline',{points:pts,fill:'none',stroke:'#e0a23a','stroke-width':2.5,'stroke-linejoin':'round'});
  const cruz=el('line',{x1:0,x2:0,y1:T,y2:A-B,stroke:'#f6ecd6','stroke-width':1,visibility:'hidden'});et({left:px(t0),bottom:0},fecha(t0));et({right:100*R/W+'%',bottom:0},fecha(t1,1));
  const p=E('div','punto');w.append(p);const pon=h=>{p.style.left=px(h.t);p.style.top=py(h.total)};pon(H.at(-1));
  w.onpointermove=e=>{const r=w.getBoundingClientRect(),x=(e.clientX-r.left)/r.width*W,h=H.reduce((a,b)=>Math.abs(X(b.t)-x)<Math.abs(X(a.t)-x)?b:a);cruz.setAttribute('x1',X(h.t));cruz.setAttribute('x2',X(h.t));cruz.setAttribute('visibility','visible');pon(h);
    g.replaceChildren(E('b','',N(h.total,2)+' %'),E('div','',fecha(h.t,1)),E('div','',N(h.misiones)+' misiones, '+N(h.horas,1)+' h'));g.style.display='block';const a=X(h.t)/W*r.width;g.style.left=(a>r.width-190?a-g.offsetWidth-14:a+14)+'px';g.style.top='12px'};
  w.onpointerleave=()=>{g.style.display='none';cruz.setAttribute('visibility','hidden');pon(H.at(-1))};return w}

function pintaPartida(d){const e=d.est,t=$('todo');
  if(!e){t.replaceChildren(sec('progreso','Tu partida',E('p','vacio',d.fallo?'No he podido leer tu partida: '+d.fallo+'. Guarda otra vez en el juego y se volverá a intentar.':'Todavía no he leído ninguna partida. Guarda en el juego y aquí saldrá todo.')));return}
  const [en,de]=N(e.total,2).split(',');$('total').replaceChildren(en+(de?','+de:''),E('small','','%'));$('placapie').textContent=`Capítulo ${e.capitulo}, ${N(e.misiones)} misiones, ${N(e.horas.total,1)} h`;
  const c=e.combate,D=e.dinero,P=e.policia,R=e.robos,H=d.historial.filter(h=>h.total!=null);
  const caps=E('div','caps',...e.capitulos.map(x=>{const f=E('div','cap',E('span','',x.capitulo),E('div','tramos',...Array.from({length:x.total},(_,i)=>E('i',i<x.hechas?'x':''))),E('em','',x.hechas+' de '+x.total));f.title=`Capítulo ${x.capitulo}: ${x.hechas} de ${x.total} misiones`;return f}));
  const obj=E('div','tres',...[...new Set(e.objetivos.map(o=>o.seccion))].map(s=>bloque(s,barras(orden(e.objetivos.filter(o=>o.seccion===s),'pct').map(o=>({nombre:o.nombre,valor:o.pct,texto:o.de?N(o.llevas)+' de '+N(o.de)+(o.dolares?' $':''):N(o.pct,1)+' %'})),{max:100}))));
  const cu={};for(const x of e.curiosidades)if(x.valor)(cu[x.tema]??=[]).push([x.nombre,N(x.valor,1)+(x.unidad?' '+x.unidad:'')]);
  t.replaceChildren(
   sec('progreso','Progreso',cifras([N(e.historia,1)+' %','de la historia'],[N(e.misiones),'misiones hechas'],[N(e.bandas)+' de '+N(e.bandas_de),'golpes a bandas'],[N(e.completos)+' de '+e.objetivos.length,'objetivos al 100 %'],[N(e.km)+' km','recorridos'],[N(e.vmax)+' km/h','velocidad máxima']),sep(),
     E('div','ancha',bloque('Cómo has ido avanzando',H.length>1?grafica(H):E('p','suave','La línea empieza a partir de tu segundo guardado.'),E('p','nota suave',`Última partida leída: «${e.titulo}»${e.autoguardado?', autoguardado':''}, ${fecha(e.fecha,1)}.`)),bloque('Misiones de cada capítulo',caps))),
   sec('objetivos','Objetivos',obj),
   sec('duelo','Jason y Lucia',duelo([['Horas jugadas',e.horas,' h',1],['En vehículo',e.km_vehiculo,' km'],['Fuera de combate',c.fuera],['Tiros a la cabeza',c.cabeza],['Disparos',c.disparos],['Vehículos robados',R.vehiculos],['Atracos a locales',R.tiendas],['Veces buscado',P.buscado],['Huidas',P.escapado],['Veces que ha caído',c.muertes]])),
   sec('combate','Combate',cifras([N(c.fuera.total),'fuera de combate'],[N(c.precision.total,1)+' %','de acierto'],[N(c.disparos.total),'disparos'],[N(c.cabeza.total),'a la cabeza'],[N(c.muertes.total),'veces que ha caído'],[N(c.horas,1)+' h','en combate']),sep(),
     E('div','ancha',bloque('Armas',tabla([['Arma','nombre'],['Bajas','bajas'],['Cabeza','cabeza'],['Disparos','disparos'],['Acierto %','precision',1],['Más lejos, m','lejos',1]],e.armas)),bloque('Cómo han caído',barras(orden(c.como.filter(x=>x.valor)))))),
   sec('garaje','Garaje',E('div','podio',...e.vehiculos.slice(0,3).map(v=>E('div','mat',E('b','',v.nombre),E('p','',`${N(v.km,1)} km en ${N(v.minutos)} min, hasta ${N(v.vmax)} km/h`)))),
     E('div','ancha',bloque('Todos los que ha conducido',tabla([['Vehículo','nombre'],['Km','km',1],['Minutos','minutos'],['Máx. km/h','vmax'],['Mejoras $','mejoras']],e.vehiculos)),E('div','',bloque('Kilómetros por tipo',barras(orden(e.conduccion.filter(x=>x.km),'km').map(x=>({nombre:x.nombre,valor:x.km,texto:N(x.km,1)+' km'})))),sep(),bloque('En qué se va el tiempo',barras(orden(e.tiempo,'horas').map(x=>({nombre:x.nombre,valor:x.horas,texto:N(x.horas,1)+' h'}))))))),
   sec('dinero','Dinero',cifras([N(D.jason+D.lucia)+' $','tienen entre los dos'],[N(D.ganado)+' $','ganados'],[N(D.gastado)+' $','gastados'],[N(D.perdido)+' $','perdidos al caer']),sep(),E('div','tres',bloque('De dónde sale',barras(D.ingresos,{u:' $'})),bloque('En qué se va',barras(D.gastos,{u:' $'})),bloque('Qué ha vendido',barras(D.ventas,{u:' $'})))),
   sec('calle','La calle',E('div','tres',bloque('Búsquedas por estrellas',barras(P.niveles.map(x=>({nombre:'★'.repeat(x.nivel),valor:x.veces,texto:N(x.veces)+(x.veces===1?' vez, ':' veces, ')+N(x.minutos)+' min'})))),bloque('Botín por tipo de local',barras(orden(R.sitios.filter(x=>x.botin),'botin').map(x=>({nombre:x.nombre,valor:x.botin,texto:N(x.botin)+' $'})))),bloque('Quitado a las bandas',barras(orden(e.lista_bandas.filter(x=>x.botin),'botin').map(x=>({nombre:x.nombre,valor:x.botin,texto:N(x.botin)+' $'})))))),
   sec('curiosidades','Curiosidades',E('div','tres',...Object.entries(cu).map(([k,l])=>bloque(k,lista(l))))));
  vigila()}

function escena(L){const s=$('escena'),h=L?L.clock_h+L.clock_m/60:19,ho=h<5.5||h>=20.5?'noche':h<8?'amanecer':h<17.5?'dia':'atardecer';s.dataset.hora=ho;s.classList.toggle('lluvia',!!L&&L.rain_level>.08);
  const dia=ho!=='noche',f=dia?(h-5.5)/15:((h<12?h+24:h)-20.5)/9,a=$('astro');a.setAttribute('cx',560+300*f);a.setAttribute('cy',318-255*Math.sin(Math.PI*f));a.setAttribute('r',dia?56:34);
  const v=L&&L.in_vehicle&&!L.paused?L.speed_kph:0;s.classList.toggle('anda',v>2);if(v>2){s.style.setProperty('--dura',Math.max(.16,Math.min(3,42/v)).toFixed(2)+'s');s.style.setProperty('--gira',Math.max(.12,Math.min(1.6,22/v)).toFixed(2)+'s')}}
function pintaAhora(d){const a=d.actividad,L=d.live;inicio=a?.timestamps?.start||0;desfase=d.ahora-Date.now()/1000;escena(L);
  const im=E('div','img','VI'),t=E('div','t',E('b','','Grand Theft Auto VI'));
  if(a){if(a.assets?.small_image)im.append(E('span','mini'+(L?.protagonist==='Lucia'?' l':''),L?.protagonist?.[0]||''));const f=E('div','frase'+(a.state!==frase?' entra':''),a.state||'');frase=a.state;t.append(E('div','',a.details||''),f);if(inicio){const r=E('div','tiempo');r.id='reloj';t.append(r)}im.title=a.assets?.large_text||''}
  else t.append(E('div','',d.ajustes.activo?'Abre el juego y tu partida saldrá aquí y en Discord.':'Apagado. Actívalo en Ajustes.'));
  $('disc').replaceChildren(E('div','cab','Jugando'),E('div','fila',im,t),...(a?.buttons?.length?[E('div','bot',...a.buttons.map(x=>E('span','',x.label)))]:[]));tic();
  $('dice').textContent=!d.jugando?'Juego cerrado':L?(a?.details||'').replace(/ • (★+)$/,', $1')+(L.in_vehicle&&L.speed_kph?`, ${N(L.speed_kph)} km/h`:''):d.sesion===null&&a?.details==='En pausa'?'En pausa':'Esperando datos del juego';
  $('conex').replaceChildren(E('span',d.jugando&&d.directo?'si':'no',d.jugando?(d.directo?'Juego en directo':'Juego abierto, sin datos'):'Juego cerrado'),E('span',d.discord==='conectado'?'si':'no','Discord '+d.discord.replace('Discord ','')));
  const s=d.sesion,b=d.base,r=d.resumen,x=[];
  if(s)x.push([dur(s.segundos),'jugando'],[N(s.km_vehiculo+s.km_pie,1)+' km','recorridos'],[N(s.vmax)+' km/h','máxima'],[N(s.busquedas),s.busquedas===1?'vez buscado':'veces buscado'],[N(s.muertes),s.muertes===1?'caída':'caídas']);
  if(b&&r)x.push(['+'+N(r.total-b.total,2)+' %','de progreso'],['+'+N(r.misiones-b.misiones),'misiones'],['+'+N(r.ganado-b.ganado)+' $','ganados'],['+'+N(r.bajas-b.bajas),'fuera de combate']);
  if(L){x.push([String(L.clock_h).padStart(2,'0')+':'+String(L.clock_m).padStart(2,'0'),d.clima?'en Leonida, '+d.clima.toLowerCase():'en Leonida']);if(d.cancion){const[q,k]=d.cancion.slice(2).split(' • ');x.push([q,k||'en la radio'])}}
  $('sesion').replaceChildren(x.length?cifras(...x):E('p','suave','Cuando abras el juego verás aquí lo que llevas en la sesión.'))}
function tic(){const r=$('reloj');if(r)r.textContent=reloj(Date.now()/1000+desfase-inicio)+' transcurrido'}

function pintaAjustes(d){if(Date.now()-tocando<4000)return;const a=d.ajustes;$('modo').value=a.modo;$('seg').value=a.segundos;$('segv').textContent=a.segundos;$('activo').checked=a.activo;$('ocultar').checked=a.ocultar_misiones;$('postal').checked=a.imagen==='zona';$('ver').textContent=d.version;
  if(!$('grupos').childElementCount)for(const[k,n]of d.grupos){const i=E('input');i.type='checkbox';i.id='g_'+k;i.onchange=()=>guarda({grupos:{[k]:i.checked}});$('grupos').append(E('label','op',i,n))}
  for(const[k]of d.grupos)$('g_'+k).checked=a.grupos[k];if(!$('botones').contains(document.activeElement))for(const n of[1,2]){$('b'+n+'t').value=a['boton'+n].texto;$('b'+n+'u').value=a['boton'+n].enlace}}
async function manda(u,x){tocando=Date.now();try{return(await fetch(u,{method:'POST',headers:{'X-Trekflax':'1','Content-Type':'application/json'},body:JSON.stringify(x)})).ok}catch{return false}finally{tocando=0}}
const guarda=async x=>{const ok=await manda('/api/ajustes',x);if(ok)lee();return ok};
$('modo').onchange=e=>guarda({modo:e.target.value});$('seg').oninput=e=>{tocando=Date.now();$('segv').textContent=e.target.value};$('seg').onchange=e=>guarda({segundos:+e.target.value});
$('activo').onchange=e=>guarda({activo:e.target.checked});$('ocultar').onchange=e=>guarda({ocultar_misiones:e.target.checked});$('postal').onchange=e=>guarda({imagen:e.target.checked?'zona':'logo'});
$('sig').onclick=async()=>{await manda('/api/siguiente',{});setTimeout(lee,2300)};
$('botones').onsubmit=async e=>{e.preventDefault();const ok=await guarda({boton1:{texto:$('b1t').value,enlace:$('b1u').value},boton2:{texto:$('b2t').value,enlace:$('b2u').value}});$('guardado').textContent=ok?'Botones guardados. Los ven los demás, no tú.':'No se han guardado. Comprueba que el programa está abierto.'};
const ojo=new IntersectionObserver(l=>{for(const x of l)if(x.isIntersecting)document.querySelectorAll('.nav nav a').forEach(a=>{const y=a.hash==='#'+x.target.id;a.classList.toggle('aqui',y);if(y)a.parentElement.scrollTo({left:a.offsetLeft-a.parentElement.offsetWidth/2+a.offsetWidth/2,behavior:'smooth'})})},{rootMargin:'-20% 0px -70%'});
function vigila(){ojo.disconnect();document.querySelectorAll('section.s').forEach(s=>ojo.observe(s))}
async function lee(){try{const d=await(await fetch('/api/estado')).json();pintaAhora(d);pintaAjustes(d);const m=[d.est?.fecha,d.historial.length,d.fallo].join('|');if(m!==marca){const y=scrollY;marca=m;pintaPartida(d);scrollTo({top:y,behavior:'instant'})}}
  catch(x){if(!(x instanceof TypeError))console.error(x);$('conex').replaceChildren(E('span','no','Programa parado. Ábrelo con el icono TREKFLAX GTA6'))}}
$('host').textContent=location.origin;lee();setInterval(()=>{if(!document.hidden)lee()},2000);setInterval(tic,1000);
