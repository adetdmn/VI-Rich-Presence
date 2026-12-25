# Patch notes — v1.5.2

## English

- Resolves duplicate Game Master PE matches by checking the live player structures in each candidate image. Prefers the validated Larp image when multiple candidates contain valid data.
- Keeps the memory reader read-only and refuses to publish values unless the player structures validate.

## Español (España)

- Resuelve las coincidencias PE duplicadas de Game Master validando las estructuras activas del jugador en cada imagen. Si varias contienen datos válidos, prioriza la imagen de Larp.
- Mantiene la lectura de memoria en modo solo lectura y no publica valores si las estructuras del jugador no pasan la validación.

---

# Patch notes — v1.5.1

## English

- Added diagnostics for the Game Master image lookup. If the title image cannot be found, the log now reports loaded PE modules, their timestamps, and image sizes so the memory reader can be adapted to Larp's runtime without guessing addresses.
- The reader now checks loaded modules directly before scanning other committed memory regions.

## Español (España)

- Añadido diagnóstico para localizar la imagen de Game Master. Si no aparece, el registro muestra los módulos PE cargados, sus marcas de tiempo y tamaños para adaptar la lectura a Larp sin adivinar direcciones.
- El lector comprueba primero los módulos cargados y después escanea las demás regiones de memoria confirmadas.

---

# Patch notes — v1.5.0

## English

- Switched automatic game detection from VODKA to Larp More Better. The monitor follows the running `larp.exe` or `larp-znver5.exe` process and reads the installed launcher/runtime version from `bin/version.json`.
- Reads live FPS from Larp's `logs/play.log.err` and the frame generation multiplier from `lmb.toml`.
- Updated the Discord tooltip, app status and interface branding to show LARP.
- Kept the existing bank, wanted level, pause and character readers unchanged.

## Español (España)

- Cambiado el detector automático de VODKA a Larp More Better. El monitor sigue el proceso activo `larp.exe` o `larp-znver5.exe` y lee la versión instalada desde `bin/version.json`.
- Lee los FPS en vivo de `logs/play.log.err` y el multiplicador de generación de frames de `lmb.toml`.
- Actualizados el texto emergente de Discord, el estado y la marca de la interfaz para mostrar LARP.
- Se mantienen sin cambios los lectores del saldo, las estrellas, la pausa y el personaje.

---

# Patch notes — v1.4.13

## English

- Reworked the advanced bank selector into a persistent window with an editable HUD amount and a **Refresh scan** button.
- Keeps the prior scan for comparison and shows old → new values when a candidate changes after a bank transaction.
- Added a saved **Money: ON/OFF** control to include or remove the bank balance from Discord activity; the local preview remains visible.
- Sends a fresh presence update whenever the Discord money toggle changes.

## Español (España)

- Cambiada la selección avanzada por una ventana fija con el importe editable del HUD y un botón **Actualizar búsqueda**.
- Conserva la búsqueda anterior y muestra valor anterior → nuevo cuando un candidato cambia después de una operación bancaria.
- Añadido el control persistente **Dinero: SÍ/NO** para incluir o quitar el saldo de la actividad de Discord; la vista previa local sigue mostrándolo.
- Envía una actualización nueva de Rich Presence cada vez que cambia el botón del saldo.

---

# Patch notes — v1.4.12

## English

- Added an **Advanced** bank calibration button that lists matching pointers with their component/address, value, and difference from the entered HUD balance.
- Lets the user choose a candidate; the app rereads it before saving so a stale value cannot be selected accidentally.
- Keeps the automatic **Calibrate bank** flow and rejects implausible jumps from stale memory addresses.
- Includes the protagonist and compact amount in the local log for each Discord activity update.

## Español (España)

- Añadido el botón **Avanzado** para listar punteros coincidentes con su componente/dirección, valor y diferencia respecto al saldo introducido.
- Permite elegir un candidato y vuelve a leerlo antes de guardarlo para evitar seleccionar un valor que haya quedado obsoleto.
- Mantiene la calibración automática de **Calibrar saldo** y descarta saltos desproporcionados de direcciones obsoletas.
- El registro local incluye el protagonista y el saldo abreviado enviado en cada actualización de Discord.

---

# Patch notes — v1.4.11

## English

- Rejects stable bank-pointer readings that jump implausibly far from the last verified balance, preventing stale heap addresses from publishing unrelated values.
- Logs the protagonist and compact bank amount included in each Discord presence update, making it easier to confirm the published payload.
- Keeps the last verified balance when a candidate is rejected; recalibrate after a legitimate balance change beyond the safety threshold.

## Español (España)

- Descarta lecturas estables que salten demasiado respecto al último saldo verificado, para evitar que una dirección de heap obsoleta publique valores ajenos.
- El registro de cada actualización de Discord ahora incluye el protagonista y el saldo abreviado enviado.
- Conserva el último saldo verificado si descarta una lectura; calibra de nuevo si el saldo cambia legítimamente por encima del límite de seguridad.

---

# Patch notes — v1.4.10

## English

- Added a final read-only scan of writable Game Master memory when the entered bank amount is absent from the known component pools.
- Reports the selected memory address. Direct addresses are kept only for the current game session because heap addresses can change after restarting the game.
- Keeps the strict ±$1,000 calibration tolerance and leaves the existing pointer untouched if no candidate is found.

## Español (España)

- Añadida una búsqueda final de solo lectura en la memoria escribible de Game Master si el saldo introducido no aparece en los pools de componentes conocidos.
- Muestra la dirección seleccionada. Las direcciones directas solo se usan durante la sesión actual, ya que las direcciones del heap pueden cambiar al reiniciar el juego.
- Mantiene el margen estricto de ±1.000 $ y conserva el puntero existente si no encuentra coincidencias.

---

# Patch notes — v1.4.9

## English

- Expanded manual bank calibration beyond one component field: it scans aligned 32-bit fields in the active character's component instances and active entries in the known bank pool.
- Keeps the strict ±$1,000 match limit, reports the selected component/index/field offset, and leaves the saved pointer unchanged if no candidate matches.
- Stores the full pointer description in a versioned AppData cache so the selected field can be read after restarting the app.

## Español (España)

- Amplía la calibración manual del saldo: busca en campos de 32 bits alineados de los componentes activos del personaje y en entradas activas del pool bancario conocido.
- Mantiene el límite estricto de ±1.000 $, informa del componente/índice/campo seleccionado y conserva el puntero guardado si no encuentra coincidencias.
- Guarda la descripción completa del puntero en una caché versionada de AppData para poder leer el campo tras reiniciar la aplicación.

---

# Patch notes — v1.4.8

## English

- Calibration searches the component 26 pool up to the highest live index and accepts only an exact match or a value within ±$1,000 of the entered HUD balance.
- If no close candidate is found, the existing pointer and balance remain unchanged; it no longer selects a pointer tens of thousands away.
- Keeps ±$100,000 as the runtime bank-change tolerance, separate from the strict calibration tolerance.
- Invalidates old cache formats so a loose v1.4.7 calibration is not reused.

## Español (España)

- La calibración busca en el pool del componente 26 hasta el índice activo más alto y solo acepta una coincidencia exacta o dentro de ±1.000 $ del saldo del HUD.
- Si no encuentra una opción cercana, conserva el puntero y el saldo actuales; ya no selecciona un puntero que difiera en decenas de miles.
- Mantiene ±100.000 $ como tolerancia de actualización normal del saldo, separada del margen estricto de calibración.
- Invalida las cachés antiguas para no reutilizar una calibración demasiado amplia de la v1.4.7.

---

# Patch notes — v1.4.7

## English

- Added a bank calibration button that scans active bank component entries within ±$100,000 of the exact HUD balance and selects the closest match.
- Saves the selected component index in AppData and prefers it on future reads.
- Prefers the verified bank entry over the active character's unrelated component value; zero/invalid readings retain the last verified balance.
- Ignores old v1.4.6 cache files that lack a verified component index.

## Español (España)

- Añadido un botón para calibrar el saldo: busca entradas bancarias activas dentro de ±100.000 $ del saldo exacto del HUD y selecciona la más cercana.
- Guarda el índice elegido en AppData y lo prioriza en lecturas posteriores.
- Prioriza el componente bancario verificado frente a valores ajenos del personaje; las lecturas a cero o no válidas conservan el último saldo verificado.
- Ignora las cachés antiguas de v1.4.6 que no contienen un índice de componente verificado.

---

# Patch notes — v1.4.6

## English

- Resolves the bank component index from the active player entity instead of assuming a fixed pool entry.
- Tries the verified fallback pointer when the current candidate reads zero or is unavailable; retains the last valid balance rather than reporting a false `$0`.
- Accepts changes within ±$100,000 immediately and confirms larger changes through consecutive reads of the active pointer.
- Persists the last valid bank balance in AppData so it survives app restarts.

## Español (España)

- Resuelve el índice bancario desde la entidad activa del jugador en lugar de asumir una entrada fija del pool.
- Prueba el puntero alternativo verificado si el candidato actual devuelve cero o no está disponible; conserva el último saldo válido en vez de publicar un `$0` falso.
- Acepta cambios dentro de ±100.000 $ inmediatamente y confirma los cambios mayores con lecturas consecutivas del puntero activo.
- Guarda el último saldo válido en AppData para conservarlo tras reiniciar la aplicación.

---

# Patch notes — v1.4.5

## English

- Disabled the unverified proximity-based companion guess. Rich Presence now shows only the controlled protagonist unless a reliable follower signal is found.
- Kept the bank balance reader that was corrected in v1.4.4.
- Pause reporting is unchanged; the current Game Master flag also activates on slow-time menus, which are still displayed as paused.
- Updated the app window title to v1.4.5.

## Español (España)

- Desactivada la estimación del acompañante por proximidad, que daba falsos positivos. Rich Presence muestra ahora solo al protagonista controlado hasta disponer de una señal fiable de seguimiento.
- Se conserva la lectura del saldo corregida en v1.4.4.
- La detección de pausa no cambia: el indicador actual de Game Master también se activa en menús que ralentizan el tiempo, que se siguen mostrando como pausa.
- Actualizado el título de la aplicación a v1.4.5.

---

# Patch notes — v1.4.4

## English

- Corrected the bank balance field for the current Game Master layout and resolve it through the live component pool.
- Reduced the companion proximity threshold to 100 game-world units to prevent distant false positives.
- Updated the app window title to v1.4.4.

## Español (España)

- Corregido el campo de lectura del saldo para el diseño actual de Game Master y resuelto mediante el pool de componentes activo.
- Reducido el umbral de proximidad del acompañante a 100 unidades del mundo del juego para evitar falsos positivos a distancia.
- Actualizado el título de la aplicación a v1.4.4.

---

# Patch notes — v1.4.3

## English

- Resolves the bank balance through Game Master's live component pool instead of an absolute address tied to one process session.
- Fixed a bank balance detection error.
- Uses the actor identity field for companion entities while keeping the separate active-player identity field.
- Sets the companion distance threshold to 500 game-world units; the current same-session samples were about 250 units together and 744 units apart.
- Repairs an incomplete local pip installation automatically when starting from RUN.bat.

## Español (España)

- Resuelve el saldo bancario mediante el pool de componentes activo de Game Master, en vez de una dirección absoluta ligada a una sesión.
- Corregido un error en la detección del saldo bancario.
- Usa el campo de identidad de la entidad para detectar acompañantes y mantiene separado el campo del personaje activo.
- Ajusta el umbral del acompañante a 500 unidades del mundo del juego; las muestras de esta sesión fueron unas 250 unidades juntos y 744 separados.
- Repara automáticamente una instalación local incompleta de pip al iniciar con RUN.bat.

---

# Patch notes — v1.4.2

## English

- Increased the companion proximity threshold to 50 game-world units.
- Keeps the independent-position check so reused Game Master transform indices cannot falsely mark distant protagonists as together.
- Preserves active-protagonist-first ordering and compact bank/star line.

## Español (España)

- Aumentado el umbral de proximidad del acompañante a 50 unidades del mundo del juego.
- Se conserva la comprobación de posiciones independientes para evitar que índices de transformación reutilizados marquen juntos a protagonistas lejanos.
- Mantiene primero al protagonista activo y la línea compacta de saldo y estrellas.

---

# Patch notes — v1.4.1

## English

- Fixed a false `Jason & Lucía` result caused by reused position indices in Game Master memory.
- Companion detection now requires an independent position within 25 game-world units.
- Verified solo at approximately 3,002 units and together at approximately 13 units.

## Español (España)

- Corregido el falso `Jason & Lucía` causado por índices de posición reutilizados en la memoria de Game Master.
- La detección del acompañante ahora exige una posición independiente dentro de 25 unidades del mundo del juego.
- Verificado el modo individual a unas 3.002 unidades y juntos a unas 13 unidades.

---

# Patch notes — v1.4.0

## English

- Added the compact bank balance to Discord between the protagonist and wanted stars (`$295k`, `$1.5M`).
- Removed the pursuit duration from the Discord line; the local preview keeps its timer.
- Migrates the saved legacy Discord application ID to the current app ID so the configured app icon is used in voice-channel member lists.
- Keeps the active protagonist first when showing a nearby companion.

## Español (España)

- Añadido el saldo abreviado en Discord entre el personaje y las estrellas (`$295k`, `$1.5M`).
- Quitada la duración de la persecución de la línea de Discord; la vista previa local conserva su temporizador.
- Migra el antiguo ID de aplicación de Discord guardado al ID actual para usar el icono configurado en la lista de participantes de voz.
- Mantiene primero al protagonista activo cuando muestra al acompañante cercano.

---

# Patch notes — v1.3.0

## English

- Detects whether Jason or Lucia is the controlled protagonist using Game Master state.
- Shows the other protagonist as a companion when a matching character entity is nearby.
- Keeps the active protagonist first: `Jason & Lucía` or `Lucía & Jason`.
- Updated the Discord presence, local preview, and release version to v1.3.0.

## Español (España)

- Detecta si Jason o Lucía es el protagonista controlado mediante el estado de Game Master.
- Muestra al otro protagonista como acompañante cuando encuentra cerca una entidad del personaje correspondiente.
- Mantiene primero al personaje activo: `Jason & Lucía` o `Lucía & Jason`.
- Actualizadas la presencia de Discord, la vista previa local y la versión a v1.3.0.

---

# Patch notes — v1.2.0

## English

- Added the live bank balance beside the character placeholder in the local preview and Discord activity.
- Read the balance from Game Master memory without requiring the internal trainer or writing to game memory.
- Verified the balance against controlled changes and a restored save across separate Vodka sessions.
- Updated the source and executable version to v1.2.0.

## Español (España)

- Añadido el saldo bancario en directo junto al marcador provisional del personaje, en la vista local y en la actividad de Discord.
- La lectura sale de la memoria de Game Master; no requiere el trainer interno ni escribe en la memoria del juego.
- Saldo contrastado con cambios controlados y una partida restaurada en distintas sesiones de Vodka.
- Actualizadas la versión del código fuente y del ejecutable a v1.2.0.

---

# Patch notes — v1.1.0

## English

- Added an in-app language selector for English (default) and Spanish (Spain).
- Translated the interface, status messages, and script log into both languages.
- Saved the selected language in the user's AppData configuration so it persists across launches and EXE updates.
- Updated the window title and release version to v1.1.0.
- Expanded the GitHub README with feature descriptions and run/build instructions in English and Spanish.
- Kept the portable single-file EXE build workflow.

## Español (España)

- Añadido un selector de idioma en la aplicación: English (predeterminado) y Español (España).
- Traducidos la interfaz, los estados y el registro del script a ambos idiomas.
- El idioma elegido se guarda en la configuración de AppData y se mantiene al reiniciar o actualizar el EXE.
- Actualizados el título de la ventana y la versión a v1.1.0.
- Ampliado el README de GitHub con las funciones e instrucciones para ejecutar y compilar en inglés y español.
- Se conserva la compilación portable en un único EXE.
