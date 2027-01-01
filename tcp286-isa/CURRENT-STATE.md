# TCP286 ISA · alcance de las pruebas

La revisión RETURN crea `C:\TCP286\RETURN.BAT` durante la instalación en Windows. Para el disco base anterior véase [TCP/IP](../docs/TCPIP.md). Para el disquete actual véase [la receta reproducible](BUILD.md).

| Adaptador | Controlador | Evidencia en 86Box |
|---|---|---|
| NE1000 | NE1000.DOS | Tráfico de laboratorio en la revisión inicial |
| NE2000 | NE2000.DOS | Tráfico de laboratorio en la revisión inicial |
| 3Com 3C509B | ELNK3.DOS | Tráfico de laboratorio en la revisión inicial |
| 3Com 3C503 | ELNKII.DOS | Pareja 024, comunicación y restauración |
| WD8003E | SMCMAC.DOS | Pareja 024, comunicación y restauración |
| Intel EtherExpress 16 y 3Com 3C507 | EXP16.DOS y ELNK16.DOS | Pareja 022, configuración y restauración únicamente |

En 024 se usaron dos 286 independientes de 12,5 MHz y 8 MiB. Se verificaron las IP estáticas por tráfico aislado, una respuesta HTTP de 220 bytes y la restauración de CONFIG.SYS y AUTOEXEC.BAT en ambas máquinas. Se usó el cliente de demostración. La tabla de navegación moderna de WEB286 3 pertenece a otro banco.

La revisión RETURN conserva los 42 archivos de carga de la edición unificada anterior. Cambian SETUP.EXE y LEEME.TXT. Se verificaron 66 casos de lógica del instalador. La reconstrucción del disquete en esta revisión produjo el SHA-256 de BUILD.md. Las dos placas i82586 siguen experimentales. No hay certificación física.
