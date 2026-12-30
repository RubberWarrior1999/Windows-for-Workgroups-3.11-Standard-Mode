# Error 55 durante el inicio simultáneo de dos conexiones SMB

El ajuste se ejecuta en el anfitrión que coordina dos invitados con relojes
controlados. Afecta a la entrega de tramas en el enlace privado del banco.
Una VM normal y una máquina física ignoran el módulo. Un error 55 en otra
red requiere su propio diagnóstico.

## Integración en un coordinador existente

Con el perfil de red ya preparado y ambos servidores listos, inicie los dos
NET USE en el mismo instante emulado. Guarde el reloj común inmediatamente
después de soltar las teclas. Importe [pairlab.py](pairlab.py) desde este
directorio o copie PAIRLAB.PY del primer disquete al anfitrión con ese nombre
en minúsculas. No se instala en C: ni se ejecuta dentro de Windows.

```python
from pairlab import connection_round

# Al soltar las teclas, una sola vez
if a.ms != b.ms:
    raise ValueError("guest clocks must start together")
launch_ms = a.ms

# Dentro del bucle existente, una vez por ronda de conexión
elapsed_ms = a.ms - launch_ms
connection_round(a, b, elapsed_ms, deliver)
```

Cada extremo aporta `step(ms)` y `ms` en milisegundos emulados. La función
`deliver(origen, destino)` del banco vacía la salida del origen, la entrega
al otro equipo y conserva las trazas. El coordinador sigue siendo responsable
del aislamiento, admisión, límites de tiempo, errores y cierre de las VM.
Use este paso mientras se establecen las conexiones. Después se puede volver
al bucle normal. El módulo carece de dependencias externas y no abre sockets.

Se calcula el intervalo **una sola vez por ronda**. Durante los primeros
1.200 ms cada invitado avanza 1 ms. Después se usan 40 ms. Se vacía cada
tarjeta justo después de su paso, antes de avanzar el extremo opuesto.
Calcular de nuevo el intervalo a mitad de una ronda desincroniza los relojes.

## Evidencia y alcance

En los ensayos de laboratorio 007 y 009 hubo un rechazo LLC (FRMR) antes de
completar SMB. Con los mismos discos que 007, en 017 y 018 se adelantó por
turnos cada extremo. En ambos órdenes hubo 133 tramas, dos lecturas exactas
de 79 bytes, desconexiones correctas y cero reintentos. Reducir el paso a
5 ms había producido resultados distintos según el orden de ejecución.

El ajuste conserva los ejecutables originales. No introduce reintentos
automáticos ni oculta los errores de NET USE. En un entorno sin control de
pasos, establecer una conexión primero y la otra después es una forma de
diagnóstico. No se ha comprobado este caso en hardware físico.

Prueba local sin imágenes ni emulador

```sh
python tests/check_pairlab.py
```

El generador FAT12 añade PAIRLAB.PY y RED55.TXT al primer volumen de cada
juego, después de INSTALL.EXE y de R5D01.PAK. Los archivos auxiliares
quedan fuera de los 623 archivos del escritorio y del índice del instalador.
No se necesitan disquetes adicionales.
