# Clientes Win16 en la red de prueba

Para ver una página en un 286 usa primero [WEB286](TCPIP.md). La página procede de la otra máquina. No hace falta un navegador externo para ese ensayo. El programa de demostración solo entiende la respuesta concreta de su servidor.

## Reproducción local

Reúne las entradas de [clients16.json](../clients16.json) en una carpeta usando tus propias copias autorizadas. El constructor comprueba las huellas antes de escribir y vuelve a leer las imágenes FAT12. Los paquetes históricos tienen licencias independientes. Las huellas permiten repetir la prueba con los mismos archivos, sin garantizar su autenticidad. Los programas de terceros se mantienen fuera del repositorio.

```powershell
python -B clients16.py C:\medios\clientes C:\construccion\CLIENTES
```

Usa exclusivamente copias desechables de la instalación y un enlace privado sin Internet. Lee las licencias antes de instalar software. No abras archivos ajenos ni uses cuentas personales. Cada juego es independiente. Las imágenes siguientes son de 1,44 MB.

| Imagen | Material de referencia | Uso y límites |
|---|---|---|
| NS10 | [Netscape 1.0](https://browsers.evolt.org/browsers/archive/navigator/16bit/1.0/) | NS16-100.EXE expandido. SETUP.EXE desde Windows. |
| NS122A y NS122B | [Netscape 1.22](https://browsers.evolt.org/browsers/archive/navigator/16bit/1.22/) | n16e122.zip dividido según SETUP.INF. Empieza con SETUP.EXE en A y cambia al disco B si pide OLE2. |
| IE20 | [IE 2.0 para Windows 3.1](https://browsers.evolt.org/browsers/archive/ie/win16/2.0/) | Los ocho archivos del paquete. Ejecuta IESETUP.EXE en un perfil separado. [Microsoft pide 386 o superior y 8 MB](https://news.microsoft.com/source/1996/04/30/microsoft-continues-commitment-to-cross-platform-solutions-ships-microsoft-internet-explorer-2-0-for-windows-3-1/). |
| IE303D1 a D4 | [Paquete dlful30f.exe para Windows 3.1](https://browsers.evolt.org/browsers/archive/ie/win16/3.03-win31/) | Cuatro partes del autoextraíble. Usar un 386 o superior y comprobar sus requisitos antes de instalar. |
| MIRC16 | [mIRC catalogado como 2.1](https://www.oldversion.com/windows/mirc/mirc-2-1/) | MIRC.EXE de 361984 bytes. Una cadena interna indica 1.9a. La versión exacta queda sin confirmar. |

Para IE 3.03 copia IE303.001 a IE303.004 desde sus cuatro disquetes a una carpeta nueva. En esa carpeta vacía de otros archivos ejecuta desde DOS

```dos
COPY /B IE303.001+IE303.002+IE303.003+IE303.004 DLFUL30F.EXE
```

El resultado debe tener 4733341 bytes. Comprueba el SHA-256 en clients16.json antes de ejecutar desde Windows. Los dos IE están preparados como medios separados. Faltan la instalación y navegación con Enhanced y Wolverine. No los instales en el 286.

## Pruebas en 80286

Dos máquinas independientes con MS-DOS 6.22 y TCP286. La máquina A abrió el puerto correspondiente mediante PC Sockets. La B intentó iniciar el ejecutable original con configuración local. Se conservó el primer error de aplicación, sin alterar instrucciones.

| Aplicación | Primer resultado | Evidencia |
|---|---|---|
| mIRC | Instrucción ilegal en 0005:02BC, antes del registro IRC | En el archivo 0x1CABC, `66 26 C7 84 30 01 00 00 00 00` escribe un valor de 32 bits |
| Netscape 1.0 | Instrucción ilegal en 0003:0046 antes de emitir GET | En el archivo 0x1D2C6, `66 6A 00` solicita PUSH de 32 bits |
| Netscape 1.22 | Instrucción ilegal en 0005:C31C antes de emitir GET | En el archivo 0x454FC, `66 FF 76 06` apila un dato de 32 bits |

Se usó el ejecutable 1.22 expandido junto a las bibliotecas OLE del paquete en una carpeta de prueba separada. La prueba de lanzamiento no acredita su instalador completo.

El formato NE de Windows de 16 bits permite incluir instrucciones para 386. Ninguno de estos tres ejecutables completó el intercambio en el 286. Usar una pila diferente no corrige la instrucción ilegal. El servidor de laboratorio IRC se limitó a esperar el registro de la otra VM en 192.0.2.1, puerto 6667. No se probó una red pública.
