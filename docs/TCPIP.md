# TCP/IP opcional después de instalar R5

Los discos base siguen instalando el escritorio. Los complementos se generan por separado en carpetas nuevas. Necesitas medios propios, licencia para usarlos y un laboratorio aislado. Los protocolos y navegadores de época se prueban sin puerta de enlace, sin acceso público y sin información personal.

## Edición ISA para cinco tarjetas

La [segunda etapa de TCP286](../tcp286-isa/BUILD.md) toma el disquete de referencia generado abajo. La nueva imagen se instala desde Windows con A:\SETUP.EXE. Lee los [requisitos de arranque](../tcp286-isa/README.md). Sigue solo un método en cada instalación. El procedimiento manual de esta página corresponde al disco de referencia.

## Navegar desde un 286

Para navegar con un solo 286 usa [WEB286 3 y su pasarela moderna](WEB286.md). Instala TCP286 con el perfil B. El disquete WSWEB se genera por separado junto con el lector WEBVIEW.EXE y su biblioteca privada WS286.DLL. La prueba entre dos máquinas descrita más abajo corresponde a la demostración anterior.

## Generar las imágenes

Usa las variables y el resultado de `prepare_media.py` de [INSTALACION.md](INSTALACION.md). TCP286 necesita los directorios de las dos distribuciones originales de Microsoft Network Client 3.0 en formato de disquete, con sus archivos todavía comprimidos. Wolverine utiliza TCP32B.EXE en inglés. El generador lo lee como ZIP y comprueba su huella, sus 31 entradas, su CRC y OEMSETUP.INF.

```powershell
python -B tcp286.py "$d\expanded\msclient-disk1" "$d\expanded\msclient-disk2" "$d\TCP286" --nasm $nasm --watcom $wat
python -B wolverine.py "$m\TCP32B.EXE" "$d\TCP32B-386"
```

El primer comando admite `--irq 3 --port 0x300` y `--size 1440`. Sin `--watcom` se omite la demostración WEB286. La tarjeta debe tener la misma configuración que el archivo INI y estar libre de conflictos.

## Perfil STD286

1. Después de instalar el escritorio y probarlo, crea una copia de disco. Deja al menos 2 MiB de espacio libre, C:\TCP286 disponible y TEMP creado. Desde la raíz de C en DOS limpio usa `A:\TCPSET A` en el primer equipo y `A:\TCPSET B` en el segundo. Se asignan 192.0.2.1 y 192.0.2.2 con máscara de 24 bits. El instalador copia los archivos con verificación y se detiene ante un directorio existente.
2. Guarda CONFIG.SYS y AUTOEXEC.BAT. Integra manualmente CONFIG.TCP y AUTO.TCP de C:\TCP286. Conserva el arranque de disco necesario. En STD286 usa un solo PROTMAN y una NE2000. No combines este ejemplo con los controladores del perfil SMB. PLAIN permite iniciar DOS sin los residentes de TCP. Al reiniciar en STD286 se debe ver TCP286_READY. TCPON.BAT se carga una sola vez.
3. Comprueba `PING 192.0.2.2 -n3` desde A y el inverso desde B. El primer eco de calentamiento puede expirar. Desde C:\ comprueba que C:\TCP286\MODE precede a Windows en PATH. Usa `WIN /S` o `WIN /2`. Desde la carpeta de Windows la orden WIN llama primero a WIN.COM y omite el lote de perfiles.
4. Abre Archivo → Ejecutar. En A usa `C:\TCP286\WEB286.EXE A` y enseguida en B `C:\TCP286\WEB286.EXE B`. El [cliente de prueba](../bench/WEB286.C) solicita `http://192.0.2.1:8080/`, compara exactamente la respuesta y presenta el texto recibido. El servidor sirve una sola página a la IP del otro equipo. Para repetir, vuelve a iniciar el servidor. Las llamadas son bloqueantes. Prepara ambos equipos sin trabajo pendiente y usa un límite externo de ejecución en las VM. El argumento adicional TEST está reservado al banco automatizado y solicita la salida de Windows.
5. Para revertir restaura los archivos de arranque guardados y reinicia. Ante una copia incompleta, conserva la carpeta para revisarla y recupera la copia de disco.

## Perfil WFW386 independiente

En un equipo 386 o superior añade una entrada de menú DOS llamada WFW386. Instala y prueba WfW 3.11 Enhanced original en C:\WFW386 por separado. En su configuración de red utiliza el adaptador correspondiente y agrega desde disco el protocolo Microsoft TCP/IP-32 3.11b con TCP32B.IMG. Sigue el archivo de licencia y las instrucciones del fabricante. Verifica los módulos y la configuración antes de usar el selector. El arranque de este perfil debe omitir TCPON.BAT y los controladores de STD286. Deja C:\TCP286\MODE al comienzo de PATH.

El lote WIN.BAT pide Standard con /2 y /S o Enhanced con /3. Sin opción el detector CPU386.COM prefiere Standard en 286 y Enhanced en 386 o superior. Si el perfil DOS activo es incompatible o faltan archivos, el lote avisa. Cambiar residentes requiere reiniciar DOS. El lote no instala WFW386 ni sustituye la lógica de WIN.COM. Solo se verificaron los componentes del disquete Wolverine y la selección de modo. Falta probar este perfil completo en un 386.

## Resultados entre dos máquinas

Se usaron dos 80286 independientes de 12,5 MHz y 8 MiB con MS-DOS 6.22 y NE2000. La falta de nombre de equipo impidió el inicio de la pila y se corrigió en TCPUTILS.INI. Añadir WSAHDAPP.EXE resolvió el error 10091. WinSock 1.1 llegó a establecer la conexión TCP pero la prueba con WINSOCK.DLL no completó el intercambio, tampoco con FIONBIO.

Con la interfaz PC Sockets de WSOCKETS.DLL se comprobaron 903 bytes diferentes en cada dirección, tanto en la captura como en el disco receptor. En otra ejecución WEB286 intercambió una petición de 40 bytes y una respuesta HTTP de 304 bytes. Ambos ensayos completaron 3 de 3 ecos por equipo antes y después de Windows y regresaron a DOS. La aplicación Win16 declaró GetWinFlags 0013h en los dos equipos. El primer eco de calentamiento se perdió en la prueba de 903 bytes.

Consulta [clientes de época](CLIENTES.md) antes de probar aplicaciones que dependen de WinSock.
