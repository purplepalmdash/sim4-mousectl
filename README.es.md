# sims4-mousectl

Controla en Linux la iluminación RGB, la sensibilidad (CPI) y la tasa de sondeo del
**ratón SteelSeries «The Sims 4 Gaming Mouse»** (USB `1038:1386`): herramienta de línea de
comandos `sims4-mousectl`, panel gráfico `sims4-mouse-panel` inspirado en la pantalla
«The Sims 4 Config» de SteelSeries Engine 3.2.6 e icono residente de bandeja `sims4-mouse-tray`.
Sin Wine, sin software del fabricante y sin dependencias de Python de terceros.

**Idiomas:** [简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · [日本語](README.ja.md) · [Français](README.fr.md) · **Español** · [Português](README.pt.md) · [Русский](README.ru.md) · [العربية](README.ar.md)

![Sims 4 Mouse Panel](docs/images/panel-main.png)

## Funciones

* **Panel gráfico `sims4-mouse-panel`** (o `sims4-mousectl gui`): interfaz web local en `127.0.0.1`
  basada en la [página de configuración del ratón de SteelSeries Engine 3.2.6](https://techblog.steelseries.com/2014/07/28/new-in-3.2.6.html):
  * columna **CONFIGURATIONS** (perfiles: crear, cambiar, borrar; guardados en
    `~/.config/sims4-mousectl/panel.json`)；
  * **ACTIONS** y dibujo SVG original del ratón (**B1–B5** / **LED**, vistas `TOP / LEFT`)；
  * al pulsar el LED se abre el diálogo **Lighting**: selector de color (saturación/valor + tono),
    campos R/G/B y hexadecimal, 9 colores recientes, brillo (bajo/medio/alto, escalado por software),
    efectos **Steady** (fijo), **Color Shift** (5 preajustes: Aurora, Ember, Ocean, Spectrum y
    Custom) y **Off**；
  * dial **CPI** (400 / 800 / 1200 / 1600; anillo, flechas o teclas de dirección) y **POLLING RATE**
    (gráfica de onda cuadrada + deslizador de 3 posiciones: 125 / 250 / 500 Hz)；
  * barra inferior: **CONFIGS**, **LIVE PREVIEW ON/OFF** (cambios en espera), **RECONNECT**,
    **REVERT**, **SAVE** (guarda el color actual en la memoria flash del ratón; REVERT restaura el
    último estado guardado).
* **Icono de bandeja `sims4-mouse-tray`** (GTK3 + Ayatana AppIndicator): abrir el panel, línea de estado
  (`Conectado · firmware 1.50` / `Dispositivo sin conexión`), **Quick Lighting** (rojo / verde Sims /
  azul fijos, preajustes Color Shift, LED apagado), **Start on Login** (crea
  `~/.config/autostart/sims4-mouse-tray.desktop`), **Quit** (detiene el servidor y la animación).
  Un segundo inicio reutiliza la instancia existente.
* **CLI `sims4-mousectl`**: `color`, `off`, `preset` (`aurora`/`ember`/`ocean`/`spectrum`), `shift`,
  `breathe`, `rainbow`, `save`, `info`, `list`, `gui`; incluye regla udev e `install.sh`.
* **Multi-idioma**: la interfaz y la bandeja hablan English, 简体中文, 繁體中文 y 日本語 (detección
  automática del navegador/sistema, menú de idioma en la barra de título, `?lang=es` o `--lang es` para
  forzarlo). Los README están disponibles en 9 idiomas (enlaces arriba).

> El firmware del ratón solo admite «color fijo», así que todas las animaciones las envía el equipo a
> 10 fotogramas por segundo (igual que SteelSeries Engine en Windows) y se detienen al cerrar el panel o
> la CLI (el LED conserva el último color). La reasignación de botones y las macros pertenecen al
> controlador de Windows y **no están implementadas** aquí (en Linux, usa `input-remapper` u otra
> herramienta de la capa de entrada).

## Instalación

Requisitos: Linux con `hidraw` (cualquier distribución actual) y Python ≥ 3.10 (solo biblioteca estándar).

**Opción 1: paquete `.deb`** (desde [GitHub Releases](https://github.com/purplepalmdash/sim4-mousectl/releases)):

```sh
sudo apt install ./sims4-mousectl_1.4.0_all.deb
```

Instala `/usr/bin/sims4-mousectl`, `sims4-mouse-panel`, `sims4-mouse-tray`, el paquete Python
(`/usr/lib/sims4-mousectl`), la regla udev, dos entradas de menú (Sims 4 Mouse Panel / Sims 4 Mouse Tray),
el icono y la documentación (`Recommends: python3-gi, gir1.2-ayatanaappindicator3-0.1` para la bandeja).
Desinstalar: `sudo apt remove sims4-mousectl`.

**Opción 2: desde el código fuente**

```sh
git clone https://github.com/purplepalmdash/sim4-mousectl.git
cd sims4-mousectl
sudo ./install.sh            # regla udev + 3 lanzadores + 2 entradas de menú e icono
sims4-mousectl info
```

También funciona directamente desde el repositorio: `./bin/sims4-mousectl --help`,
`./bin/sims4-mouse-panel`, `./bin/sims4-mouse-tray`. Si el ratón ya estaba conectado, vuelve a
enchufarlo una vez. Desinstalar: `sudo ./install.sh --uninstall`.

## Inicio

Tras instalar aparecen dos entradas en el menú de aplicaciones (busca «Sims 4»; clic derecho para
anclar al dock o a la barra de tareas):

* **Sims 4 Mouse Panel**: abre el panel en el navegador y mantiene un icono de bandeja residente;
* **Sims 4 Mouse Tray**: inicia solo el icono de bandeja.

```sh
sims4-mouse-panel                   # panel en el navegador (--tray para icono residente)
sims4-mouse-tray                    # solo icono de bandeja (idioma del sistema)
sims4-mouse-panel --lang es         # forzar el idioma de la interfaz
sims4-mousectl --help               # ayuda de la CLI
```

## Ejemplos de línea de comandos

```sh
sims4-mousectl color '#19ff00'           # verde Sims fijo
sims4-mousectl color red --save          # guardar también en la memoria flash
sims4-mousectl preset spectrum           # pulso arcoíris (Ctrl-C para detener)
sims4-mousectl shift red,orange,yellow --period 4 --repeat 3
sims4-mousectl breathe cyan --period 2.5 --duration 10
sims4-mousectl rainbow --period 8
sims4-mousectl off
sims4-mousectl info
```

Se necesita permiso de escritura en el nodo hidraw del ratón. Si aparece `permission denied`, vuelve a
enchufar el ratón, ejecuta `install.sh` (o instala el .deb) o lánzalo puntualmente con `sudo`.

## Documentación

* README: [简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · [日本語](README.ja.md) · [Français](README.fr.md) · **Español** · [Português](README.pt.md) · [Русский](README.ru.md) · [العربية](README.ar.md)
* Notas de implementación: [docs/IMPLEMENTATION.md](docs/IMPLEMENTATION.md)
* Referencia técnica (protocolo, hilos, seguridad HTTP, empaquetado): [docs/TECHNICAL.md](docs/TECHNICAL.md)
* Pruebas (106 pruebas unitarias, 42 comprobaciones de UI, 11 de hardware con usbmon): [docs/TESTING.md](docs/TESTING.md)
* Ingeniería inversa del protocolo: [docs/protocol.md](docs/protocol.md)
* Publicación y empaquetado: [docs/RELEASE.md](docs/RELEASE.md) · Historial: [CHANGELOG.md](CHANGELOG.md) · Progreso: [PROGRESS.md](PROGRESS.md) · Contribuir: [CONTRIBUTING.md](CONTRIBUTING.md)

Verificado en hardware real (firmware 1.50): colores fijos, demostración visual de 27 s confirmada por
el propietario, persistencia de `--save` tras reconectar, flujo Color Shift a 100 ms, trama `09 00` de
guardado. Tasa de 125 Hz medida en 124,4 Hz (CPI y 250/500 Hz derivados del descriptor; mediciones
independientes pendientes). Interfaz en English / 简体中文 / 繁體中文 / 日本語; README en 9 idiomas.

## Limitaciones

* Reasignación de botones y macros no implementadas (la lista ACTIONS y las zonas B1–B5 son solo
  paridad visual).
* Animaciones enviadas por el equipo a 10 fps y detenidas al cerrar; el brillo es escalado RGB por software.
* La bandeja requiere un StatusNotifierWatcher (extensión AppIndicator de GNOME, KDE, etc.); si faltan
  las bibliotecas GTK, se usa automáticamente el panel del navegador.
* Dispositivo objetivo único: `1038:1386`.

## Licencia y aviso

Proyecto comunitario no oficial, no afiliado ni respaldado por SteelSeries o EA. «SteelSeries» y
«The Sims 4» son marcas de sus respectivos propietarios. No se incluyen binarios, firmware ni recursos
del fabricante; el dibujo del ratón y el icono son SVG originales. Licencia [MIT](LICENSE).

> AI生成