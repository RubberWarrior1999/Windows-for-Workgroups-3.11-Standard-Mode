# Reconstruir con medios propios

Usa un directorio de salida privado fuera del clon. No subas a GitHub las imágenes, las expansiones, los ejecutables compilados ni los recibos que contienen rutas locales. Los comandos siguientes se ejecutan en PowerShell desde la raíz del proyecto. Los nombres de los directorios son ejemplos.

## Entradas

- Windows x64 para las herramientas de compilación. Python 3.10 o superior, probado con 3.14. Instala las dependencias con `python -m pip install -r requirements.txt`. No uses `-O`, `-OO` ni PYTHONOPTIMIZE. Conserva los finales de línea del repositorio.
- NASM 2.16.03 y Open Watcom 2.0 con `binnt64`, compilador de 16 bits, cabeceras de Windows y bibliotecas `lib286`. La versión del compilador, el enlazador y zlib pueden afectar la identidad de los resultados. Conserva la herramienta original si la tienes.
- Ediciones inglesas de WfW 3.11 (8 imágenes de 1,44 MB) y de Windows 3.11 convencional (6 imágenes). WG1049.EXE, DSK3-1.EXE y DSK3-2.EXE. Comprueba [ORIGINAL-MEDIA.json](../tools/ORIGINAL-MEDIA.json). La edición convencional aporta componentes del modo estándar.
- Primer disquete original de MS-DOS 6.22, SHA-256 `b88030401122d234ea6aafba3cfed7de2b7b1782700a67be5498edca6f9fec5d`. La etapa opcional de red también usa Disk02 y el suplemento.
- FreeDOS SHARE con `BIN/SHARE.COM`, `SOURCE/SHARE/SHARE.C` y `APPINFO/SHARE.LSM` de [la receta](../tools/COMPONENT-RECIPE.json). El perfil de red usa SHARE de DOS. La receta del escritorio incluye las tres entradas históricas de FreeDOS.

## Construcción

Utiliza siempre destinos nuevos. El [lector de medios](../tools/MEDIA.es.md) comprueba las ediciones y expande los originales sin ejecutar sus autoextraíbles.

```powershell
$m = 'C:\medios'
$d = 'C:\construccion'
$wat = 'C:\watcom'
$nasm = 'C:\herramientas\nasm.exe'
New-Item -ItemType Directory -Path $d -ErrorAction Stop
python -B tools\prepare_media.py `
  --wfw-disks "$m\wfw311" --windows-disks "$m\win311" `
  --wg1049 "$m\WG1049.EXE" --msclient1 "$m\DSK3-1.EXE" `
  --msclient2 "$m\DSK3-2.EXE" --output "$d\expanded"
python -B tools\install_fresh.py `
  --wfw311 "$d\expanded\en" --windows311 "$d\expanded\win311-en" `
  --wg1049 "$d\expanded\wg1049" --msclient "$d\expanded\msclient-expanded1" `
  --freedos-share "$m\freedos-share" --dos622-disk1 "$m\dos622\Disk01.img" `
  --watcom $wat --nasm $nasm --output "$d\v6"
python -B build.py "$d\v6\desktop-unsystem.img" "$d\desktop-r5.img"
python -B build.py "$d\desktop-r5.img"
python -B offsets.py "$d\v6\desktop-unsystem.img" "$d\desktop-r5.img" "$d\expanded\en" "$d\offsets.csv"
```

Detente si un comando falla. `verified_components=615` identifica el contenido de la receta. `exact_full_R5=false` es normal para el escritorio limpio. Los archivos de salida esperados en el entorno de referencia son

| Archivo | SHA-256 |
|---|---|
| desktop-unsystem.img | `d3955e128dfa92b1340c70858cd11b67356aed0899fcf4a03f370d2881f5367e` |
| dos622-sys.img | `f83b7fc848e538112772a490198af9ce7a40ee2921212971308a3f5ac2c7742b` |
| desktop-r5.img | `27584ab7a593be50416f36eec566f33a9daeed72525981929c7c9e8ca9ab5133` |

### Opción A · Disquetes de instalación

Antes de modificar o arrancar el escritorio, ejecuta

```powershell
python -B floppies.py "$d\desktop-r5.img" "$d\1440K" --size 1440 --watcom $wat --nasm $nasm
```

Cambia tanto el destino como el tamaño para 1200 o 720. El generador solo acepta el SHA-256 del escritorio limpio para evitar incluir archivos de otro usuario. Compila INSTALL.EXE con instrucciones para 286. Verifica ambas FAT, descomprime los archivos y compara cada byte. Consulta [la guía para el equipo de destino](HARDWARE.md). **Estos juegos necesitan DOS ya instalado.** No forman parte del proceso de instalación de DOS.

Prueba opcional sin unidad física ni VM de sistema, solo sobre tus imágenes recién generadas

```powershell
python -m pip install unicorn==2.1.4
python -B tests\check_dos.py "$d\1440K"
```

El juego predeterminado incorpora U, R y el alias /2. Revisa [el sonido al inicio y los complementos de S3](S3.md) antes de instalar. Lee [los cambios de WIN.COM y las pruebas](UPGRADE-S2.md). Para verificar el selector y ensayar la actualización con una copia local anterior usa

```powershell
python -B tests\check_modes.py "$d\desktop-r5.img"
python -B tests\check_upgrade.py "$d\1440K" "$m\anterior\WINDOWS"
```

Los disquetes opcionales de [TCP/IP](TCPIP.md) y de [clientes](CLIENTES.md) se preparan después. Las dos opciones de imagen FAT16 que siguen conservan sus cargadores de referencia.

### Opción B · Imagen FAT16 en una VM aislada

Crea una copia de desktop-r5.img. El disco mide 33.546.240 bytes. Usa 65 cilindros, 16 cabezas y 63 sectores, una BIOS propia compatible, IDE, 80286, VGA y 8 MiB para la primera prueba. Monta exclusivamente la copia de prueba como C: y dos622-sys.img como A:. Arranca desde A:. Su lote ejecuta SYS C: automáticamente, por lo que **solo debes usarlo con el disco de prueba**. Comprueba `System transferred` y C:\FSYS.OK. Si aparece FSYS.BAD conserva el disco y revisa el fallo. Apaga, retira A: e inicia el disco duro. La receta de VM fija la fecha a diciembre de 1994 y ejecuta WIN /S. Comprueba los grupos, C:\GRPINIT.LOG, la salida normal a DOS y WINDOWS_RETURNED en C:\FBOOT.LOG. Reinicia y comprueba la persistencia.

Con la VM cerrada puedes seguir las etapas opcionales de [red](../tools/NETWORK.es.md) y [correo y calendario](../tools/GROUPWARE.es.md) en copias nuevas. Mantén el banco aislado. Los servicios requieren su configuración original y datos propios.

### Opción C · Reproducir la imagen histórica de 845 archivos

Solo para quien ya conserva el disco S99 exacto identificado por `layout` en [R5.json](../recipes/R5.json). Ejecuta `python -B build.py C:\privado\S99.img C:\privado\R5.img`. Ya contiene los cambios de calendario y el perfil de red. Se reconstruyen WIN.COM, USER.EXE, GDI.EXE y VGA.DRV y se verifica el hash del disco entero. El resultado exigido es `6b1b26862f48c92418afc9ea867b55dddc4f8f4382b2e14ae1125ff9cce2e268`. Los disquetes de escritorio no reproducen las cuentas, políticas, asignación de clústeres ni servicios de este disco.
