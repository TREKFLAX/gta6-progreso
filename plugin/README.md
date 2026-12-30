# TREKFLAX GTA6

Tu partida de GTA VI y **todas tus estadísticas** en Discord, en un panel propio y en OBS. En español. [English below](#english).

### [⬇ Descargar TREKFLAX GTA6 1.1.1](https://github.com/TREKFLAX/gta6-progreso/raw/main/descarga/TREKFLAX-GTA6.zip)

![El panel, con el cielo de Leonida al atardecer, la matrícula con el progreso y la tarjeta de Discord](capturas/panel.png)

## Qué hace

**En Discord.** La primera línea dice lo que haces ahora mismo: qué conduces, dónde estás, si vas en misión y tus estrellas de búsqueda. La segunda va cambiando entre unas 100 frases con tus estadísticas:

```
Conduciendo un Gauntlet Hellfire • ★★
Avance de la sesión: +1,88 % • 3 misiones • +83.028 $
```

**En tu panel.** Se abre en el navegador, solo en tu PC: objetivos, misiones por capítulo, armas, garaje, dinero, policía, robos, curiosidades y Jason contra Lucia. Se actualiza solo: cada 10 minutos mientras juegas y al cerrar el juego. El cielo sigue la hora y la lluvia de tu partida, y el coche corre a tu velocidad.

![Jason y Lucia cara a cara](capturas/estadisticas.png)

| De noche en Leonida | Cuando llueve |
|---|---|
| ![Panel de noche](capturas/noche.png) | ![Panel con lluvia](capturas/lluvia.png) |

**En OBS.** Una barra para el directo con tu progreso y las mismas frases: fuente de navegador con `http://127.0.0.1:47611/obs`, de 1100 × 100.

![Barra para OBS](capturas/obs.png)

## Qué necesitas

- Windows 10 u 11, con GTA VI funcionando en el PC.
- [ViceHook](https://github.com/0x000NULL/vicehook/releases/latest) 0.33 o posterior, que trae ViceLuau. Es lo que permite leer el juego en directo.
- Discord abierto en el PC, con *Ajustes → Privacidad de actividad → Compartir tu actividad* encendido.

Está probado con Vodka Continued 1.1.4 y la versión 1.0.2.1 del juego. Con otros programas o versiones puede fallar.

## Cómo se instala

1. Descarga el zip y descomprímelo **dentro de la carpeta del juego**, al lado de la carpeta `mods`:
   ```
   carpeta del juego
   ├── mods
   └── TREKFLAX-GTA6
   ```
2. Abre `Instalar.cmd`. Si Windows avisa porque viene de internet, pulsa *Más información → Ejecutar de todas formas*. El código está aquí por si quieres revisarlo antes.
3. Si tenías el juego abierto, ciérralo y vuelve a abrirlo.

Arranca solo con Windows y se activa cuando abres el juego. Para ver el panel, abre `Panel.cmd`.

Para quitarlo, abre `Quitar.cmd` y borra la carpeta.

## Lo que toca y lo que no

- **Tu partida solo se lee.** El programa no escribe nunca en ella.
- Solo habla con tu Discord. No envía tus datos a ningún servidor.
- La primera vez baja un archivo de [GTA-6-Save-decrypt](https://github.com/alfizari/GTA-6-Save-decrypt), porque el juego cifra las partidas. Comprueba que es exactamente ese archivo y lo lee como texto, sin ejecutarlo.
- Pone un script en `mods/scripts` y un acceso en el inicio de Windows.
- Si tienes GTA VI Rich Presence, lo para, porque los dos a la vez se pisan. `Quitar.cmd` lo vuelve a poner.
- Es para el modo historia. No cambia nada del juego ni da ventajas.

## Si algo falla

| Qué ves | Qué hacer |
|---|---|
| «Juego abierto, sin datos» | Cierra y abre el juego. Si sigue, comprueba que ViceHook carga y que está `ViceLuau.asi` en `mods`. |
| No salen estadísticas | Guarda en el juego. Mientras juegas, la partida se lee como mucho cada 10 minutos, y otra vez al cerrar el juego, para no quitarle velocidad. Si sigue, abre `Instalar.cmd` con internet. |
| No sale nada en Discord | Mira que Discord esté abierto y que tengas encendido compartir tu actividad. |
| No ves tus botones | Es normal: Discord no te enseña los tuyos, los ven los demás. |

El archivo `datos/registro.txt` cuenta lo que ha pasado. Pégalo si abres un [aviso](https://github.com/TREKFLAX/gta6-progreso/issues).

## English

**TREKFLAX GTA6** shows your GTA VI story progress and stats on Discord, in a local dashboard and in an OBS bar. **The interface is in Spanish only for now.**

1. You need [ViceHook](https://github.com/0x000NULL/vicehook/releases/latest) 0.33 or later (it includes ViceLuau).
2. [Download the zip](https://github.com/TREKFLAX/gta6-progreso/raw/main/descarga/TREKFLAX-GTA6.zip) and extract it into the game folder, next to `mods`.
3. Run `Instalar.cmd` (install), then restart the game. `Panel.cmd` opens the dashboard and `Quitar.cmd` uninstalls.

It only reads your save, never writes to it, and has no cheats. Tested on one Windows 11 PC with Vodka Continued 1.1.4 and game build 1.0.2.1.

## Créditos y licencia

Licencia [GPL-3.0](LICENSE), con los términos de [motor/partida/NOTICE](motor/partida/NOTICE). Todos los detalles, en [CREDITOS.txt](CREDITOS.txt).

- Usa partes modificadas de [GTA VI Rich Presence](https://github.com/michaelpopi1/GTA-VI-Rich-Presence), de michaelpopi1, y por ahora su aplicación de Discord y sus imágenes.
- Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)
  Esto es una versión modificada, no la oficial: NotHGM no la ha hecho, revisado ni apoyado. [Apoyar a Save Garage](https://savegarage.dev/support).

Proyecto de fans, hecho por [TREKFLAX](https://www.youtube.com/@TREKFLAX) con ayuda de Claude. No es de Rockstar Games ni de Take-Two Interactive, ni está aprobado por ellos.
