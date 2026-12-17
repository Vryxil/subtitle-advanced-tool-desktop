# Subtitle Advanced Tool — Escritorio

Aplicación de escritorio **Qt 6 / PySide6 para Arch Linux** que extrae, convierte, limpia y estandariza
subtítulos. Es la versión gráfica de la herramienta original en Bash (`legacy/`, sin modificar) y usa
exactamente sus mismas reglas de procesamiento. La interfaz está en **español e inglés** (se detecta el
idioma del sistema; se puede cambiar en *Ajustes* y se recuerda).

## Funciones
* **Extraer subtítulos** de MKV (pistas con ID, idioma, códec, nombre y tipo; copia sin recodificar con
  `ffmpeg -c copy`; extensión según códec; episodio detectado con la expresión regular original; nombres
  de salida editables).
* **Procesar subtítulos** `.srt .vtt .ssa .ass` con operaciones encadenadas: **Convertir a ASS**,
  **Ass-purifier**, **Estilos estandarizados**, **Limpieza SDH** (cada paso usa el resultado del anterior).
  Vista previa (simulación) de los cambios.
* **Lotes**: muchos archivos o carpetas (recursivo opcional, arrastrar y soltar, orden natural); modo
  *global* (un pipeline para todos) o *individual* (un pipeline por archivo); los incompatibles se avisan
  antes de ejecutar.
* **Cola de trabajos** con estado por trabajo, progreso global, detalles, cancelar, reintentar fallidos.
  Un archivo que falla no detiene el resto. El progreso no medible se muestra como indicador de actividad,
  nunca como porcentaje inventado.
* **Perfiles** en JSON (orden de operaciones, regla de pistas, carpeta de salida): crear, renombrar,
  editar, duplicar, eliminar, aplicar. Se incluyen cuatro: *Anime ASS Cleanup*, *SDH Cleanup*, *Full
  Subtitle Processing*, *Extraction Only*.
* **Interfaz renovada**: barra lateral con categorías, Inicio con arrastrar y soltar que abre la herramienta adecuada (MKV → extracción, subtítulos → procesamiento, mezcla → lotes), acciones rápidas, pipeline visual, opciones avanzadas plegables, barra de actividad con registro y avisos. Detalles en `docs/UI_REDESIGN.md`.
* **No** incluye *S-fix* ni *Fix Punctuation* (excluidos a propósito).

## Protección de tus archivos
Los originales **nunca se modifican, mueven ni borran** (se trabaja sobre copias temporales; el MKV solo
se lee). Los archivos de salida existentes **nunca se sobrescriben** (se añade `(2)`, `(3)`…). Los
temporales se eliminan siempre. Carpeta de salida por defecto: `~/Subtitle-Advanced-Tool`.

## Instalación (Arch Linux)
```bash
yay -S python-pysubs2            # solo está en el AUR
git clone https://github.com/Vryxil/subtitle-advanced-tool-desktop.git && cd subtitle-advanced-tool-desktop
./packaging/arch/build.sh        # genera el paquete y ejecuta makepkg -sfi
```
Dependencias: `python`, `pyside6`, `ffmpeg`, `mkvtoolnix-cli`, `python-pysubs2` (AUR). Comprobación:
`subtitle-advanced-tool --check-deps`. Más detalle en [docs/INSTALL.md](docs/INSTALL.md).

## Uso rápido
*Extraer subtítulos* → añade el MKV → marca la pista → revisa el nombre → *Extraer*. Para limpiar
archivos existentes: *Procesar subtítulos*. Para muchos archivos: *Procesamiento por lotes*; el avance se ve
en *Cola de trabajos*. Registro: `~/.local/state/subtitle-advanced-tool/subtitle-advanced-tool.log`.

## Diferencias con la versión CLI
No borra el archivo original tras convertir; no sobrescribe subtítulos ni salidas existentes; orden
ascendente por defecto (el original ordenaba el episodio más alto primero; hay una opción para volver a
ese orden); sin S-fix ni Fix Punctuation; varias pistas de un MKV se nombran `<episodio>.<idioma>.<ext>`.

## Qué está verificado y qué no
Ver [docs/TESTING.md](docs/TESTING.md). En resumen: el backend y la lógica de la GUI pasan sus pruebas
automáticas (con ffmpeg real); **PySide6 real, pysubs2 real, mkvmerge real y `makepkg` no pudieron
probarse** en el entorno de desarrollo y deben comprobarse en Arch.

Licencia MIT.
