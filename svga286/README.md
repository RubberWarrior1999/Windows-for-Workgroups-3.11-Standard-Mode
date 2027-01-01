# SVGA286 R4 · Windows for Workgroups 3.11 Standard Mode en el 80286

## Retorno de SetDIBitsToDevice

En la prueba original de 8 × 8, MS16 devolvía 1 con las ocho líneas visibles. MS17 devuelve 8. El patrón ya se dibujaba correctamente. Se mantuvo la rutina de color y se corrigió el recuento.

En la ejecución 322 se usó un 80286 emulado a 25 MHz con 8 MiB y ET4000AX. El mismo lote lanzó Windows cuatro veces. Primero se cargó MS16 con el nombre MSREF.DRV a 640 × 480 y después MS17 a 640 × 480, 800 × 600 y 1024 × 768. Las tres resoluciones de la revisión nueva pasaron las 20 llamadas de ocho filas por resolución y los 24 casos adicionales con área visible por resolución. Se comprobaron las 380 posiciones del rectángulo de prueba por caso adicional, incluidos sus márgenes. No hubo diferencias de píxeles.

La serie adicional cubre entradas BI_RGB de 1, 4 y 8 bits por píxel. Para cada profundidad se prueban 1, 2, 4, 8, 16 y 32 líneas completas, una imagen de 17 filas con 10 visibles y otra de 13 con 5 visibles. Un marcador blanco cambia de columna en cada fila. Se conserva en DIB.csv la primera discrepancia de MS16 y los resultados con región vacía. Los 384 casos aislados de scan.py complementan las pruebas en Windows.

### Caso de región vacía

Si IntersectClipRect deja la región vacía, la versión local de GDI devuelve 8 para una solicitud de ocho filas y no escribe píxeles. Sucedió con los dos controladores. Las nueve observaciones de MS17 figuran como GDI_EMPTY y se separan de las 72 llamadas visibles. No se cuentan como filas dibujadas.

El GDI.EXE local de SHA-256 `7b7d0349ac05181d20d876e9bd1c14c1717b28f7b134e9fd9e06c38bec900baf` exporta la función por el ordinal 443 en NE 11:010A. Si la enumeración no produjo ningún rectángulo, 11:0C93 pasa por 0C95 y 0C99 hasta 0C9E. Allí se copia la petición original [BP+10h] a la variable de retorno [BP−2] en 0CA1. La llamada al controlador en 0CDD queda fuera del recorrido. Se ejecutaron 20 variantes aisladas de esta rama con y sin rectángulo previo. Se preservó GDI. La [referencia actual de Microsoft](https://learn.microsoft.com/en-us/windows/win32/api/wingdi/nf-wingdi-setdibitstodevice) describe el recuento de líneas, pero la evidencia del caso vacío procede de esta instalación Win16. La función con altura cero y una región vacía son casos diferentes.

### Cambios verificables de MS16 a MS17

| Ubicación NE | Cambio |
|---|---|
| 9:0E11 | Se mantiene la llamada original a 0E1D. Regresa a 0E14. |
| 9:1326 y 13B6 | El recorte original calcula las filas efectivas y las deja en [BP+18h]. |
| 9:0F27 | Salto a 2322h. Se guarda la altura recortada en [BP−6], donde la altura de entrada ya terminó su uso. Se repone la carga de CX. |
| 9:1061 | Se mantiene el decremento original por fila. Tras la última se alcanza 1088h. |
| 9:1318 | Salto a 232Eh. El llamador directo de 0E14 recibe la altura guardada. Para otras direcciones se mantiene el indicador 1. Se conservan las banderas. |
| 9:131B | Se conservan las salidas de error, la intersección fallida y el recorrido de imágenes comprimidas. |

Antes del cambio, los 8.994 bytes del segmento 9 de MS16 eran idénticos a los del original de Microsoft, con SHA-256 `3e2b9779ae4057fef5bf71ee51d9ca26b82103964362327fb5975f6fa00226fc`. En ambos se encontró la instrucción MOV AX,1 en 1318h. Esta comparación de bytes no sustituye una ejecución del controlador original en un 386. La sección 9 crece 30 bytes y conserva sus cinco registros de reubicación. Se mantienen los restantes segmentos y el tratamiento privado de la pila de MS16. La ruta de éxito usa una palabra transitoria de pila para las banderas. El banco no certifica RLE, entradas de color alto, regiones complejas de varios rectángulos, todas las aplicaciones ni hardware físico.

## Reproducción

Se necesitan Python 3 sin -O, NASM 2.16.03 y un original propio de Microsoft con SHA-256 `86f6ab101d879806c62f4e9b172bffb7caa8796be7e04773fa2a0932dc343d0d`. Los ensayos completos usan también el original Cirrus v1.5 de huella `f676a7736f0d224f5147adb15c51c8a11f26f456a600db9c9acf22440c6daada`. Usar nombres de destino nuevos y un clon recuperable de la instalación.

~~~text
python -m pip install -r requirements.txt
python -B build.py ms17 SVGA256.DRV MS286.DRV
python -B R3/tests.py SVGA256.DRV 256_1280.DRV
~~~

Se puede pasar --nasm con la ruta al ensamblador. El archivo MS286.DRV resultante debe tener SHA-256 `641c606a83dd78a0123f732af7a30c72c343cfbfbc11095858d75cb6254f4ed1`. El constructor comprueba los hashes antes de escribir. Para reproducir BL22 sin cambios usar `python -B build.py bl22 256_1280.DRV BL286.DRV`. Las variantes ms15 y ms16 se conservan como controles. El subdirectorio R3 conserva el nombre utilizado por los ensambladores y contiene también el ensayo de R4.

Con Windows cerrado, guardar una copia del disco y de SYSTEM.INI. En una instalación VGA de prueba sobre ET4000AX, copiar el nuevo MS286.DRV a WINDOWS\SYSTEM, indicar display.drv=MS286.DRV en [boot] y resolution=1, 2 o 3 en [svga256.drv] según la resolución. Reiniciar con WIN /S /B. Verificar la carga en BOOTLOG.TXT y el texto en el Administrador de programas. Para volver a la configuración previa, arrancar en DOS y restaurar SYSTEM.INI desde la copia. Las notas históricas NOTAS-R3.md describen también el perfil de Cirrus. La discrepancia que mencionan para Microsoft corresponde a revisiones anteriores.

Para ensayar los mapas de bits, compilar probe.c con Open Watcom para Win16 mediante `wcl -bt=windows -l=windows -ml -2 -s probe.c`. Guardar cualquier C:\VTEST.LOG anterior. Ejecutar el programa en una sesión aislada y salir normalmente a DOS. Cada SCAN registra identificador, profundidad, altura visible y retorno. Cada PIX registra identificador, altura fuente, píxeles incorrectos y cambios fuera de la región. Las muestras FREE de USER, GDI y memoria se mantuvieron constantes y el banco completó 64 ciclos por sesión.

## DOOM16 R10 sobre WfW 3.11

El núcleo medido es la demo de combate E1M3. Los FPS representan 80 cuadros consecutivos después del primero. Cada par compara VGA.DRV con el nuevo controlador en la misma tarjeta. Un porcentaje negativo indica menor velocidad en SVGA.

| MHz | Tarjeta | Modo | Revisión | FPS VGA | FPS SVGA | Diferencia |
|---:|---|---|---|---:|---:|---:|
| 25 | Cirrus GD5428 | FAST | BL22 | 2,02 | 1,90 | -5,75 % |
| 25 | Tseng ET4000AX | FAST | MS17 | 2,02 | 1,87 | -7,20 % |
| 25 | Cirrus GD5428 | TINY | BL22 | 2,30 | 2,23 | -2,92 % |
| 25 | Tseng ET4000AX | TINY | MS17 | 2,30 | 2,21 | -3,80 % |
| 12,5 | Cirrus GD5428 | FAST | BL22 | 1,21 | 1,14 | -5,66 % |
| 12,5 | Tseng ET4000AX | FAST | MS17 | 1,21 | 1,12 | -7,47 % |
| 12,5 | Cirrus GD5428 | TINY | BL22 | 1,38 | 1,34 | -2,86 % |
| 12,5 | Tseng ET4000AX | TINY | MS17 | 1,38 | 1,33 | -3,92 % |

VGA.DRV obtuvo más cuadros por segundo en los pares probados. Para jugar con esta compilación conviene usar VGA y TINY. Los controladores SVGA permiten mantener el escritorio en 256 colores.

### Ventana posterior a la apertura de audio

En 2 de las 16 pasadas, la primera apertura de audio devolvió 4 y el reintento de R10 devolvió 0 antes del cuadro 16 (VM 324 ms17 FAST, VM 324 ms17 TINY). Se conservan ambos códigos. Para comprobar si esto explica la diferencia, se calculan también los FPS de los 64 cuadros entre RATE 16 y RATE 80, cuando el sonido ya estaba abierto en todos los casos. La ventana principal de 80 cuadros incluye el arranque del audio.

| MHz | Tarjeta | Modo | FPS VGA | FPS SVGA | Diferencia |
|---:|---|---|---:|---:|---:|
| 25 | Cirrus GD5428 | FAST | 2,02 | 1,90 | -5,72 % |
| 25 | Tseng ET4000AX | FAST | 2,02 | 1,87 | -7,23 % |
| 25 | Cirrus GD5428 | TINY | 2,30 | 2,24 | -2,88 % |
| 25 | Tseng ET4000AX | TINY | 2,30 | 2,22 | -3,80 % |
| 12,5 | Cirrus GD5428 | FAST | 1,22 | 1,15 | -5,61 % |
| 12,5 | Tseng ET4000AX | FAST | 1,22 | 1,13 | -7,35 % |
| 12,5 | Cirrus GD5428 | TINY | 1,38 | 1,34 | -2,88 % |
| 12,5 | Tseng ET4000AX | TINY | 1,38 | 1,33 | -3,87 % |


Una VM aislada por vez, 80286, 8 MiB, resolución de escritorio de 640 × 480, MS-DOS 6.22, WIN /S, Sound Blaster 1.5 y sonido activo. Se reinició Windows entre pruebas. El orden fue VGA FAST, SVGA FAST, SVGA TINY, VGA TINY. Una pasada por combinación. Se compararon las primeras once muestras de posición, entrada y jugador y los primeros ocho hitos de la demo hasta el paso 512 con seis bajas. Se verificaron los registros de carga del controlador, apertura y cierre de audio, salida del juego y regreso a DOS.

Se usó el reloj GetTickCount del invitado. RATE 80 excluye la carga y el primer cuadro. El paso del reloj ronda 55 ms. Los tiempos engine_ms_sample y present_ms_sample en DOOM16.csv promedian diez muestras espaciadas ocho cuadros. La segunda medida incluye la conversión y el dibujo y puede incluir otros costes de la aplicación. Es una estimación, no el tiempo puro del controlador.

DOOM16 R10 usa un mapa compatible de cuatro planos y BitBlt en VGA. Con los controladores de 256 colores convierte a un DIB de cuatro bits y llama a SetDIBitsToDevice. La aplicación no usa el valor devuelto para decidir cómo dibujar el siguiente cuadro. Por tanto, el contraste de FPS compara las rutas completas de presentación. No permite atribuir una penalización a la corrección de retorno en MS17 ni generalizar a otros niveles, ordenadores físicos o una certificación Performance.

### Repetir la medición

Usar una copia propia de DOOM16 R10 y su WAD. Guardar cada C:\D16.LOG antes de lanzar otra prueba porque el juego añade líneas al registro. Lanzar DOOM16.EXE SAMPLE DEMO FAST o DOOM16.EXE SAMPLE DEMO TINY. No introducir controles ni pausar. Esperar a REPLAY 512 y RATE 80, salir con Esc y cerrar Windows. Conservar cada registro con un nombre diferente. Comparar dos registros del mismo modo con `python -B bench.py VGA.LOG SVGA.LOG`. El lector exige el control VGA primero y coteja los estados. La identidad del controlador concreto se verifica aparte en BOOTLOG.TXT.

- DOOM16.EXE SHA-256 `cb2031d5790de9978e0c520ccedf6f57ec9f4d3c9b3280e8c52a6c83b75bf797`
- DOOM1.WAD SHA-256 `1d7d43be501e67d927e415e0b8f3e29c3bf33075e859721816f652a526cac771`

El ZIP incluye el código de los parches, el lector de registros, el banco Win16, la documentación y los resultados tabulados. El juego, los controladores propietarios y los medios de instalación quedan fuera.
