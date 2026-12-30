# IPX286 · Adaptador privado de 16 bits

Para Windows for Workgroups 3.11 adaptado al modo estándar sobre un 80286. Es una biblioteca NE propia. Tiene ABI privada 1.0 y requiere el controlador DOS de IPX ya instalado. No sustituye por nombre a ninguna DLL de terceros. No se ha demostrado compatibilidad binaria con programas que esperen un proveedor distinto.

## Preparar una copia de prueba

1. Usa una copia recuperable del perfil del laboratorio. Configuración probada de MS-DOS 6.22, WfW 3.11 adaptado, 80286 a 12,5 MHz, 2 MiB, NE2000 y red virtual aislada. Comprueba que el perfil carga MSIPX.COM antes de entrar en Windows y que el IPX de DOS funciona. No se suministran el controlador ni los medios del sistema.
2. Copia juntos IPX286.DLL e IX286SRV.EXE del directorio de compilación en una ruta DOS 8.3 sin espacios. Para el ejemplo utiliza C:\IX286. Para la prueba de recuperación y simultaneidad utiliza C:\WINDOWS\SYSTEM en otra copia de laboratorio. Evita cargar varias versiones con el mismo nombre de módulo.
3. Entra con WIN /S. La DLL arranca el auxiliar de su mismo directorio al inicializar el primer contexto. No arranques el auxiliar manualmente. No añadas líneas drivers= ni cambies el proveedor de otras aplicaciones.
4. Para revertir, sal normalmente de las aplicaciones y de Windows. Una vez que ningún cliente necesite la biblioteca, retira únicamente los dos archivos añadidos en la copia de trabajo o vuelve al disco inicial.

## Programar un cliente

El archivo src/IPX286.H contiene las estructuras empaquetadas y tipos FAR PASCAL para resolver funciones por nombre. Las referencias anteriores conservan los tipos R5. Usa el ejemplo tests/IXDEMO.C para el ciclo de vida y tests/R8LIVE.C para el envío y la recepción. Usa siempre el nombre exportado en mayúsculas. Los ordinales son informativos para esta compilación.

| Exportación | Uso |
|---|---|
| IPX286VERSION | Debe devolver 0100h antes de usar el resto de la ABI. |
| IPXINITIALIZE | Recibe un puntero a DWORD para el identificador, de 1 a 8 ECB y de 30 a 576 bytes por paquete completo. Éxito 0. |
| IPXOPENSOCKET, IPXCLOSESOCKET | Apertura con puntero a WORD y tipo, cierre con el valor. Cero al abrir solicita un número dinámico. Se conservan los dos bytes en orden de red. |
| IPXGETINTERNETWORKADDRESS | Devuelve los 10 bytes de red y nodo en un búfer del cliente. |
| IPXGETLOCALTARGET | Consulta destino de 12 bytes, dirección inmediata de 6 bytes y ticks. No se valida una ruta externa en esta entrega. |
| IPXGETMAXPACKETSIZE | 576 bytes, incluidos 30 de cabecera. |
| IPXLISTENFORPACKET, IPXSENDPACKET | Operaciones con un ECB de 66 bytes y 1 a 5 fragmentos. Mantener vivos el ECB, los fragmentos y los procedimientos hasta la finalización. |
| IPXRELINQUISHCONTROL, IPXYIELD | Consultan finalizaciones. La segunda también cede ejecución cooperativamente. Procesar la cola de mensajes de Windows. |
| IPXCANCELEVENT | Cancela el ECB indicado. Comprobar el resultado, inUseFlag y completionCode antes de reutilizar los datos. |
| IPX286SHUTDOWN | Termina el contexto de la tarea. Comprobar el retorno antes de soltar la última referencia propia. R5TERMINATE conserva la entrada privada anterior. |

La biblioteca admite cuatro contextos compartidos entre las tareas. Cada uno mantiene hasta ocho sockets y ocho operaciones. Los identificadores contienen una generación de 16 bits y pertenecen a la tarea creadora. No reutilices identificadores caducados. No hay garantía de unicidad después de agotar el contador de generaciones.

En una recepción pendiente inUseFlag vale FEh. En un envío pendiente vale FFh. Cuando vuelve a cero se inspecciona completionCode. En el perfil ensayado, FCh corresponde a cancelación. FDh indica un límite o recurso no disponible y FEh puede indicar una petición inválida. No confundas los campos. Ante un cierre pendiente mantén los búferes y sigue procesando mensajes. No fuerces la descarga de recursos ajenos.

## Cómo funciona

- El adaptador consulta la instalación de IPX de DOS y usa la simulación de interrupción de modo real de DPMI, INT 31h función 0300h. No hace una llamada directa de modo protegido a un segmento de DOS.
- IX286SRV.EXE mantiene la propiedad de la memoria convencional obtenida con GlobalDosAlloc. Por contexto reserva 5 440 bytes, ocho zonas de 672 bytes y 64 de trabajo. El selector da acceso desde Windows y el segmento se presenta al controlador DOS.
- La DLL agrupa o distribuye los fragmentos, mantiene una guarda de 16 bytes y observa la finalización mediante consultas y un temporizador Win16. Si se solicita una devolución de llamada, el cliente de recuperación muestra el convenio ES:SI. No entregar a DOS un puntero de código protegido.
- Las notificaciones de salida de TOOLHELP permiten al auxiliar retirar contextos abandonados sin depender de que los búferes del cliente sigan existiendo. El cierre de sockets impide publicar operaciones nuevas sobre el socket que se está retirando.
- Cada LoadLibrary exitoso del cliente necesita su FreeLibrary. La recuperación de un ECB abandonado no equilibra las referencias al módulo que pertenezcan al cliente. No uses R5BROKER*, R5TIMER ni WEP como API de aplicación.

## Recompilar

Desde la raíz de esta carpeta con Python y Open Watcom para anfitrión Windows x64, con binnt64, h, h\win y lib286\win. Usa dos directorios de salida nuevos.

    python -B build.py C:\WATCOM C:\BUILD286
    python -B demo.py C:\WATCOM C:\DEMO286

Se usa wcl con -bt=windows -ml -2 -w4 -we. Para la DLL se añaden -l=windows_dll -bd -zu y toolhelp.lib. Compara la salida con NE.json. El compilador de referencia es Open Watcom 2.0 beta del 5 de diciembre de 2026.

## Repetir las pruebas

Solo para perfiles de laboratorio desechables, sin documentos ni tareas ajenas. Los programas de prueba piden salir de Windows al terminar. Usa una copia limpia para cada recorrido, sin los registros de ejecuciones anteriores. Estos clientes usan rutas fijas y registran en la raíz de C:.

- Recuperación. Copiar R7RECOV.EXE a C:\ y elegirlo como única entrada inicial run= en la copia de laboratorio. Comprobar R7RECOV.LOG. Los ocho ciclos deben confirmar callbacks anidados, reapertura de sockets, datos y guardas, y terminar con R7RECOV_PASS.
- Simultaneidad. Copiar R8LIVE.EXE, R8ECHO.EXE e IXEXIT.EXE a C:\ y ejecutar solo R8LIVE.EXE al entrar. Dos tareas intercambian datagramas locales. IXEXIT termina con una escucha pendiente ocho veces, después de equilibrar su propia carga de la DLL. Examinar R8LIVE.LOG, R8ECHO.LOG y R5LIFC.LOG.
- Ejemplo de uso. Con la pareja DLL y auxiliar en C:\IX286 y sin otra copia cargada, iniciar únicamente IXDEMO.EXE. Comprobar IXDEMO.LOG. El ejemplo solicita sockets dinámicos en el invitado y no necesita una segunda estación.

Un registro de aplicación no basta para certificar toda la prueba de banco. Los controles adicionales incluyen la identidad de los binarios, los 615 componentes originales, el perfil de CPU, los testigos DOS antes y después, la cola del dispositivo y el cierre de la VM.
