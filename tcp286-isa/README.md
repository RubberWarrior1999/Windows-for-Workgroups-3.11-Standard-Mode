# TCP286 for Windows for Workgroups 3.11 on a 286

This local add-on targets MS-DOS 6.22 and the R5 Standard Mode installation. It uses one 1.44 MB FAT12 floppy. Keep licensed media private. Only the selected NDIS 2 network adapter driver is installed.

The automatic setup accepts only two known R5 startup layouts. It requires the exact CONFIG.R5 as CONFIG.SYS, at least 2 MiB free, no TCP286 directory and no existing WINSOCK.DLL under WINDOWS or WINDOWS\SYSTEM. AUTOEXEC.BAT must use DOS CRLF endings, including the final line. The reference DOS profile is

~~~bat
@ECHO OFF
VER
ECHO DOS_READY
~~~

The other accepted profile is the personal VM startup in SETUP.C (MY_BAT, including four trailing spaces on its first line). Setup refuses a customized boot. Preserve any existing configuration and use the [manual reference disk procedure](../docs/TCPIP.md) on a separate backup if needed.

1. Back up the existing DOS installation. Use a clean copy without another active network stack. Set up an isolated Ethernet segment.
2. Start Windows, insert the disk and use **File > Run** in Program Manager. Enter `A:\SETUP.EXE`.
3. Select the adapter manually. For NE1000 and NE2000 match the port and IRQ to the emulated hardware. 3C509B uses the board interrupt configuration. The supplied 3C503 and WD8003E profiles use 300h and IRQ 3. The WD8003E also requires shared RAM at D000h.
4. Choose a different static IPv4 address for each guest on the same /24 network. Example addresses for an isolated pair are 192.0.2.1 and 192.0.2.2. Leave DNS empty unless a local resolver is available.
5. Confirm the installation, remove the floppy and restart. Check the actual NDIS driver name at boot and the static settings in PROTOCOL.INI. The legacy IPCONFIG lease display can be empty for static addresses.
6. Exit Windows to restore the original DOS startup files. Run `C:\TCP286\RETURN.BAT` from DOS. The installer creates this batch file on the hard disk. It verifies the saved files and the restored copies. Restart only after `TCP286_RESTORED` appears. If DOS cannot start normally, press F5 during DOS 6.22 startup and run the same command. If verification fails, inspect the backups and both startup files before rebooting.

The restore operation keeps the TCP286 directory and the backups. Do not install over an existing copy. The 3C507 and Intel EtherExpress 16 entries are experimental. Only setup and rollback have been tested for those profiles. Hardware support in 86Box is still under development.

See the [lab report](CURRENT-STATE.md) for evidence, tested versions and limits.
