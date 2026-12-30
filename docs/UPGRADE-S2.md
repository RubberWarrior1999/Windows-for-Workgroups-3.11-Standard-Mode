# Upgrade286 S2

Usa un disco de prueba con una copia íntegra. Consulta [UPGRADE.TXT](../floppy/UPGRADE.TXT) antes de escribir en C. La opción U del instalador propio admite una instalación anterior en `C:\WINDOWS`. Se comprueban los archivos y el formato NE, sin identificar la edición exacta. La ruta de Windows 3.0 es una extensión del proyecto. No hay migración desde Windows 1.x o 2.x.

| Desde DOS limpio en C:\ | Acción |
|---|---|
| `A:\INSTALL.EXE` y luego Y | Instalación limpia |
| U y luego Y | Prepara y verifica los archivos nuevos antes de mover la carpeta antigua a WINOLD |
| R y luego Y | Guarda el Windows nuevo en R5SAVED y devuelve WINOLD a WINDOWS |

Conserva también una copia de CONFIG.SYS y AUTOEXEC.BAT. El cambio de varias carpetas no es atómico frente a un corte de energía. La restauración recupera el árbol anterior de Windows. Los auxiliares, el arranque DOS y la configuración manual se revisan aparte. Reinstala los programas que lo requieran y revisa las seis preferencias admitidas en la guía.

## Arranque y direcciones de archivo

Los [228 rangos históricos](OFFSETS.md) siguen describiendo el R5 base. Al crear los disquetes, `floppies.py` verifica el escritorio y aplica un cambio adicional en WIN.COM. El archivo base se conserva fuera de los disquetes. Usa `--original-switches` para reconstruir los disquetes Upgrade286 anteriores al alias.

| WIN.COM | Valor |
|---|---|
| Entrada R5 SHA-256 | `542940672fb9ba2185bc7a32a52ec4a6ba496199ab533eaa92ebc68862a20ddc` |
| 0x269B a 0x26A0 | `B8 C7 1A E9 E1 00` pasa a `E9 50 F3 90 90 90` |
| Efecto | JMP relativo al mismo manejador 0x19EE que /S, seguido de tres NOP |
| Salida S2 SHA-256 | `0018d2350ed705ffd35fec11e5eed169caef0995d0f2335cdc46ec60c14fd2d4` |
| Sin cambios | Detector de CPU 0x310C, selección automática 0x273E, pruebas de disponibilidad 0x275A |

Desde la carpeta de Windows, `WIN` conserva la detección automática. En un 286 va a Standard. En un 386 o superior da preferencia a Enhanced si se cumplen los requisitos del cargador, memoria y configuración. `WIN /2` y `WIN /S` piden Standard. `WIN /3` pide Enhanced y se rechaza en el 286. El acceso `C:\WFW.BAT` siempre pide Standard. Para TCP/IP lee [la guía de perfiles](TCPIP.md).

## Qué se comprobó

- En 86Box con MS-DOS 6.22, 80286 a 25 MHz y 8 MiB se completó U con los ocho disquetes de 1,44 MB y una instalación completa de WfW 3.1. Duró 828,45 s. Se comprobaron 623 archivos de destino y 613 archivos previos, incluidos 572 en WINDOWS. Era la edición anterior al alias.
- Se arrancó con /S, se crearon los grupos y se probaron Bloc de notas y Calculadora. El /2 anterior falló. En una copia con WIN.COM S2, /2 abrió Standard, se reabrió el documento y se comprobó el Administrador de archivos. R recuperó los 572 archivos originales de Windows. Otro 286 emulado arrancó mediante WIN y WIN /S y rechazó WIN /3.
- El modelo de INT 21h recorrió el juego final de 1,44 MB. En instalación limpia comprobó 623 archivos, cancelación, conflicto y datos dañados. En actualización y restauración se usaron dos árboles completos de Windows 3.11 y WfW 3.1, y perfiles reducidos de 3.0a y 3.1 con componentes originales y configuración de prueba.
- El detector y los saltos del cargador se ejercitaron con [check_modes.py](../tests/check_modes.py). Quedan pendientes el arranque Enhanced en 386, repetir los ocho discos S2 en 86Box desde el principio y usar disqueteras físicas. Los resultados históricos Strict y Performance pertenecen a sus perfiles anteriores.
