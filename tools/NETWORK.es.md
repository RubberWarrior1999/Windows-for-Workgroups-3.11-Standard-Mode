# Etapa de red original, sobre una copia cerrada

Esta etapa nunca modifica el disco de entrada. Cree siempre un destino nuevo
y cierre primero su VM. Conserve el disco anterior, sus hashes y sus medios.
No conecte la red de laboratorio a una red pública ni use máquinas ajenas.

Con el escritorio nuevo ya inicializado, prepare el instalador original:

```powershell
python .\network_stage.py setup-media `
  --disk C:\instalaciones\escritorio-cerrado.img `
  --msclient-disk1 C:\medios\msclient-disk1 `
  --msclient-disk2 C:\medios\msclient-disk2 `
  --output C:\instalaciones\red-setup
```

Las entradas son los dos directorios originales de archivos de instalación
comprimidos de MSClient, no la expansión de los ejecutables instalada. Se
exigen los 76 nombres y contenidos exactos de MSCLIENT-SETUP-SOURCES.json.
El programa rechaza un disco que ya tenga WFWSYS.CFG, SHARES.PWL o NCSOURCE.

Arranque la copia `network-stage.img` en su VM aislada. El instalador original
de MSClient crea normalmente las políticas y la identidad. Use C:\NET, el
perfil NE2000 original y una identidad propia. La configuración siguiente
admite el perfil original conocido con NWLink y NDISHLP, y lo transforma en
NetBEUI de16bits; otros perfiles se rechazan. Finalice mediante F3 cuando el
instalador muestre Installation Complete. Cierre la VM antes de continuar.

Prepare otra copia, usando el resultado real del instalador:

```powershell
python .\network_stage.py configure `
  --disk C:\instalaciones\red-setup\network-stage.img `
  --wg1049 C:\medios\wg1049-expandido `
  --dos622-disk2 C:\medios\dos622\Disk02.img `
  --dos622-supplement 'C:\medios\dos622\Disk04 - Supplementary.img' `
  --output C:\instalaciones\red-configurada
```

Se restauran NET.EXE, NET.MSG y NETH.MSG originales de WG1049 porque el
instalador MSClient los sustituyó con sus versiones de cliente. Se conservan
byte a byte las políticas nuevas. Solo se editan INI públicos y AUTOEXEC.
La identidad de Windows/NetDDE se toma del ComputerName recién creado por el
instalador, sin inventar otro nombre ni importar formatos protegidos.

SHARE.EX_ de DOS6.22 es KWAJ. Se deja comprimido y el lote usa EXPAND.EXE
original del suplemento, seguido de SHARE.EXE original. Nunca se sustituye
por un descompresor supuesto ni se modifican binarios DOS. Se exige SHA-256:

- Disk2: `e1d48a415495a17d65316d5328a91d7df0910fb1e42b0b07e7dbf8a4b4df305a`.
- Suplemento: `774ea0611b5602133f7719339294eb6936d1256bb534733ecdd9c9de47e57090`.

El nuevo lote inicia cliente/servidor y enumera recursos mediante NET SHARE.
No vuelve a crear recursos en cada arranque: eso causó el negativo histórico
2118 de recurso ya existente. Tampoco incrusta credenciales, inicia sesión
como un usuario del laboratorio ni conecta unidades remotas automáticamente.
La definición de recursos propios y NET LOGON/NET USE deben realizarse por las
interfaces originales, con sus cuentas y destinos aislados. Print Manager
permanece original; se configura TTY/LPT1 y PrintBanner=Simple. La presencia
de esos ajustes todavía requiere pruebas reales de datos, colas y recuperación.

El recibo NETWORK-STAGE-INPUTS.json certifica solamente preparación, preservación
de entrada y cambios enumerados. No convierte el arranque, una enumeración o
un icono en compatibilidad de servidor, NetDDE remoto o trabajo en grupo.
No crea postoffices, buzones, calendarios ni datos de usuarios.

## Primera activación del servidor y NetDDE

En una instalación nueva, NET START SERVER y una lista de recursos vacía no
bastaron para dar de alta el primer recurso DDE: la API original3.11 devolvió
Access denied. El control equivalente pasó después de publicar mediante NET
una carpeta propia y el destino de impresora emulado. No se copiaron políticas
ni definiciones DDE, ni se modificaron programas de Microsoft.

Para reproducir el perfil de servidor del laboratorio aislado, con el cliente
y servidor originales iniciados y antes de WIN, publique una sola vez los
recursos propios de prueba:

```dos
NET SHARE LAB=C:\LAB /FULL /YES
NET SHARE PRN286=LPT1 /FULL /YES
NET SHARE
```

C:\LAB es la carpeta de prueba nueva creada por esta herramienta; LPT1 es la
impresora emulada del perfil. Para otros destinos elija expresamente sus
propios nombres/rutas y permisos mediante las interfaces originales. Si los
recursos ya existen, consulte NET SHARE y sus detalles; no repita las órdenes
de creación ni ignore el error2118. El arranque normal posterior conserva la
enumeración y restauración originales, sin volver a crear los recursos.

La condición probada incluye ambos recursos; no identifica cuál de ellos es
mínimo ni autoriza a extrapolar a otras configuraciones. Las aplicaciones
deben crear sus recursos DDE mediante las APIs originales. No edite ni importe
la base [DDEShares] para simular un alta correcta. La mera carga de NETDDE o
CLIPSRV sigue sin demostrar intercambio remoto de datos.
