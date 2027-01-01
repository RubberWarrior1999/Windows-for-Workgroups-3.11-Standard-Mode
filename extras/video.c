/* Offline R5 video setup. Build with Open Watcom -bt=dos -ms -2.
   Only the stock VGA line is replaced. Other drivers and settings survive. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <io.h>
#include "drivers.h"

#ifdef TEST_FILES
#define WIN "test\\"
#define DISK "source\\"
#else
#define WIN "C:\\WINDOWS\\"
#define DISK "A:\\"
#endif
#define INI WIN "SYSTEM.INI"
#define BACK WIN "SYSTEM.VGA"
#define TEMPINI WIN "VIDEO.NEW"
#define OLD WIN "VIDEO.OLD"
#define LINE "display.drv=vga.drv"
static char ini[16384], out[16640], check[16640];
static unsigned char buffer[4096];

static int read_ini(const char *path, char *data, unsigned cap) {
    FILE *fp=fopen(path,"rb");
    unsigned n;
    int good;
    if (!fp) return 0;
    n=fread(data,1,cap,fp);
    good=n && n<cap && feof(fp) && !ferror(fp) && !memchr(data,0,n);
    if (fclose(fp) || !good) return 0;
    data[n]=0;
    return 1;
}

static int patch(int tseng) {
    const char *mode=tseng ? "\r\n[svga256.drv]\r\nresolution=1\r\n" :
        "\r\n[CLVGA]\r\nDPI=96\r\nVideoMode=95\r\nCursor=0\r\n";
    char *s=ini, *end, *found=NULL;
    int boot=0;
    while (*s) {
        end=strchr(s,'\n');
        if (!end || end==s || end[-1]!='\r') return 0;
        if (*s=='[') boot=!strnicmp(s,"[boot]\r\n",8);
        if (!strnicmp(s,"[CLVGA]",7) || !strnicmp(s,"[svga256.drv]",13)) return 0;
        if (!strnicmp(s,"display.drv",11)) {
            if (!boot || found || strnicmp(s,LINE "\r\n",sizeof(LINE)+1)) return 0;
            found=s;
        }
        s=end+1;
    }
    if (!found) return 0;
    memcpy(out,ini,found-ini);
    strcpy(out+(found-ini),tseng ? "display.drv=MS286.DRV" : "display.drv=BL286.DRV");
    strcat(out,found+strlen(LINE));
    strcat(out,mode);
    return 1;
}

static int exclusive(const char *name) {
    return open(name,O_BINARY|O_WRONLY|O_CREAT|O_EXCL,S_IREAD|S_IWRITE);
}

/* Compare with the pinned CRC of the privately built driver, including
   a complete second read of the destination. Never truncate an old file. */
static int transfer(const char *name,int fd,unsigned long expected) {
    FILE *fp=fopen(name,"rb");
    unsigned i,n,b;
    unsigned long crc=0xffffffffUL;
    int good=1;
    if (!fp) return 0;
    while ((n=fread(buffer,1,sizeof(buffer),fp))!=0) {
        if (fd>=0 && write(fd,buffer,n)!=(int)n) {good=0;break;}
        for (i=0;i<n;i++) {
            crc^=buffer[i];
            for (b=0;b<8;b++) crc=(crc>>1)^((crc&1)?0xedb88320UL:0);
        }
    }
    good=good && feof(fp) && !ferror(fp) && (crc^0xffffffffUL)==expected;
    return fclose(fp)==0 && good;
}

static int setup(int tseng) {
    const char *src=tseng ? DISK "MS286.DRV" : DISK "BL286.DRV";
    const char *dst=tseng ? WIN "SYSTEM\\MS286.DRV" : WIN "SYSTEM\\BL286.DRV";
    unsigned long crc=tseng?MS_CRC:BL_CRC;
    int fd,good;
    if (!access(BACK,0) || !access(TEMPINI,0) || !access(OLD,0) ||
        !read_ini(INI,ini,sizeof(ini)) || !patch(tseng)) return 0;
    if (access(dst,0)) {
        fd=exclusive(dst);
        if (fd<0) return 0;
        good=transfer(src,fd,crc);
        if (close(fd) || !good) {remove(dst);return 0;}
    }
    if (!transfer(dst,-1,crc)) return 0;
    fd=exclusive(TEMPINI);
    if (fd<0) return 0;
    good=write(fd,out,strlen(out))==(int)strlen(out);
    if (close(fd) || !good || !read_ini(TEMPINI,check,sizeof(check)) ||
        strcmp(check,out)) return 0;
    if (rename(INI,BACK)) return 0;
    if (rename(TEMPINI,INI)) {
        if (rename(BACK,INI)) puts("Recover SYSTEM.INI from SYSTEM.VGA in DOS.");
        return 0;
    }
    puts("SVGA286 installed. Start with WIN /S /B. For VGA use A:\\VIDEO R.");
    return 1;
}

static int restore(void) {
    if (!read_ini(BACK,ini,sizeof(ini)) || !read_ini(INI,check,sizeof(check)) ||
        !patch(1) || (strcmp(check,out) && (!patch(0) || strcmp(check,out)))) {
        puts("Check SYSTEM.VGA and SYSTEM.INI manually. Changes detected.");
        return 0;
    }
    if (!access(OLD,0) || rename(INI,OLD)) return 0;
    if (rename(BACK,INI)) {
        if (rename(OLD,INI)) puts("Recover SYSTEM.INI from SYSTEM.VGA in DOS.");
        return 0;
    }
    if (remove(OLD)) puts("VGA restored. Keep VIDEO.OLD for inspection.");
    return 1;
}

int main(int argc,char **argv) {
    int ok;
    if (argc!=2 || getenv("windir")) {
        puts("Exit Windows first. Run A:\\VIDEO T (ET4000AX), C (GD5428) or R (restore VGA).");
        return 1;
    }
    if (!stricmp(argv[1],"R")) ok=restore();
    else if (!stricmp(argv[1],"C")) ok=setup(0);
    else if (!stricmp(argv[1],"T")) ok=setup(1);
    else return 1;
    puts(ok ? "VIDEO_OK" : "VIDEO_STOP. Check VGA, backups, disk and free space.");
    return ok?0:1;
}
