# Windows for Workgroups 3.11 Standard Mode

**Windows for Workgroups 3.11 en modo estándar de 16 bits sobre 80286 · revisión experimental R5**

**[Upgrade286 S3 · sonido y disquete EXTRAS](docs/S3.md)**

* El primer disquete prepara el sonido de inicio de Windows para Sound Blaster 1.5. Antes de instalar pulsa **A** para cambiar los recursos o **A y N** si no hay una tarjeta compatible.
* [SVGA286 R4](svga286/README.md) incluye los parches MS17 para ET4000AX y BL22 para GD5428. [EXTRAS](extras/EXTRAS.TXT) permite instalar vídeo o WEB286 por separado desde DOS y recuperar VGA.
* [TCP286 ISA](tcp286-isa/README.md) reúne cinco perfiles de red probados en emulación y conserva la restauración mediante RETURN.BAT. [WEB286 3](docs/WEB286.md) necesita la pasarela moderna en una red aislada.

**Referencias de S2.** [Modos y offsets de WIN.COM](docs/UPGRADE-S2.md) · [TCP/IP opcional y WEB286](docs/TCPIP.md) · [Clientes Win16](docs/CLIENTES.md) · [WEB286 3, navegación de texto en el 286](docs/WEB286.md)

Consulta [actualización y recuperación](floppy/UPGRADE.TXT) antes de empezar. Desde la raíz de C bajo DOS limpio, ejecuta `A:\INSTALL.EXE` y elige U para migrar Windows 3.x, R para restaurarlo o Y para instalar en limpio. Trabaja sobre una copia del disco. Esta variante cambia el instalador del proyecto. No modifica SETUP de Microsoft.

Se conserva la instalación anterior completa en `C:\WINOLD` y se migran hasta seis preferencias. Los programas, sus grupos, la red y los controladores previos requieren revisión manual. Se admiten solo los perfiles descritos en la guía. Para probar el instalador sin modificar una copia de Windows, ejecuta `python tests/check_upgrade.py <directorio-de-disquetes> <copia-de-WINDOWS>` con Unicorn. El banco representa las llamadas DOS en memoria.

[Error 55 en dos VM de arranque simultáneo](bench/RED55.md) · El primer disquete generado incluye PAIRLAB.PY y RED55.TXT para el coordinador del anfitrión. El ajuste de temporización requiere un emulador con control por pasos.

Rebuild the 286 desktop from your own English installation media. Includes a 16-bit DOS floppy installer, source code, a patch ledger and emulator measurements. No Microsoft or Novell media, firmware, accounts or prebuilt disks are distributed here.

## Para probarlo

1. [Reconstruye el escritorio y los disquetes](docs/INSTALACION.md) con tus copias originales. Los scripts comprueban el contenido de 615 componentes y rechazan entradas inesperadas.
2. [Instala desde DOS en un equipo de prueba](docs/HARDWARE.md) o usa la opción de imagen FAT16 para una VM aislada. Hay juegos de **8 × 1,44 MB**, **10 × 1,2 MB** y **16 × 720 KB**. Elige uno. Arranca tu MS-DOS 6.22, inserta el primer disco y ejecuta `A:\INSTALL.EXE`.
3. Para ampliar una imagen de laboratorio consulta [red y servidor](tools/NETWORK.es.md), [Mail y Schedule+](tools/GROUPWARE.es.md) y [el adaptador propio IPX286](ipx286/USO.es.md).

**Alcance.** El instalador por disquetes entrega el escritorio VGA con teclado y arranque mediante `WIN /S`. El perfil completo de red y trabajo en grupo necesita etapas adicionales. La imagen histórica de 845 archivos se reproduce exactamente solo desde su entrada S99 identificada. Este repositorio no contiene esa imagen. Se probó la actualización desde WfW 3.1 en un 286 emulado y el juego final en un modelo DOS. Los archivos de entrada de S2 y S3 conservan 614 de los 615 componentes R5 y añaden el alias /2 en WIN.COM. El arranque de esos disquetes en hardware físico sigue pendiente de comprobación.

## Ingeniería y resultados

| Recurso | Contenido |
|---|---|
| [Mapa de cambios](docs/OFFSETS.md) · [CSV](docs/offsets.csv) | 228 rangos, direcciones de archivo y segmentos NE, bytes o hashes, ajustes de reubicación |
| [Constructor](build.py) · [receta](recipes/R5.json) | 607 componentes conservados respecto a V6 y ocho revisados |
| [Generador FAT12](floppies.py) · [instalador DOS](floppy/install.c) | Compresión por archivo, discos numerados, descompresión sobre 286 y lectura de comprobación |
| [Validación](docs/RESULTADOS.md) · [matriz](results/MATRIZ-103.csv) | Rendimiento, memoria, límites de la evidencia y cobertura previa |
| [Pruebas](tests/check_dos.py) · [integridad](tests/verify.py) | Instalación simulada, negativos, comprobación de medidas y SHA-256 |

Proyecto independiente de preservación y compatibilidad. Utiliza copias de trabajo, mantén las redes de época aisladas y conserva los originales. El lector [KWAJ](tools/media_readers/kwaj_lgpl.py) incluye su [licencia LGPL-2.1](tools/media_readers/COPYING.LIB). Los programas originales siguen siendo necesarios.
