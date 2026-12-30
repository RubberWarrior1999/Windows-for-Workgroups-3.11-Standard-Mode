# Primer uso de Mail y Schedule+ con datos nuevos

Con la VM cerrada y el escritorio/red ya instalados, `prepare_groupware.py`
crea otra imagen y añade únicamente un MSMAIL.INI público con el iniciador
original `CustomInitHandler=WGPOMGR.DLL,10`. Rechaza perfiles ya existentes,
MMF, CAL y postoffices; no crea ni importa cuentas o archivos privados.

```powershell
python .\prepare_groupware.py `
  --disk C:\instalaciones\red-configurada\network-stage.img `
  --output C:\instalaciones\primer-correo
```

Arranque la copia y abra el icono Microsoft Mail. Siga el asistente original
para crear un postoffice privado en una carpeta propia, por ejemplo C:\WGPO,
y su primer administrador. Elija nombres y contraseñas propios. Compruebe
visualmente todos los campos antes de confirmar. La herramienta no asigna
contraseñas ni fabrica una respuesta de inicio de sesión.

Después del Inbox real, use el Postoffice Manager original para añadir usuarios
de prueba. La creación de un usuario no demuestra entrega de correo: deben
comprobarse el inicio de sesión del destinatario y los mensajes/adjuntos reales.
La imagen generada contiene programas propietarios y datos privados; no forma
parte de una distribución pública.

Abra Schedule+ con la misma cuenta legítima. En el primer uso puede pedir
confirmar la contraseña antes de crear su calendario. Mantenga una fecha
admitida por la aplicación original; la referencia usa9 de diciembre de1994.
Cree una cita, ciérrela normalmente y use Export Appointments, formato Text,
para comprobar asunto y horario completos. Después de salir de Windows y
arrancar en frío, exporte de nuevo y compare los bytes. Los CAL local y del
postoffice pueden tener representaciones binarias distintas: no asuma que
deban coincidir byte a byte ni edite su formato.

## Perfiles distintos en una misma máquina

En la edición probada, poner una ruta en OfflineMessages no seleccionó otro
MMF. Mail abrió MSMAIL.MMF y rechazó correctamente al usuario distinto de su
propietario. Ese negativo se conserva. No suprima el error ni modifique el MMF.

El procedimiento histórico validado conserva primero el INI y el MMF propios:
salga de Mail mediante Exit and Sign Out y de Windows normalmente. En DOS,
guarde MSMAIL.INI y renombre MSMAIL.MMF a un nombre8.3 propio que todavía no
exista, por ejemplo ADMIN.MMF. Conserve su hash y no sobrescriba otra copia.
Prepare el INI público del segundo perfil con su Login y el ServerPath real,
retirando las opciones de primer uso y de contraseña en caché que correspondan.
Mail debe crear un MSMAIL.MMF nuevo mediante el inicio de sesión original del
segundo usuario. Nunca copie el MMF del administrador para hacerlo pasar por
el del otro usuario ni cambie sus cabeceras o controles de acceso.

Para volver al primer perfil, cierre ambas aplicaciones, conserve el MMF del
segundo con otro nombre y restaure el INI/MMF del primero sin sobrescrituras.
Esta secuencia no equivale a dos equipos independientes. NetDDE, SPX, Mail,
Schedule+ y ClipBook entre equipos requieren sus campañas separadas.

Calificación local: sobre la instalación pública nueva se ejecutó el asistente
original, que creó 104 archivos del postoffice y un MMF nuevo, abrió Inbox y
cerró normalmente. Schedule+ creó sus calendarios y una cita; su exportación
Text de 72 bytes volvió a ser idéntica tras un arranque en frío. Mail también
reabrió la cuenta existente e Inbox en frío y salió normalmente a DOS, sin
recrear el postoffice ni alterar calendarios/exportaciones. No se importaron
datos de usuario. Se conservaron los negativos de preparación y observación.
El selector MMF incorrecto de la versión preliminar permanece eliminado.
Las comunicaciones entre equipos y la estabilidad Strict global continúan
pendientes. No es todavía una Release Candidate completa.
