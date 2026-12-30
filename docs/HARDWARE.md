# Instalación del escritorio R5 en un 80286

**Prueba experimental para un equipo de reserva.** El instalador se ha ejecutado con la CPU y los servicios de disco simulados. Quedan por verificar una disquetera real, la BIOS, el arranque y los controladores de una máquina física. Usa un disco duro de prueba con copia de seguridad. No hace falta que el disco tenga la geometría de la imagen de laboratorio.

## Actualización y restauración en Upgrade286 S2

Antes de arrancar, crea una copia completa del disco y lee UPGRADE.TXT del primer disquete. Para actualizar, deja la instalación anterior en C:\WINDOWS, arranca DOS limpio en C:\ y ejecuta A:\INSTALL.EXE. Pulsa U e Y. Lee los discos en el orden indicado. Revisa CONFIG.R5 y la configuración de DOS, reinicia y ejecuta C:\WFW.BAT. Para recuperar Windows desde DOS usa el mismo disquete, pulsa R e Y, y revierte manualmente los cambios de arranque que hayas realizado.

Los requisitos de carpetas vacías y la tecla Y inicial de los pasos 2 a 4 se aplican solo a una instalación limpia. La actualización guarda la instalación previa en WINOLD y traslada preferencias seleccionadas. Si existía C:\NET, la nueva red se prepara en C:\R5NET y necesita revisión manual antes de configurarla.

## Elegir un solo juego

La sección `[disks]` de `SETUP.INF` del primer disquete inglés original identifica ocho discos de 1,44 MB. R5 conserva ese número en 3½″ HD mediante compresión DEFLATE por archivo. La distribución, el contenido y el instalador son propios del proyecto. Los discos originales de Microsoft no se mezclan con éstos.

| Directorio | Unidad compatible | Disquetes |
|---|---|---:|
| 1440K | 3½″ HD, 80 pistas, 2 caras, 18 sectores | 8 |
| 1200K | 5¼″ HD, 80 pistas, 2 caras, 15 sectores | 10 |
| 720K | 3½″ DD, 80 pistas, 2 caras, 9 sectores | 16 |

1. Si partes del código, genera las imágenes siguiendo INSTALACION.md. Si ya tienes un juego, comprueba su SHA256SUMS.txt. Elige disquetes de la densidad apropiada. Cada archivo WFWnn.IMG es una **imagen completa** de un disquete de datos FAT12. Grábala sector por sector con una herramienta de escritura de imágenes, exclusivamente sobre disquetes de destino prescindibles. Activa la verificación de lectura. Copiar el propio archivo IMG dentro de un disquete no sirve. También puedes seleccionar las imágenes en un emulador de disquetera compatible.
2. Prepara un 286 con VGA, teclado, memoria extendida y un disco C: local con MS-DOS 6.22 funcionando. Para la primera prueba recomiendo 4 u 8 MiB de RAM y al menos 32 MiB libres en FAT16. Los ensayos anteriores de 2 MiB fueron en emulación. Reserva más espacio si tu volumen tiene clústeres grandes. Se necesitan rutas nuevas C:\WINDOWS, C:\NET, C:\TEMP y los nombres libres C:\GRPINIT.EXE, C:\WFW.BAT y C:\CONFIG.R5. Usa una instalación DOS limpia, sin Windows previo ni red activa. Guarda una copia recuperable de la instalación DOS.
3. **Arranca desde el disco duro**. Inserta WFW01 en A: y ejecuta desde el indicador de DOS

```dos
A:\INSTALL.EXE
```

4. Pulsa Y para iniciar. El programa se mantiene en memoria. Cuando pida R5D02.PAK, inserta WFW02 y pulsa Intro. Continúa en orden, sin reiniciar ni ejecutar INSTALL de nuevo. Esc interrumpe en los cambios de disco. Espera el mensaje final **Files verified**. El instalador crea archivos nuevos, verifica longitud y CRC-32 y vuelve a leer cada archivo. Si falla, conserva el mensaje, revisa espacio y medios y restaura la copia limpia antes de reintentar. Una interrupción puede dejar archivos parciales.
5. Retira el último disquete. Revisa `TYPE C:\CONFIG.R5`. Integra lo necesario en C:\CONFIG.SYS mediante el editor DOS, conservando tu configuración de arranque. Usa una sola instancia de HIMEM.SYS compatible con el 286. Evita EMM386. El ejemplo para la configuración mínima es

```dos
DEVICE=C:\WINDOWS\HIMEM.SYS
FILES=60
BUFFERS=10
LASTDRIVE=Z
```

6. Reinicia desde C:, comprueba la memoria extendida con MEM y ejecuta `C:\WFW.BAT`. Ese lote prepara PATH y TEMP y abre `WIN /S`. El primer arranque usa NOMOUSE.DRV y se maneja con teclado. GRPINIT crea los grupos Main, Accessories y Network mediante DDE y retira su entrada de inicio. Comprueba C:\GRPINIT.LOG, crea y vuelve a abrir un documento en Bloc de notas, sal de Windows, vuelve a entrar y comprueba los grupos y el documento.
7. Si Windows falla, vuelve al arranque DOS guardado. El instalador deja intactos el arranque, CONFIG.SYS, AUTOEXEC.BAT, las particiones, la fecha y la hora del equipo. Para revertir todos los archivos usa la copia previa.

El juego instala 615 componentes del escritorio (614 idénticos a R5 y WIN.COM S2), los cuatro INI iniciales, el inicializador de grupos, un archivo de TEMP y dos archivos de ayuda para DOS. MS-DOS se aporta aparte. La red, el servidor, Mail y Schedule+ requieren configuración adicional. No se incluyen cuentas ni perfiles de red preconfigurados. Las herramientas de preparación de red del repositorio son para copias de imágenes de laboratorio, nunca para escribir en un disco físico.
