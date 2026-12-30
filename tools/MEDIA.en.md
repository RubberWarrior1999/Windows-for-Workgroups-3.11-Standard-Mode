# Prepare original media without executing self-extractors

Supply the exact eight English WfW 3.11 floppy images, six conventional
Windows 3.11 images, and original WG1049, DSK3-1 and DSK3-2 containers listed
in ORIGINAL-MEDIA.json. Hashes identify the tested edition; they do not
authenticate a publisher signature. Supply your own legitimate media.

Run `prepare_media.py --help` for the five input locations and a new output
directory. The tool reads FAT12 and ZIP data and expands SZDD/KWAJ without
executing guest programs. It rejects divergent duplicates, unsafe names,
wrong editions and unsupported compression. Keep MEDIA-PREPARED.json and
do not disable assertions with Python -O.

Use output directories `en`, `win311-en`, `wg1049`, `msclient-expanded1`
as the corresponding install_fresh.py inputs. Supply the three FreeDOS SHARE
artifacts identified in COMPONENT-RECIPE.json separately; they preserve the
historical component recipe, while the installed network uses original DOS
6.22 SHARE. DOS media, NASM and Open Watcom are separate prerequisites.
Follow ../docs/INSTALACION.md for original SYS and desktop initialization.

Use `msclient-disk1` and `msclient-disk2` for the network setup-media stage;
they retain the original compressed files. Follow NETWORK.es.md and
GROUPWARE.es.md for original setup and first-use account/calendar creation.

The KWAJ reader derives from the libmspack work credited in
media_readers/kwaj_lgpl.py, under LGPL-2.1-only; source and COPYING.LIB are
included. No Microsoft payload, extracted files, credentials or user data
are included. Generated media directories remain private.
