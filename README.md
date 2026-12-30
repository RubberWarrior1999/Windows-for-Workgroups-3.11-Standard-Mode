# Windows for Workgroups 3.11 Standard Mode

**Windows for Workgroups 3.11 en modo estándar de 16 bits sobre 80286 · revisión experimental R5**

[Error 55 en dos VM de arranque simultáneo](bench/RED55.md) · El primer disquete generado incluye ahora PAIRLAB.PY y RED55.TXT para el coordinador del anfitrión. El ajuste de temporización requiere un emulador con control por pasos. Se conserva el instalador DOS.

Rebuild the 286 desktop from your own English installation media. Includes a 16-bit DOS floppy installer, source code, a patch ledger and emulator measurements. No Microsoft or Novell media, firmware, accounts or prebuilt disks are distributed here.

## Para probarlo

1. [Reconstruye el escritorio y los disquetes](docs/INSTALACION.md) con tus copias originales. Los scripts comprueban el contenido de 615 componentes y rechazan entradas inesperadas.
2. [Instala desde DOS en un equipo de prueba](docs/HARDWARE.md) o usa la opción de imagen FAT16 para una VM aislada. Hay juegos de **8 × 1,44 MB**, **10 × 1,2 MB** y **16 × 720 KB**. Elige uno. Arranca tu MS-DOS 6.22, inserta el primer disco y ejecuta `A:\INSTALL.EXE`.
3. Para ampliar una imagen de laboratorio consulta [red y servidor](tools/NETWORK.es.md), [Mail y Schedule+](tools/GROUPWARE.es.md) y [el adaptador propio IPX286](ipx286/USO.es.md).

**Alcance.** El instalador por disquetes entrega el escritorio VGA con teclado y arranque mediante `WIN /S`. El perfil completo de red y trabajo en grupo necesita etapas adicionales. La imagen histórica de 845 archivos se reproduce exactamente solo desde su entrada S99 identificada. Este repositorio no contiene esa imagen. La instalación del juego nuevo se probó con CPU y servicios DOS simulados. El arranque de esos disquetes en hardware físico sigue pendiente de comprobación.

## Ingeniería y resultados

| Recurso | Contenido |
|---|---|
| [Mapa de cambios](docs/OFFSETS.md) · [CSV](docs/offsets.csv) | 228 rangos, direcciones de archivo y segmentos NE, bytes o hashes, ajustes de reubicación |
| [Constructor](build.py) · [receta](recipes/R5.json) | 607 componentes conservados respecto a V6 y ocho revisados |
| [Generador FAT12](floppies.py) · [instalador DOS](floppy/install.c) | Compresión por archivo, discos numerados, descompresión sobre 286 y lectura de comprobación |
| [Validación](docs/RESULTADOS.md) · [matriz](results/MATRIZ-103.csv) | Rendimiento, memoria, límites de la evidencia y cobertura previa |
| [Pruebas](tests/check_dos.py) · [integridad](tests/verify.py) | Instalación simulada, negativos, comprobación de medidas y SHA-256 |

Proyecto independiente de preservación y compatibilidad. Utiliza copias de trabajo, mantén las redes de época aisladas y conserva los originales. El lector [KWAJ](tools/media_readers/kwaj_lgpl.py) incluye su [licencia LGPL-2.1](tools/media_readers/COPYING.LIB). Los programas originales siguen siendo necesarios.
