## 🌐 Sitio web oficial

Probá Subtitle Advanced Tool directamente desde tu navegador:

🔗 **[Abrir Subtitle Advanced Tool](https://subtitle-advanced-tool.netlify.app/)**

# Subtitle Advanced Tool — Desktop

Aplicación de escritorio **Qt 6 / PySide6 para Linux** (paquetes para Arch Linux, Debian/Ubuntu y Fedora), enfocada en **subtítulos de anime y flujos de limpieza de fansubs**. Está pensada para extraer pistas de subtítulos de releases de anime en MKV, limpiar y estandarizar estilos ASS/SSA y procesar lotes de subtítulos de forma consistente. También admite archivos SRT y VTT para conversión y limpieza.

Es la versión gráfica de la herramienta original en Bash (`legacy/`, sin modificar) y conserva sus operaciones de procesamiento de subtítulos.

> Idiomas de la interfaz: **español e inglés** (se detecta el idioma del sistema en el primer inicio; se puede cambiar en *Ajustes*, aplicar en el momento y recordar).

## Enfoque: anime y fansubs

El caso de uso principal es la **preparación de subtítulos de anime y el mantenimiento de fansubs**: extraer pistas de episodios MKV, limpiar archivos ASS/SSA, aplicar estilos consistentes y ejecutar procesamientos repetibles sobre temporadas o lotes de releases. También sirve para otros proyectos de subtítulos, pero los flujos de anime y fansub son el objetivo principal.

## Capturas de pantalla

### Pantalla principal
![Pantalla principal](docs/screenshots/dashboard.png)

### Extracción de subtítulos
![Extracción de subtítulos](docs/screenshots/extraction.png)

### Procesamiento y limpieza de fansubs
![Procesamiento de subtítulos](docs/screenshots/processing.png)

### Cola de trabajos
![Cola de trabajos](docs/screenshots/queue.png)

## Funciones

| Área | Qué permite hacer |
|---|---|
| **Extraer subtítulos** | Seleccionar uno o varios MKV (o arrastrarlos junto con carpetas), ver todas las pistas (ID, idioma, códec, nombre y tipo), marcar las que se quieren extraer y editar el nombre de cada archivo. Los streams se *copian* con `ffmpeg -c copy`, nunca se recodifican. Extensión según códec (ASS/SSA→`.ass`, PGS→`.sup`, VobSub→`.sub`, SubRip/SRT→`.srt`, otros→`.srt`). El número de episodio se detecta con la expresión regular original y se puede corregir manualmente. |
| **Procesar subtítulos** | Ejecutar operaciones encadenadas sobre archivos `.srt .vtt .ssa .ass`. Los formatos que no son ASS se convierten automáticamente a ASS antes del primer paso de limpieza. Incluye información del archivo, vista previa del destino y una **previsualización de cambios** (líneas antes/después de cada paso). |
| **Operaciones** (encadenables, cada paso alimenta al siguiente) | **Extraer subtítulo** · **Convertir a ASS** · **Ass-purifier** · **Standardized Styles** · **SDH Cleanup** — las reglas se mantienen de la herramienta original. |
| **Procesamiento por lotes** | Muchos archivos o carpetas (búsqueda recursiva opcional, orden natural y arrastrar y soltar). Modo *Global*: una cadena de operaciones para todos. Modo *Individual*: una cadena por archivo. Los archivos incompatibles se detectan antes de ejecutar y se omiten con un informe; nunca desaparecen silenciosamente. |
| **Cola de trabajos** | Estado por tarea (Pendiente, Analizando, Extrayendo, Procesando, Completado, Fallido o Cancelado), progreso general, detalles y salida técnica, cancelar tareas, reintentar fallidas, limpiar terminadas, abrir carpeta de salida y visor de registros. Un archivo fallido no detiene los demás. |
| **Perfiles** | Cadenas de operaciones guardadas en JSON (orden, regla de selección de pistas y carpeta de salida). Permite crear, renombrar, editar, duplicar, eliminar y aplicar perfiles al lote. Se crean cuatro perfiles iniciales: *Anime ASS Cleanup*, *SDH Cleanup*, *Full Subtitle Processing* y *Extraction Only*. |
| **Inicio / Ajustes** | Pantalla principal con arrastrar y soltar que abre la herramienta adecuada (MKV → extracción, subtítulos → procesamiento, mezcla → lotes), acciones rápidas, contadores y trabajos recientes; idioma, tema oscuro/claro, carpetas predeterminadas de salida y temporales, trabajos paralelos (1–4), notificaciones, comprobación de dependencias y visor de registros. |

### Tus archivos están protegidos

* Los originales (MKV y subtítulos) **nunca se modifican, mueven ni eliminan**. Los subtítulos se copian a una carpeta temporal privada y cada paso escribe un archivo temporal nuevo. Los MKV solo se abren para lectura mediante `ffmpeg`/`mkvmerge`.
* Los archivos de salida existentes **nunca se sobrescriben**: se agrega un número (`05.ass` → `05 (2).ass`), incluso entre dos trabajos del mismo lote. La escritura es atómica (archivo `.part` oculto y publicación sin sobrescritura).
* Las carpetas temporales se eliminan después de cada trabajo, incluso si falla o se cancela (se pueden conservar para diagnóstico); los restos de una ejecución interrumpida se limpian al iniciar la aplicación.
* Carpeta de salida predeterminada: `~/Subtitle-Advanced-Tool` (igual que la herramienta original). Se puede cambiar globalmente, por ejecución, por perfil o elegir “junto al archivo de origen”.

### Funciones deliberadamente excluidas

*S-fix* y *Fix Punctuation* **no forman parte de esta aplicación** (no aparecen en la interfaz, lotes, perfiles ni menús; los perfiles que las mencionen son rechazados).

## Instalación

La aplicación es Python puro sobre Qt 6 (PySide6). Todos los paquetes usan el PySide6, ffmpeg y MKVToolnix de la propia distribución; no se incluye nada y no se genera ningún binario independiente. Los nombres de los paquetes **no** son iguales en todas las distribuciones: mirá la tabla de abajo.

| Distribución | Formato | Script de construcción | Verificado en |
|---|---|---|---|
| Arch Linux | `.pkg.tar.zst` | `packaging/arch/build.sh` | empaquetado existente, sin cambios |
| Debian / Ubuntu | `.deb` | `packaging/deb/build.sh` | Debian 13, Ubuntu 26.04 LTS |
| Fedora | `.rpm` | `packaging/rpm/build.sh` | Fedora 44, Fedora 45 |
| Cualquier otra | desde el código fuente | — | ver [docs/INSTALL.md](docs/INSTALL.md) |

Los archivos `.deb` y `.rpm` se construyen desde este repositorio y están adjuntos al [release v2.0.0](https://github.com/Vryxil/subtitle-advanced-tool-desktop/releases/tag/v2.0.0) (un `.deb` para Debian 13 / Ubuntu 26.04, y los RPM de la aplicación y de `python3-pysubs2` para Fedora 45; los pasos de instalación están en [docs/INSTALL.md](docs/INSTALL.md)). No están firmados y todavía no hay RPM para otras versiones de Fedora ([docs/RELEASING.md](docs/RELEASING.md) explica cómo se generan los assets de un release). Las distribuciones o versiones que no figuran arriba no se probaron; Ubuntu 24.04 y Debian 12 no pueden usar el `.deb` (sus repositorios no tienen PySide6 ni pysubs2).

### Arch Linux

```bash
# 1. pysubs2 está en AUR, no en los repositorios oficiales:
yay -S python-pysubs2          # o cualquier ayudante AUR / instalación manual del paquete AUR

# 2. compilar e instalar el paquete (instala pyside6, ffmpeg y mkvtoolnix-cli desde repos oficiales)
git clone https://github.com/Vryxil/subtitle-advanced-tool-desktop.git && cd subtitle-advanced-tool-desktop
./packaging/arch/build.sh      # crea el tarball de fuentes y ejecuta makepkg -sfi
```

`packaging/arch/PKGBUILD-bin` es la receta de un paquete estilo AUR que reempaqueta el `.pkg.tar.zst` del release; este repositorio no puede saber si está publicado actualmente en AUR.

### Debian / Ubuntu (`.deb`)

```bash
git clone https://github.com/Vryxil/subtitle-advanced-tool-desktop.git && cd subtitle-advanced-tool-desktop
sudo apt install build-essential debhelper dh-python pybuild-plugin-pyproject python3-all python3-setuptools python3-wheel
packaging/deb/build.sh
sudo apt install ./packaging/deb/build/subtitle-advanced-tool_2.0.0-1_all.deb   # apt instala las dependencias
```

Si ya tenés el `.deb`, alcanza con el último comando. Para desinstalar: `sudo apt remove subtitle-advanced-tool`. Detalles: [packaging/deb/README.md](packaging/deb/README.md).

### Fedora (`.rpm`)

`pysubs2` **no** está en los repositorios de Fedora, así que el repositorio también lo construye como un pequeño RPM complementario (versión original de PyPI, descargada desde una URL fija y rechazada si su SHA-256 no coincide):

```bash
git clone https://github.com/Vryxil/subtitle-advanced-tool-desktop.git && cd subtitle-advanced-tool-desktop
sudo dnf install rpm-build python3-devel pyproject-rpm-macros desktop-file-utils python3-setuptools python3-wheel
packaging/rpm/build-pysubs2.sh      # python3-pysubs2
packaging/rpm/build.sh              # subtitle-advanced-tool
sudo dnf install packaging/rpm/build/python-pysubs2/RPMS/noarch/python3-pysubs2-*.noarch.rpm \
                 packaging/rpm/build/subtitle-advanced-tool/RPMS/noarch/subtitle-advanced-tool-*.noarch.rpm
```

Para desinstalar: `sudo dnf remove subtitle-advanced-tool`. El paquete complementario `python3-pysubs2` queda instalado; si ningún otro programa lo necesita, también podés quitarlo con `sudo dnf remove python3-pysubs2`. Los RPM se construyen por cada versión de Fedora. RHEL, Rocky Linux, AlmaLinux y openSUSE **no** se probaron. Detalles: [packaging/rpm/README.md](packaging/rpm/README.md).

### Desde el código fuente

Requisitos: Python ≥ 3.10, PySide6, pysubs2 ≥ 1.8, y `ffmpeg` y `mkvmerge` en el `PATH`.

```bash
# instalá las dependencias desde tu distribución (tabla de abajo) y luego:
PYTHONPATH=src python3 -m subtitle_advanced_tool            # ejecutar desde el árbol de fuentes
# o, si la distribución no tiene paquetes de PySide6/pysubs2, en un entorno virtual (PyPI):
python3 -m venv .venv && .venv/bin/pip install . && .venv/bin/subtitle-advanced-tool
```

Detalles, desinstalación y opciones desde el código fuente: [docs/INSTALL.md](docs/INSTALL.md).

### Dependencias

| Dependencia | Arch Linux | Debian 13 / Ubuntu 26.04 | Fedora 44 / 45 | Uso |
|---|---|---|---|---|
| Python ≥ 3.10 | `python` | `python3` | `python3` | ejecución |
| PySide6 (Qt 6) | `pyside6` | `python3-pyside6.qtcore` `.qtgui` `.qtwidgets` `.qtsvg` | `python3-pyside6` | interfaz gráfica |
| ffmpeg | `ffmpeg` | `ffmpeg` | `ffmpeg-free` (o `ffmpeg` de RPM Fusion) | copia de streams y conversión a ASS |
| mkvmerge | `mkvtoolnix-cli` | `mkvtoolnix` | `mkvtoolnix` | lectura de pistas MKV (`mkvmerge -J`) |
| pysubs2 ≥ 1.8 | `python-pysubs2` **(AUR)** | `python3-pysubs2` | **no está en los repositorios** (RPM complementario de arriba) | motor ASS (purificación / estilos / SDH) |

`subtitle-advanced-tool --check-deps` muestra las dependencias instaladas; la misma tabla está en *Ajustes*. Ambos muestran el nombre del paquete de **Arch** en la sugerencia de instalación, sea cual sea tu distribución; usá la tabla de arriba.

## Uso

Iniciá **Subtitle Advanced Tool** desde el menú de aplicaciones o ejecutá `subtitle-advanced-tool [archivos…]` (los archivos indicados por consola abren la página *Lotes*). Opciones: `--version`, `--check-deps`, `--lang es|en`.

**Extraer subtítulos de un episodio de anime:** *Extraer subtítulos* → agregar el MKV → marcar la pista → revisar el nombre del archivo → *Extraer pistas seleccionadas*. Activá *Procesar los subtítulos extraídos después* para encadenar los pasos de limpieza.

**Limpiar subtítulos de un fansub:** *Procesar subtítulos* → agregar archivos ASS/SSA → elegir las operaciones y su orden → *Previsualizar cambios* (opcional) → *Iniciar procesamiento*.

### Guía de lotes

1. Abrí *Procesamiento por lotes* y agregá archivos o carpetas (marcá *Buscar en subcarpetas* si corresponde). Los archivos se ordenan naturalmente (`Episode 2` antes que `Episode 10`; en *Ajustes* se puede cambiar al orden descendente original).
2. Elegí **Global** (una cadena para todo) o **Individual** (seleccionar archivos y editar su cadena). Los MKV necesitan primero *Extraer subtítulo*; ese paso se omite automáticamente para archivos de subtítulos.
3. Elegí qué pistas extraer de los MKV: *primera*, *todas* o *por idioma* (`eng, spa`).
4. La tabla muestra la cadena resultante de cada archivo y si está **Listo** o por qué es incompatible. *Iniciar lote* agrega los compatibles a la cola; el resto aparece en un informe.
5. Seguí el progreso en *Cola de trabajos*. No se puede medir el progreso de extracción/conversión, por lo que esos pasos muestran un indicador de actividad en lugar de un porcentaje inventado.

### Guía de perfiles

*Perfiles* → **Nuevo** (o duplicar uno) → definir nombre, operaciones y orden, regla de pistas y carpeta de salida → **Guardar cambios**. **Aplicar al lote** lo carga en la página de lotes (cadena global o archivos seleccionados en modo individual); la página *Procesar* también puede cargar los pasos de limpieza de un perfil. Los perfiles son datos simples en `~/.config/subtitle-advanced-tool/profiles.json`; nada de su contenido se ejecuta.

## Solución de problemas

| Problema | Solución |
|---|---|
| Diálogo “Falta una dependencia” | Instalá el paquete indicado (ver tabla); *Ajustes → Dependencias → Comprobar de nuevo*. |
| `python-pysubs2` no aparece con `makepkg -s` | Está solo en AUR: instalalo primero (paso 1). |
| `nothing provides python3dist(pysubs2)` en `dnf` | Fedora no incluye pysubs2: construí e instalá el RPM de `packaging/rpm/build-pysubs2.sh` junto con el de la aplicación (ver *Fedora*). |
| `apt` dice que `python3-pyside6.qtcore` / `python3-pysubs2` “no se puede instalar” | Ubuntu 24.04 y Debian 12 no tienen esos paquetes; usá la opción *Desde el código fuente* con un entorno virtual. |
| Falla un trabajo | En *Cola de trabajos*, seleccioná la tarea para ver el error, los pasos y la salida de ffmpeg/mkvmerge; revisá *Ajustes → Ver registro*. Archivo: `~/.local/state/subtitle-advanced-tool/subtitle-advanced-tool.log`. |
| “Subtítulo basado en imágenes (PGS/VobSub)” | Se pueden extraer `.sup/.sub`, pero no convertir ni limpiar porque son imágenes. |
| “La limpieza no dejó líneas de subtítulos” | Los pasos elegidos eliminaron todo el contenido; no se escribe ningún archivo y el original queda intacto. |
| No aparecen iconos en la barra lateral | Instalá el soporte SVG de Qt (`qt6-svg`, normalmente incluido como dependencia de `pyside6`). |
| Restablecer ajustes | Cerrá la aplicación y eliminá `~/.config/subtitle-advanced-tool/settings.json`. Un `profiles.json` dañado se renombra como `profiles.json.corrupt-<time>` y se restauran los perfiles predeterminados. |

## Diferencias con la versión CLI original

* Interfaz gráfica en lugar de menús `fzf`; múltiples archivos, cola de trabajos, perfiles y lotes.
* **Los originales nunca se modifican ni eliminan.** La CLI sobrescribía subtítulos y *eliminaba* el archivo de origen después de convertirlo a ASS; la aplicación de escritorio solo genera archivos nuevos.
* Las salidas existentes nunca se sobrescriben (la CLI podía reemplazarlas).
* Los archivos se ordenan naturalmente de menor a mayor por defecto; la CLI mostraba primero el episodio más alto (disponible como ajuste).
* Se eliminaron S-fix y Fix Punctuation.
* Varias pistas de un mismo MKV reciben nombres `<episodio>.<idioma>.<ext>` para evitar colisiones.
* El script original se conserva en `legacy/` como referencia y como base para las pruebas de equivalencia.

## Desarrollo

```bash
python -m unittest discover -s tests          # suite completa (sin pantalla ni red)
QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -p "test_gui_smoke_real_qt.py" -v   # Qt real
PYTHONPATH=src python -m subtitle_advanced_tool   # ejecutar desde el código fuente (requiere PySide6 y pysubs2)
```

Construcción de los paquetes de distribución: [packaging/README.md](packaging/README.md) (Arch, `.deb`, `.rpm`); generación de los assets de un release: [docs/RELEASING.md](docs/RELEASING.md).

Arquitectura, módulos y decisiones de diseño: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). Auditoría de la herramienta original: [docs/AUDIT.md](docs/AUDIT.md). Qué demuestran las pruebas y qué no: [docs/TESTING.md](docs/TESTING.md).

## Licencia

MIT — ver [LICENSE](LICENSE). Herramienta original de línea de comandos © 2026 Vryxil.
