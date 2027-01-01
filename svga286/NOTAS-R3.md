# SVGA286 R3 para WfW 3.11 en modo estándar

Edición experimental. Pruebas privadas en 86Box con MS-DOS, Windows for Workgroups 3.11 y CPU 80286. Se necesitan originales propios. Ningún controlador del fabricante, disquete ni ejecutable de Windows está incluido.

## Selección

| Tarjeta ISA probada | Fuente original | Variante | Estado |
|---|---|---|---|
| Cirrus GD5428 | 256_1280.DRV v1.5 | bl22 → BL286.DRV | Dibujo, texto y salida a DOS verificados en las muestras de la matriz |
| Tseng ET4000AX | Microsoft SVGA256.DRV | ms16 → MS286.DRV | Cabecera de pila intacta. Discrepancia en retorno DIB |
| Tseng ET4000AX | Microsoft SVGA256.DRV | ms15 → MS286.DRV | Variante de referencia con salvado y restauración de 16 bytes. Misma discrepancia |

Los perfiles se guardan por separado. MS15 y MS16 usan el mismo nombre de destino. Consultar MATRIZ.csv por revisión, resolución, RAM y frecuencia real. EJECUCIONES.csv incluye errores y arranques incompletos. La columna de tiempo corresponde a toda la ejecución del invitado, sin pretensión de medir rendimiento.

## Construcción desde una copia de los originales

Usar Python 3 sin -O, NASM 2.16.03 y las versiones de requirements.txt. Ejecutar desde la raíz del paquete en un directorio de trabajo privado. El destino debe ser nuevo. Para especificar NASM fuera del PATH, añadir --nasm seguido de la ruta a nasm.exe.

~~~text
python -m pip install -r requirements.txt
python -B build.py bl22 256_1280.DRV BL286.DRV
python -B build.py ms16 SVGA256.DRV MS286.DRV
python -B R3/tests.py SVGA256.DRV 256_1280.DRV
~~~

SHA-256 de entrada de Cirrus `f676a7736f0d224f5147adb15c51c8a11f26f456a600db9c9acf22440c6daada` y de Microsoft `86f6ab101d879806c62f4e9b172bffb7caa8796be7e04773fa2a0932dc343d0d`. Se validan por separado el ensamblado y el controlador final con builds.json. El script de ensayos construye además los estados de referencia en un directorio temporal. No instalar variantes intermedias. No subir los resultados privados al repositorio.

## Prueba en un clon recuperable

Partir de una instalación funcional con VGA. Con Windows cerrado, guardar una copia íntegra del disco y otra de C:\WINDOWS\SYSTEM.INI en C:\R3BACK.INI sin sobrescribir copias anteriores. Copiar exclusivamente el nuevo DRV a C:\WINDOWS\SYSTEM. Cambiar solo display.drv en [boot] y editar una única sección de configuración. Mantener las demás líneas del sistema. Ejemplo de Cirrus a 640 × 480

~~~ini
[boot]
display.drv=BL286.DRV

[CLVGA]
DPI=96
VideoMode=95
Cursor=0
~~~

Para Microsoft en la ET4000AX usar en cambio

~~~ini
[boot]
display.drv=MS286.DRV

[svga256.drv]
resolution=1
~~~

| Resolución de 8 bits | VideoMode Cirrus | resolution Microsoft |
|---|---|---|
| 640 × 480 | 95 | 1 |
| 800 × 600 | 92 | 2 |
| 1024 × 768 | 96 | 3 |

Iniciar con WIN /S /B. Comprobar la carga en BOOTLOG.TXT, la legibilidad de los títulos y la paleta. Para repetir la muestra, compilar probe.c con Open Watcom mediante `wcl -bt=windows -l=windows -ml -2 -s probe.c`, guardar el programa como VTEST.EXE y ejecutarlo en el clon atendido sin documentos abiertos. Guardar antes cualquier VTEST.LOG anterior. Una vez termine el programa, salir de Windows normalmente. Contrastar C:\VTEST.LOG con la matriz y comprobar la vuelta a DOS. Para recuperar VGA, arrancar directamente en DOS sin iniciar Windows, restaurar con `COPY C:\R3BACK.INI C:\WINDOWS\SYSTEM.INI` y comprobar el nombre del controlador anterior. Si se dañó el clon, volver al disco de respaldo.

## Tratamiento de la pila de Microsoft

En NE 2:1054 se guardaban cuatro DWORD de SS:0000–000F. MS12 y MS15 apilan primero la palabra alta de cada grupo y luego la baja. NE 2:1137 restaura en orden inverso. Se mantienen los 16 bytes y el orden de las palabras. El ensayo diferencial de 512 casos compara cuatro puntos de dos entradas anidadas con SP par e impar, centinelas, registros de 16 bits y banderas. Requiere pila válida, sin coincidencia entre el marco y esos 16 bytes.

MS16 entra por NE 2:1054 y sale por 2:114F. El dibujante nuevo ocupa variables privadas dentro del marco de 0096h bytes y prescinde del área temporal de Windows. Las llamadas al selector de banco 1:2872 conservan la interfaz FAR. Se cubrieron 256 casos con un cambio simulado en la cabecera durante el cambio de banco, comprobando accesos, píxeles, BP y SP. El banco simulado se usa solo en la prueba aislada. Los arranques de 86Box utilizan el controlador completo. No se afirma que toda la pila sea segura bajo agotamiento, fallos de selector o reentrada arbitraria.

El test de SetDIBitsToDevice en Microsoft pinta las muestras previstas pero devuelve 1 para ocho filas. NE 9:0DBA delega en 9:0E1D y devuelve su resultado. Se preserva el valor observado. No se acredita el contrato de recuento de líneas.

## Cirrus 1.5

- NE 3:089B y 08E2 conservan en DX el número de grupos de cuatro bytes y copian dos palabras por grupo. En 0110 y 047F se excluye la cola de 0–3 bytes. Se ensayaron 258 casos del bucle 0885 y otros 392 con el mismo segmento y dirección de copia adecuada, incluida la ruta inversa de 08B6. No se ha demostrado la selección correcta del sentido para todos los llamadores.
- NE 2:13F6 y 15E9 limitan el retroceso del banco a las páginas disponibles, con granularidad de 16 KiB. Se verificaron 1.024 combinaciones de página, ventana y posición.
- NE 2:21F8–2250 conserva el producto completo en palabras, compara la alta con signo y la baja sin signo. Se comprobaron 400 pares. El puntero de caché en 17B8 se publica tras inicializar el destino y se retira por 2272. Las escrituras por palabras se protegen con PUSHF, CLI y POPF. Se verificaron 256 pares de publicación y retirada, con IF de entrada variable. Alcance limitado a un procesador, permisos de E/S suficientes, TF desactivada y memoria accesible. No cubre NMI ni fallos entre escrituras.
- NE 1:0D69, 0D7E y 0D9C comprueban ambas mitades de los valores de fin de lista y punteros durante el cierre.
- La versión híbrida de diagnóstico BL20 volvió a DOS sin dibujar texto. Su lector de fuentes comprobaba 0200h en 4:0D0F. El de 1.5 comprueba 0300h en 4:0E23. BL22 utiliza únicamente el original 1.5. Desactiva su aceleración de glifos incompatible, conserva el cálculo de métricas y recorte, amplía el marco por el control de espacio de 4:0C91 y entra en cltext2.asm por 4:0D70. La salida en 4:0D75 conserva la limpieza original. Las rutas de estiramiento incompatibles de NE 7 se remiten a la alternativa de GDI. No se acredita aceleración por hardware.

## Límites

Solo se ha verificado el recorrido descrito en 256 colores. Faltan fuentes con mapas fuera del primer segmento de 64 KiB, justificación compleja, todos los formatos de bitmap en memoria, otros controladores, cursores de hardware, color alto y hardware físico. Un glifo con desplazamiento alto distinto de cero puede interrumpir el dibujo de la cadena. La muestra de recursos verifica los seis puntos registrados por probe.c. No sustituye Strict, Performance ni una certificación de todas las rutas NE. Las excepciones de arranque conocidas en 9F05 y 17E4 se distinguen de la primera adicional en EJECUCIONES.csv.
