# Mapa de cambios de Standard Mode para 80286

[Tabla de 228 rangos](offsets.csv) · [Receta de componentes](../tools/COMPONENT-RECIPE.json) · [Huellas R5](../recipes/R5.json)

`offsets.py` separa dos pasos. El primero compara los originales ingleses con el núcleo V6 ya adaptado. El segundo compara V6 con el escritorio R5. Las posiciones de archivo empiezan en cero. Los segmentos NE empiezan en uno. En el CSV `seg14` significa segmento decimal 14. `relative` se mide desde el comienzo del área indicada. `fixupsN` incluye la palabra que cuenta las reubicaciones. `header` comienza en el primer byte del archivo. Las columnas de entrada y salida distinguen los desplazamientos que cambian al mover un segmento. Un guion indica que el rango solo existe a un lado. Hasta ocho bytes se muestran en hexadecimal. Para rangos mayores se publica el SHA-256.

El generador compara código, datos de segmentos y cadenas de reubicaciones por su posición lógica. Los segmentos íntegros que solo se trasladan quedan representados por la tabla NE. Los dos intervalos de la imagen de arranque se agrupan completos. No se debe aplicar el CSV como una lista de escrituras sobre offsets absolutos. Los scripts calculan los destinos y verifican los originales.

## Del material original a V6

| Componente | Punto de cambio en hexadecimal | Acción |
|---|---|---|
| WIN.COM | archivo 11CF, 173A | En la concatenación de WIN.CNF, VGALOGO.LGO y VGALOGO.RLE, 33 → 32 en el nombre de núcleo y FF → 00 en el indicador de modo. |
| WIN.COM | 19C7–1A10, 268F–2694 | Reutilizar el área del mensaje para la ruta /S. Salto cercano y tres NOP hacia el código que vuelve a 2622. Conservar el validador 2B1E–2B5B. |
| SYSTEM.DRV | seg1 + 002F y 009F | Consultar DOS AX=4409h antes de clasificar la unidad. Mantener la alternativa 4408h y el tratamiento de unidad inválida. Rehacer la cadena de importación con el operando 0037. |
| CLIPBRD.EXE | seg12 + 0202, 044C, 04A2, 05B1 | Reparar la propiedad de datos en Topics síncrono y liberar los recursos correspondientes en éxito y fallo. Se actualizan ambas copias instaladas. |

Fuentes de este paso en [loader_patch_tool.py](../tools/loader_patch_tool.py), [system_probe_patch.py](../tools/system_probe_patch.py), [clipbook_topics_patch.py](../tools/clipbook_topics_patch.py) y [core_component_assembly.py](../tools/core_component_assembly.py). El perfil ensayado usa WIN /S.

## De V6 a R5

- **WIN.COM**. En 382E–38BE se instala la rutina propia [draw.asm](../tools/draw.asm) y desde 3B86 se escribe el flujo por planos. Se descodifican las 425 filas originales, se comprueba la matriz de píxeles y se empaquetan los cuatro planos de 360 píxeles por fila. No hay un logotipo incluido en el código.
- **USER.EXE**. La ruta de tabla vacía está en seg14 + 05AD. En seg1 + 64DF se elige el bloque de menor dirección entre listas inactivas de igual extensión. En 7C76 se usa EB y en 7EF2 se sustituye E3 08 por 90 90. Los sitios 0D54 y 0D5F consultan el tamaño antes de aplicar los mínimos 5120 y 2752 a los heaps auxiliares que ya han alcanzado 2048 bytes. Se conserva la llamada importada a LocalShrink. La reserva local final es de 7452 bytes.
- **GDI.EXE**. Se prepara la tabla con LocalHandleDelta. El tratamiento de reducción de regiones modifica seg1 + 5798, 579D, 589D, 58A5, 58D8, 58DD y 58E2. La variante P salta desde 57FD a la extensión, conserva LocalReAlloc, usa JCXZ para evitar la compactación en fallo y añade un enlace a KERNEL.13, LocalCompact(0). Vuelve a 5802. La cadena en 58AA sigue al operando desplazado. El umbral de 1FED vale 4096, la reserva 21440 y la tabla inicial tiene 391 entradas. El tramo de código que empieza en 57FD pasa de 761D a 75DD en el archivo.
- **VGA.DRV**. En seg1 + 06A9 se sustituye `ADD SP,20h / MOV DI,SP` por un salto al código que reproduce el prólogo y comprueba geometría, límites, permisos y desbordamiento. REP STOSW solo sirve al relleno completo blanco o negro de líneas monocromas aptas. Las demás operaciones regresan a 06AE. El segmento 1 retrocede 64 bytes y el 4 avanza 32. El punto 06A9 pasa de 0EE9 a 0EA9 en el archivo.

Las transformaciones están en [win286.py](../tools/win286.py). Sus comprobaciones intermedias distinguen las revisiones. El paso por R4 es intencional.

## Calendario y perfiles adicionales

[patch_v4.py](../tools/patch_v4.py) aplica los límites de la revisión S99 en SCHDPLUS.EXE, MSREMIND.EXE, MSSCHED.DLL y DEMILAYR.DLL. Las constantes de años se tratan según su función, incluidos límites exclusivos. El intervalo de uso es 1980–2099. [alarm_v6.py](../tools/alarm_v6.py) corrige la selección cronológica de avisos fijos en MSSCHED.DLL, segmento decimal 78, entre 0290 y 04C2. Antes, el primer mes recorrido con alarma podía ocultar uno anterior. Se compara la fecha conservada al recorrer las claves. Mantén copias de los calendarios antes de probar la corrección.

[optional-network.json](../recipes/optional-network.json) registra por separado el cambio histórico de la DLL de red NWIPXSPX.DLL 4.10 en el perfil derivado. El desplazamiento de archivo 5619 decimal corresponde a 0001:08B3. `75 0D` pasa a `EB 0D` hacia 08C2 en la ruta de autorreferencia. Este perfil presupone clientes cooperativos y los controladores del banco. La [DLL propia IPX286](../ipx286/USO.es.md) usa otra ABI. Ningún proveedor externo ni las configuraciones de las estaciones se añaden al juego de disquetes.
