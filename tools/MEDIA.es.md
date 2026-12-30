# Preparar los medios originales sin ejecutar autoextraÃ­bles

`prepare_media.py` lee los ocho disquetes originales ingleses de WfW 3.11,
los seis de Windows 3.11 convencional y los contenedores originales WG1049,
DSK3-1 y DSK3-2. Deben coincidir con los tamaÃ±os y SHA-256 de
`ORIGINAL-MEDIA.json`. Es una identificaciÃ³n de la ediciÃ³n probada, no una
comprobaciÃ³n de firma del fabricante. Aporte sus propias copias legÃ­timas.

```powershell
python .\prepare_media.py `
  --wfw-disks C:\medios\wfw311-disquetes `
  --windows-disks C:\medios\win311-disquetes `
  --wg1049 C:\medios\WG1049.EXE `
  --msclient1 C:\medios\DSK3-1.EXE `
  --msclient2 C:\medios\DSK3-2.EXE `
  --output C:\medios\expansion-nueva
```

El destino debe ser nuevo. La herramienta comprueba las copias FAT12, lee
los miembros ZIP de los autoextraÃ­bles como datos y expande SZDD/KWAJ sin
ejecutar ningÃºn programa invitado. Rechaza medios distintos, duplicados
divergentes, nombres fuera del directorio y compresiones no admitidas.
Conserve `MEDIA-PREPARED.json`. No desactive las comprobaciones con `python -O`.

Para `install_fresh.py`, use las subcarpetas `en`, `win311-en`, `wg1049`
y `msclient-expanded1` como entradas respectivas. La receta histÃ³rica tambiÃ©n
requiere los tres archivos libres de SHARE de FreeDOS identificados en
`COMPONENT-RECIPE.json`; la red del sistema instalado usa SHARE original de
MS-DOS 6.22. Proporcione aparte su disquete original DOS 6.22 y sus herramientas
NASM/Open Watcom. Consulte ../docs/INSTALACION.md para SYS y el primer escritorio.

Para la etapa `setup-media` de `network_stage.py`, use `msclient-disk1` y
`msclient-disk2`, que conservan los archivos comprimidos originales.
DespuÃ©s continÃºe con NETWORK.es.md y GROUPWARE.es.md. Las cuentas, polÃ­ticas,
buzones y calendarios los crean los programas originales durante su uso normal.

El lector KWAJ deriva del trabajo de libmspack indicado en
`media_readers/kwaj_lgpl.py`, bajo LGPL-2.1-only; se incluyen su cÃ³digo fuente
y `media_readers/COPYING.LIB`. Esta entrega no contiene los programas de
Microsoft ni los resultados de la extracciÃ³n. Los directorios generados son
privados y no deben incluirse en una publicaciÃ³n del proyecto.
