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
