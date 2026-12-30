# Qué se verificó en R5

## Ingeniería de instalación

La expansión de los originales produjo 1.192 archivos. Dos construcciones locales coincidieron en el disco V6, el disquete SYS, el escritorio R5 y las 34 imágenes FAT12 repartidas entre tres formatos. Referencia de generación en Windows x64 con Python 3.14.7, zlib 1.3.1.zlib-ng, NASM 2.16.03 y Open Watcom. El constructor reprodujo además el hash del disco completo a partir de S99. La DLL propia IPX286 y su auxiliar IX286SRV se recompilaron y coincidieron con los del perfil integrado.

| Formato | Imágenes | Archivos recuperados | INSTALL.EXE |
|---|---:|---:|---:|
| 1440 KiB | 8 | 623/623 | 26.715 bytes |
| 1200 KiB | 10 | 623/623 | 26.775 bytes |
| 720 KiB | 16 | 623/623 | 26.955 bytes |

El generador vuelve a leer las FAT12 y descomprime de manera independiente. El ensayo [check_dos.py](../tests/check_dos.py) carga el ejecutable MZ compilado, aplica sus reubicaciones, ejecuta instrucciones de 16 bits con Unicorn y responde a un subconjunto de INT 21h con archivos en memoria. Comprueba cambios de disco, SHA-256 de cada destino, cancelación antes de crear directorios, colisión con un archivo existente y corrupción del primer flujo. Los tres tamaños pasaron los cuatro casos. La simulación no reproduce los tiempos de la disquetera, la implementación real de DOS ni todas las restricciones ISA del 286. El instalador puede dejar archivos parciales tras un error. Falta una instalación completa con arranque desde estos juegos en un equipo físico.

## Evidencia anterior del perfil integrado

- [Strict revisado](../results/STRICT-R5-CLOSURE.csv) cubre seis configuraciones de 2, 4 y 8 MiB a 12,5 y 25 MHz. Se registraron 26 cierres mixtos, 858 observaciones intermedias, 104 reentradas y 56 pruebas de presión. Al cierre GDI conservó un único bloque libre de 10.434 bytes. [Comparación con R3 y R4](../results/MEMORY-R345.csv). R4 dejaba 14 huecos y su mayor bloque medía 4.078 bytes. En otro cliente quedaron cuatro huecos tras el repintado y un máximo de 10.754 bytes, 60 menos que en R4. La fragmentación depende de la carga.
- La primera variante con 376 entradas retuvo 136 bytes después del repintado. Se eligieron 391. En 25 MHz y 2 MiB dos ensayos de STRES10 terminaron antes del cierre. El observador consultaba una instancia terminada. El ensayo 296 comprueba el módulo por nombre y completa la serie. El ensayo alternativo 294 dejó dos huecos y queda fuera de esa suma.
- [Performance](../results/PARES-RECONSTRUIDOS.csv) compara 24 pares en orden alterno, 48 arranques en el emulador. En el banco mínimo de cuatro componentes de sistema, MINI10 redujo el intervalo interno un 1,684–2,131 % y los pulsos BIOS del ciclo DOS → Windows → DOS un 2,676–8,594 % frente a Windows 3.1. [Medidas por fase](../results/PAIRS-R5.csv) y [diferencias](../results/DELTA-R5.csv). Predomina la mejora gráfica. Las dos etapas de Bloc de notas tardaron más en las series de diez vueltas. No se midió una aceleración universal ni el tiempo de pared de un 286 físico.
- [Carga de una vuelta](../bench/one/MINI10.C), [diez vueltas](../bench/ten/MINI10.C) y [marcas BIOS](../bench/clock/TICK10.asm) son fuentes del banco. Requieren una copia de prueba con C:\KNOWN.TXT. Crean o escriben C:\DATA10.BIN, C:\PROBE10.LOG y C:\TICKS.BIN. Los identificadores numéricos en las tablas corresponden a los ensayos previos. Los registros de sesión, el coordinador y las imágenes del banco permanecen fuera del repositorio.
- La [matriz histórica](../results/MATRIZ-103.csv) contiene 110 filas, 103 aplicables con aceptación acotada en la columna `estado_revision_IPX`, tres exclusiones del alcance original y cuatro condiciones de arquitectura. Los [diez casos IPX de R5](../results/IPX-FINAL-R5.csv) corresponden al perfil derivado con dependencias externas. Las pruebas adicionales de red se hicieron por separado. La matriz no equivale a repetir 103 operaciones sobre una instalación limpia de disquetes.

Strict revisado y Performance del ciclo medido tienen alcance limitado al perfil evaluado. Los criterios históricos independientes de Strict y clean_Performance_qualified siguen sin aprobar. R5 permanece experimental.
