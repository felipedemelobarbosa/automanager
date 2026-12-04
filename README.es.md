<div align="center">
  <a href="README.md">English</a> | 
  <a href="README.pt-br.md">Português</a> | 
  <a href="README.es.md">Español</a>
</div>

# AutoManager

Juego de gestión de automovilismo sencillo, con interfaz al estilo Windows 9x (Python + Tkinter).

## Características

### Modos de juego
- **Individual**: una categoría o varias a la vez (búsqueda automática por año o selección manual). Elige un
  equipo existente o crea el tuyo (nombre, país, colores, presupuesto sorteado de 0,7 a 1,2 × la media de la
  categoría). Puedes dirigir **un equipo por categoría** y cambiar el foco en la pantalla principal.
- **Multijugador (por archivos)**: un comisario y varios jugadores, una semana por turno (ver abajo).
- **Carrera de director de equipo** (opcional, activada por defecto): cada temporada la directiva fija un objetivo
  de posición; tu reputación (0–100) sube y baja con los resultados y los títulos. Desde la semana 40 hay una
  ventana con vacantes, ofertas y candidaturas; dos temporadas malas seguidas llevan al despido (con una vacante
  en una categoría inferior).
- Cada partida nueva tiene su propia semilla: carreras y temporadas cambian de una partida a otra. El tiempo avanza
  una semana cada vez (**Continuar**), 52 semanas por temporada, con la semana actual y una línea de tiempo de
  carreras y pruebas en la pantalla principal.

### Fin de semana de carrera
- Juega los eventos de tu equipo en directo (las demás categorías se simulan en segundo plano) o simula el evento
  entero. Se puede guardar a mitad del evento y continuar exactamente desde el mismo punto.
- **Sesiones**: entrenamientos libres, clasificación en muchos formatos (por tiempo o vueltas, con o sin
  eliminación, varias partes, grupos, vuelta única, carrera clasificatoria, parrilla por el campeonato – normal o
  invertida, etapas combinadas, parrilla invertida opcional en la carrera) y carrera (vueltas con tiempo máximo).
- **Modelo de vuelta**: coche (aerodinámica/chasis, motor), nota del piloto ponderada por las características del
  circuito, reglaje, neumáticos, combustible, órdenes, engomado de la pista, aprendizaje, fatiga, forma del fin de
  semana, daños y lastre de éxito. La lluvia amplía la diferencia entre pilotos/coches buenos y malos.
- **Reglaje** por componente (aerodinámica, caja de cambios, suspensión, frenos) con comentarios del piloto (la
  precisión depende de su atributo de reglaje), nota del reglaje y un desplazamiento oculto por evento; el
  ingeniero puede hacerlo por ti.
- **Órdenes** (agresividad, uso del motor, uso del coche), estrategia automática sí/no y llamada a boxes en todas
  las sesiones para cambiar reglaje y neumáticos.
- **Neumáticos**: 7 compuestos con ritmo, degradación, calentamiento, vida y caída brusca; estrategias de 0 a 3
  paradas, los equipos de la IA eligen planes variados cerca del óptimo. Reglas opcionales: parada obligatoria,
  repostaje, sin cambio de neumáticos, dos compuestos de seco, compuestos disponibles.
- **Carrera**: aire sucio, adelantamientos según el trazado y el ritmo, bandera azul, daños persistentes y
  reparaciones, safety car / VSC, desgaste del motor con cupo y sanción en parrilla, bandera roja, accidentes
  graves, óvalo detenido por la lluvia.
- **Óvalos**: rebufo y pelotón en el superspeedway, óvalos intermedios y cortos, amarillas, el "Big One", salida
  lanzada y relanzamiento en doble fila.
- **Clima**: seco, lluvia ligera, lluvia fuerte – estable pero cambiante durante las sesiones, según la
  probabilidad de lluvia del circuito.
- **Pruebas colectivas**: simuladas o jugadas en la pantalla del evento, con resultados en las noticias y en el
  Historial.

### Gestión del equipo
- **Mercado de pilotos**: ofertas (salario por carrera, duración, titular o de pruebas, ahora o la próxima
  temporada), respondidas la semana siguiente y compitiendo con las de la IA. La pretensión del piloto está oculta
  (solo se muestra un rango estimado). Compra pilotos con contrato (cláusula), despide a los tuyos, asciende al
  piloto de pruebas, ficha sustitutos para lesionados. Los pilotos se mueven entre categorías por el tier.
- **Contratos** por temporadas o por carreras (pilotos, chasis, motores, patrocinios), incluida la rotación con
  lista de rondas. El total del contrato se muestra mientras escribes.
- **Chasis y motores**: constrúyelos (cuando la categoría lo permite) o cómpralos a proveedores o a otros equipos,
  exclusividad de motor, cambio a mitad de año con cláusula, negociación de precio opcional. Quien vende piezas
  cobra lo que pagan sus clientes. Las piezas de proveedores evolucionan cada año, con modelos nuevos de vez en
  cuando.
- **Desarrollo**: coche de esta temporada (los puntos valen al instante) y de la próxima (mantener el actual con
  pérdida o empezar un proyecto desde cero).
- **Instalaciones** que mejoran con obras pagadas y necesitan mantenimiento anual, o se desgastan; afectan al
  desarrollo.
- **Patrocinadores** buscan equipos por el coche, los pilotos y los resultados; ofertas en Mercado >
  Patrocinadores. Precios por coche.
- **Finanzas**: previsión de la temporada, premios por coche, TV según la posición en el campeonato, inflación,
  préstamos con intereses y amortización anticipada. La bancarrota termina la partida (los equipos de la IA dejan
  la categoría).

### El mundo a tu alrededor
- **Carrera de los pilotos**: las habilidades siguen una curva de edad hasta el pico y bajan después; retiradas (y
  algún regreso), pilotos nuevos de la database, de tiers inferiores o ficticios; límite de edad y preferencia por
  jóvenes en las categorías de formación.
- **Lesiones y muertes** en accidentes graves (probabilidades pequeñas, definidas por categoría).
- **Cambios de reglamento** anunciados a mitad de temporada: grandes cambios (chasis, motor o ambos), congelación o
  límite del desarrollo, cambios en la importancia del coche.
- Los tiempos de vuelta de los circuitos mejoran con los años; equipos y patrocinadores cierran y aparecen,
  carreras entran y salen del calendario.
- **Equipos de la IA** planifican el presupuesto, desarrollan, fichan pilotos, eligen piezas, piden préstamos y
  ascienden reservas.
- **Noticias** de resultados, campeones, fichajes, reglamento y avisos de tu equipo.
- **Historial**: temporada actual de todas las categorías, temporadas anteriores, pruebas colectivas, reglamento y
  salón de la fama de todas las temporadas (títulos, victorias, podios).
- **Exportar a HTML**: un pequeño sitio estático (clasificación, calendario, resultados, equipos, pilotos, tus
  finanzas, noticias) que se abre en cualquier navegador.

### Database y editor
- Cada categoría es un archivo JSON en `database/<año>/` – las reglas son flexibles (puntuación, neumáticos, pit
  stops, formato del evento, clima, desarrollo, economía, reglamento...). Guía completa:
  [docs/GUIA_DATABASE.md](docs/GUIA_DATABASE.md); referencia de campos: [docs/DATABASE.md](docs/DATABASE.md).
- **Editor** con formularios explicados, búsqueda y filtros, referencias por nombre, IDs automáticos, validación
  por campo y árbol en modo avanzado; archivo nuevo, duplicar para otro año.
- **Importador de Wikipedia** desde la página de la temporada (equipos, pilotos, chasis, motores, calendario,
  puntuación, rondas de cada piloto), probado con F1, F2, IndyCar, Fórmula E y BTCC; atributos estimados por la
  clasificación final.
- **Imágenes**: fotos de pilotos, logotipos de equipos/chasis/motores, circuitos y banderas (de Wikipedia o de una
  carpeta local); colores de los equipos en todo el juego.
- **Mapa del circuito**: porcentajes de rectas y curvas calculados a partir del mapa.
- **Países y banderas**, incluidos países extintos de Wikipedia y países creados por ti.

## Requisitos

- Python 3.10 o superior, con Tkinter (en Windows ya viene incluido; en Linux: `sudo apt install python3-tk`)
- Pillow (`pip install pillow`) para las imágenes (fotos, logotipos y circuitos). Sin ella el juego funciona, pero
  solo muestra imágenes PNG sin redimensionar y el editor no convierte las fotos de Wikipedia (que vienen en JPG)

## Cómo ejecutar

```bash
python main.py               # el juego
python evento_prototipo.py   # prototipo de la pantalla de evento (aislado del juego)
python -m unittest discover tests
```

El importador de Wikipedia (Editor > Importar de Wikipedia) y la búsqueda de imágenes necesitan acceso a internet.
El juego en sí solo usa archivos locales.

## Paquetes (.zip, .dmg, .tar.gz, .deb)

Se generan en GitHub Actions (`.github/workflows/build.yml`), con PyInstaller, en las máquinas Windows, macOS y
Linux de GitHub:

- Manualmente: pestaña **Actions** > **Build** > **Run workflow**. Al terminar, los archivos quedan en
  **Artifacts**, en la página de la ejecución.
- Creando una etiqueta `v*` (p. ej.: `v0.1` en Releases > Draft a new release): además, publica una Release con
  los archivos.

Las pruebas se ejecutan antes; si fallan, no se genera nada. El `.zip` (Windows), el `.dmg` (macOS) y el `.tar.gz`
(Linux) traen una carpeta `AutoManager` con el programa y una carpeta `database` al lado (en macOS, copia la carpeta
entera, p. ej. a Aplicaciones). Es el modo portátil: la database, las partidas guardadas, las ligas, la configuración
y las imágenes descargadas quedan en esa carpeta, fácil de encontrar y editar. Si no se puede escribir en ella (p. ej.:
Program Files) o no tiene la carpeta `database`, y en el `.deb` (instalado en `/opt`), van a la carpeta del usuario
(Windows: `%APPDATA%\AutoManager`; macOS: `~/Library/Application Support/AutoManager`; Linux:
`~/.local/share/automanager`). La database que viene con el juego se copia allí en la 1.ª ejecución (en una versión
nueva, solo los archivos nuevos). Ejecutando desde el código (`python main.py`), todo sigue en la carpeta del juego. Los programas no están
firmados: Windows (SmartScreen) y macOS (Gatekeeper) muestran un aviso la 1.ª vez (en macOS: clic derecho en la
app > Abrir). El `.dmg` es para Macs con chip Apple (M1 o más reciente).

## Idiomas

Portugués, inglés y español: elige en el menú inicial ("Idioma / Language / Idioma"). La elección se guarda en
`config.json`. Las traducciones están en `lang/en.json` y `lang/es.json` ({"texto en portugués": "traducción"});
los mensajes con valores usan plantillas (`"{0} vence o {1}."`). Los nombres de la database (pilotos, equipos,
circuitos) no se traducen; los países, neumáticos, clima y sesiones sí.

## Multijugador (por archivos)

Un **comisario** y varios **jugadores**; cada semana es un turno.

1. Comisario: menú inicial > *Multijugador – comisario* > *Crear una liga nueva*: elige las categorías, registra
   a los jugadores (nombre, equipo, contraseña) y la política para quien no envíe el archivo (la IA juega el turno /
   repetir las últimas órdenes / bloquear el turno). Se guardan, en `ligas/<nombre>/`, el archivo del comisario
   (`…_comissario.json`, no distribuir) y el archivo para los jugadores (`…_<año>_sNN_liga.json`).
2. Jugador: *Multijugador – jugador* > abre el archivo de la liga > elige su nombre y escribe la contraseña. Toma
   las decisiones de la semana como en el juego de un jugador (ofertas a pilotos, chasis/motor, patrocinios,
   préstamos, desarrollo) y, si hay evento, define el *Plan del evento* (reglaje, neumáticos, órdenes y paradas por
   piloto, para entrenamientos, clasificación y carrera). *Guardar órdenes* genera el archivo firmado con la
   contraseña para enviar al comisario (puede guardar de nuevo; vale el último importado).
3. Comisario: *Importar órdenes...*, si hace falta *Saltar jugador*, y *Jugar semana*. La liga se guarda y el
   nuevo archivo para los jugadores se genera en la carpeta de la liga.

La primera vez, el juego muestra una **guía paso a paso** (jugador y comisario; después en *Ayuda > Guía del multijugador*), y la pantalla del jugador tiene el cuadro **Próximos pasos de esta semana** (decisiones, plan del evento, órdenes guardadas/entregadas).

Se rechazan las órdenes modificadas, de otra liga/semana o de otro jugador. El orden en que los jugadores actúan en
el mercado se sortea cada semana. Los equipos sin jugador quedan a cargo de la IA.

### Bandeja de entrada y carpeta compartida

- **Carpeta compartida** (Google Drive, Dropbox, OneDrive, Syncthing...): en la pantalla del comisario, *Bandeja de
  entrada de la liga > Carpeta compartida...*. Cada semana el juego publica en ella el `liga.json` (versión de los
  jugadores), una copia en `semanas/` y el `status.json`. El jugador abre el `liga.json` de esa carpeta: *Guardar
  órdenes* entrega directamente en `ordens/<jugador>.json`, la barra inferior muestra el plazo y si el comisario
  recibió (o rechazó, con el motivo) las órdenes, y el juego avisa cuando se publica la semana nueva (la abre sin
  volver a pedir la contraseña). El comisario importa automáticamente (cada 5 s). El archivo del comisario nunca va
  a la carpeta compartida.
- **Órdenes cifradas**: el archivo de órdenes se cifra con la clave del jugador (derivada de la contraseña); en la
  carpeta compartida, en Discord o por correo, los demás jugadores solo ven de quién es y de qué semana. Solo lo
  abre el juego del comisario (y el del propio jugador, para seguir editando). Los archivos antiguos, sin cifrar,
  se siguen aceptando.
- **Ejecutar sola**: cuando lleguen todas las órdenes y/o al vencer el plazo (el juego del comisario tiene que
  estar abierto).
- **Plazo de esta semana**, **Importar todas de una carpeta...** (con el motivo de cada rechazo) e **Historial de envíos**.

### Bot de Discord (opcional)

`python -m automanager.bot_discord <carpeta compartida> --config bot_discord.json` (requiere
`pip install -r requirements-bot.txt` y el token en `DISCORD_TOKEN`). Los jugadores envían el archivo de órdenes en
el canal de la liga (o por mensaje privado); el bot lo guarda en la carpeta compartida, publica cada semana nueva con
el archivo de la liga, responde a `!status`, `!liga`, `!prazo`, `!ajuda` y recuerda a quién le falta antes del
plazo. Con `pasta_ordens` en la configuración, el bot guarda las órdenes en una carpeta privada fuera de la carpeta
compartida (el comisario indica la misma carpeta en *Carpeta privada del bot...*). Paso a paso:
[docs/BOT_DISCORD.md](docs/BOT_DISCORD.md).

## Estructura

```
main.py                     juego
evento_prototipo.py         prototipo del evento
database/<año>/*.json       categorías (una por archivo: <categoría>_<año>.json)
database/<año>/novos_pilotos_<año>.json   pilotos que entran al mercado ese año (opcional)
database/nomes.json         nombres para pilotos y patrocinadores ficticios
database/imagens/           fotos de pilotos, logotipos (equipos, chasis, motores), circuitos y banderas (PNG)
lang/                       traducciones (en, es)
ligas/                      ligas multijugador (creadas por el comisario)
saves/                      partidas guardadas
docs/CONTROLE.md            lo que ya está definido, hecho, supuesto o pendiente
tests/                      pruebas automáticas (incluye una página de Wikipedia guardada para el importador)
docs/DATABASE.md            referencia de todos los campos de la database
docs/GUIA_DATABASE.md       guía de edición de la database (editor y todas las opciones)
docs/BOT_DISCORD.md         bot de Discord paso a paso
automanager/
  db.py                     lectura, búsqueda y validación de la database
  state.py                  estado del juego, creación de equipo, guardar/cargar
  routines.py               rutinas semanales (carreras, finanzas, nueva temporada)
  mercado.py                pilotos (tiers), chasis/motores, patrocinadores
  desenvolvimento.py        coche de esta temporada / de la próxima, IA
  estrutura.py              instalaciones de los equipos (obras, mantenimiento, desgaste)
  carros.py                 precios de chasis/motor y patrocinios por coche
  fornecedores.py           evolución anual de chasis/motores de proveedores
  regulamento.py            cambios de reglamento a lo largo de las temporadas
  tempo_base.py             tiempo base de los circuitos a lo largo de las temporadas
  campeonato.py             resultados, clasificación e historial
  carreira.py               curva de habilidades, retirada y nuevos pilotos
  saude.py                  lesiones y fallecimientos en accidentes graves
  gerencia.py               carrera de director de equipo (directiva, reputación, vacantes)
  imagens.py                lectura de imágenes (database/imagens) e importación desde carpeta local
  cores.py                  colores de los equipos
  multiplayer.py            liga, contraseñas, archivos de órdenes, jugar semana, políticas de ausencia
  caixa_liga.py             carpeta compartida y bandeja de entrada del comisario
  calendario_liga.py        calendario de la próxima temporada definido por el comisario
  bot_discord.py            bot de Discord de la liga (opcional)
  acoes.py                  acciones de gestión (guardadas en el archivo de órdenes del jugador)
  exportar_html.py          exportación del juego a un sitio HTML estático
  i18n.py                   idiomas (traducción de todo lo que muestra la interfaz)
  paises.py                 nombres de países (inglés/portugués) y banderas
  economia.py               presupuesto de la IA, préstamos y bancarrota
  contratos.py              contratos por temporadas o por carreras
  util.py                   rutas, formato de dinero y de tiempo
  editor/                   importador de Wikipedia (temporada, imágenes, mapa del circuito, países)
  ratings.py                notas de piloto/chasis/motor según la matriz de ponderación
  event/                    simulación del evento (clima, modelo de vuelta, sesiones, planes, guardar)
  ui/                       pantallas (tema Win9x, menú, nuevo juego, gestión, evento, mercado,
                            desarrollo, finanzas, historial, carrera, editor, países, mapa del circuito,
                            multijugador, calendario de la liga, exportar HTML)
tools/gerar_db_exemplo.py   genera las categorías ficticias de ejemplo
tools/analise_*.py          análisis: atributos en carrera, temporadas, carreras
packaging/build_deb.sh      paquete .deb de Linux (usado en el build)
.github/workflows/build.yml pruebas + instaladores (Windows, macOS, Linux)
requirements-bot.txt        dependencias del bot de Discord
```

Las dos categorías de ejemplo (Fórmula Alfa y Fórmula Beta) son ficticias y tienen reglas distintas:
chasis propio × chasis comprado, pilotos de prueba, repostaje, formato del evento.
Sirven para probar la flexibilidad de la estructura.
