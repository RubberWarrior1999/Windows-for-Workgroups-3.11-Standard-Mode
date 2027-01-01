# Building the TCP286 floppy locally

This kit contains the Win16 installer, an assembly verifier and a FAT12 image builder. It requires locally held files and excludes third-party drivers, ROMs, operating systems and original media.

Use Python 3 on Windows with the following inputs.

* A locally built Upgrade286 S2 TCP286.IMG with SHA-256 `7a23d2206404eacb9e52365bb840c5004352fb2e86922c798387b5052f05599a`.
* The R5-Upgrade286 recipe directory containing the tools subdirectory and MSCLIENT-SETUP-SOURCES.json.
* An Open Watcom installation with binnt64 and the Win16 headers, the licensed Microsoft Network Client disk 1 files in a directory and NASM 2.16.03.
* A new output directory that does not exist yet. Preserve the source image.

Run the command below from this folder with local paths substituted.

```text
python -B generar.py BASE_IMG R5_PROJECT WATCOM OUTPUT_DIR MSCLIENT_DISK1 --nasm NASM_EXE
```

The compiler uses the 286 instruction target and the large memory model. The builder checks original driver hashes, verifies the Windows NE header and reads back all 44 files from the FAT12 image. The expected SHA-256 with the reference toolchain and no additional OEM profile is `a5474ac76fe72ef38d3c1e5d907e2aabc425d43f75125965f0474ce6ef2663a4`. Use SHA256SUMS.txt and FILES.json to check the result before installation.

Read README.md for recovery. The setup program writes the restore file to the installed system. This edition does not rename recovery files on older installations.
