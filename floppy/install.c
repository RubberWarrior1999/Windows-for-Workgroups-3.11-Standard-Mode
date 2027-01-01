/* R5 desktop installer. 16-bit Open Watcom, DOS 6.22, 80286.
   Each stream is raw DEFLATE, without a preset dictionary. The file
   names, lengths and CRCs come from the build, never from archive paths. */
typedef unsigned char byte;
typedef unsigned short word;
typedef unsigned long dword;

static void say(const char *);
#pragma aux say = "mov ah,9" "int 21h" parm [dx] modify [ax]
static void quit(void);
#pragma aux quit = "mov ax,4c01h" "int 21h" aborts
static word key(void);
#pragma aux key = "mov ah,8" "int 21h" "xor ah,ah" value [ax]
static int openvol(char *);
#pragma aux openvol = "mov ax,3d00h" "int 21h" "jnc ok" "mov ax,-1" "ok:" parm [dx] value [ax]
static int create(char *);
#pragma aux create = "xor cx,cx" "mov ah,5bh" "int 21h" "jnc ok" "mov ax,-1" "ok:" parm [dx] value [ax] modify [cx]
static int makedir(char *);
#pragma aux makedir = "mov ah,39h" "int 21h" "sbb ax,ax" parm [dx] value [ax]
static int closefile(int);
#pragma aux closefile = "mov ah,3eh" "int 21h" "sbb ax,ax" parm [bx] value [ax]
static int getbytes(int,byte *,word);
#pragma aux getbytes = "mov ah,3fh" "int 21h" "jnc ok" "mov ax,-1" "ok:" parm [bx] [dx] [cx] value [ax]
static int putbytes(int,byte *,word);
#pragma aux putbytes = "mov ah,40h" "int 21h" "jnc ok" "mov ax,-1" "ok:" parm [bx] [dx] [cx] value [ax]

typedef struct { char *name; dword size, crc; } File;
#include "files.h"
static byte win[32768], input[512], lengths[320];
static word audio;
static word pos, avail, bitbuf, nbits, wp;
static int src, dst;
static dword count, limit, crc, table[256];
#include "upgrade.h"
static void fail(void) {
    say("\r\nError. Check disks. Partial files possible.\r\n$");
    quit();
}
static word nextbyte(void) {
    if (pos == avail) {
        int n = getbytes(src, input, sizeof input);
        if (n <= 0) fail();
        avail = n;
        pos = 0;
    }
    return input[pos++];
}
static word bits(word n) {
    word v;
    /* All single reads <= 8 bits. */
    if (nbits < n) {
        bitbuf |= nextbyte() << nbits;
        nbits += 8;
    }
    v = bitbuf & ((1u << n) - 1);
    bitbuf >>= n;
    nbits -= n;
    return v;
}
static word extra(word n) {
    word v;
    if (n <= 8) return bits(n);
    v = bits(8);
    return v | (bits(n-8) << 8);
}
static void emit(byte b) {
    if (count >= limit) fail();
    crc = (crc >> 8) ^ table[(byte)(crc ^ b)];
    win[wp++] = b;
    count++;
    if (!(wp & 4095)) {
        if (putbytes(dst, win + (wp - 4096), 4096) != 4096) fail();
        wp &= 32767;
    }
}

/* Canonical Huffman codes in order of bit length and symbol number. */
typedef struct { word freq[16], sym[288]; } Tree;
static Tree literal, distance;
static void build(Tree *t, byte *lens, word n) {
    word i, off[16], space = 1;
    for (i=0;i<16;i++) t->freq[i]=0;
    for (i=0;i<n;i++) t->freq[lens[i]]++;
    off[1]=0;
    for (i=1;i<=15;i++) {
        space <<= 1;
        if (t->freq[i]>space) fail();
        space -= t->freq[i];
        if (i<15) off[i+1]=off[i]+t->freq[i];
    }
    for (i=0;i<n;i++) if (lens[i]) t->sym[off[lens[i]]++]=i;
}
static word symbol(Tree *t) {
    word i, code=0, start=0;
    for (i=1;i<=15;i++) {
        code = (code<<1) | bits(1);
        if (code<t->freq[i]) return t->sym[start+code];
        code -= t->freq[i];
        start += t->freq[i];
    }
    fail();
    return 0;
}
static void trees(word kind) {
    static byte order[]={16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15};
    word i,n,m,k,s,repeat,value;
    if (kind==1) {
        for (i=0;i<320;i++)
            lengths[i]=(i<144)?8:(i<256)?9:(i<280)?7:(i<288)?8:5;
        n=288; m=32;
    } else {
        n=257+bits(5); m=1+bits(5); k=4+bits(4);
        if (n>286 || m>32) fail();
        for (i=0;i<19;i++) lengths[i]=0;
        for (i=0;i<k;i++) lengths[order[i]]=bits(3);
        build(&literal,lengths,19);
        i=0;
        while (i<n+m) {
            s=symbol(&literal);
            if (s<16) { lengths[i++]=s; continue; }
            if (s==16 && !i) fail();
            value=s==16?lengths[i-1]:0;
            repeat=s==16?3+bits(2):s==17?3+bits(3):11+bits(7);
            if (i+repeat>n+m) fail();
            while (repeat--) lengths[i++]=value;
        }
    }
    if (!lengths[256]) fail();
    build(&literal,lengths,n);
    build(&distance,lengths+n,m);
}
static void inflate(File *file) {
    word last,kind,s,n,d,e;
    int f;
    count=0; limit=file->size; wp=nbits=bitbuf=0; crc=~0UL;
    dst=create(destination(file->name));
    if (dst<0) fail();
    do {
        last=bits(1); kind=bits(2);
        if (kind==3) fail();
        if (!kind) {
            nbits=bitbuf=0;
            n=extra(16);
            if ((word)~n!=extra(16)) fail();
            while(n--) emit((byte)nextbyte());
            continue;
        }
        trees(kind);
        for (;;) {
            s=symbol(&literal);
            if (s<256) { emit((byte)s); continue; }
            if (s==256) break;
            if (s>285) fail();
            if (s<265) n=s-254;
            else if (s==285) n=258;
            else {
                s-=261; e=s>>2;
                n=3+((4+(s&3))<<e)+extra(e);
            }
            s=symbol(&distance);
            if (s>=30) fail();
            if (s<4) d=s+1;
            else {
                e=(s>>1)-1;
                d=1+((2+(s&1))<<e)+extra(e);
            }
            if (!d || d>count) fail();
            while (n--) emit(win[(wp-d)&32767]);
        }
    } while (!last);
    n=wp&4095;
    if (n && putbytes(dst,win+(wp-n),n)!=n) fail();
    if (closefile(dst) || count!=limit || ~crc!=file->crc) fail();
    /* Read the closed file back, independently of the decompression window. */
    f=openvol(destination(file->name));
    if (f<0) fail();
    crc=~0UL; count=0;
    for (;;) {
        int got=getbytes(f,win,4096);
        if (got<0) fail();
        if (!got) break;
        count+=got;
        for (s=0;s<got;s++) crc=(crc>>8)^table[(byte)(crc^win[s])];
    }
    if (closefile(f) || count!=limit || ~crc!=file->crc) fail();
}

/* After CRC and disk verification reuse the DEFLATE window. The manifest
   authenticates the input template, which we keep for DOS recovery. */
static void configure_audio(void) {
    char *ini=upgrade?NEW "\\SYSTEM.INI":LIVE "\\SYSTEM.INI";
    char *backup=upgrade?NEW "\\SYSTEM.S2":LIVE "\\SYSTEM.S2";
    char *temp=upgrade?NEW "\\SYSTEM.S3":LIVE "\\SYSTEM.S3";
    char *s=(char*)win,*start=s+8192,*p=start;
    int n,seen=0;
    if(!audio)return;
    if(!missing(backup)||!missing(temp))fail();
    n=readsmall(ini,win,4096);
    if(n<=0)fail();
    while(*s){
        if(s==(char*)win||s[-1]=='\n'){
            if(starts(s,"wave=")||starts(s,"midi=")||starts(s,"[sndblst.drv]"))fail();
            if(starts(s,"[drivers]\r\n")){
                if(seen++)fail();
                p=append(p,"[drivers]\r\nwave=sndblst2.drv\r\nmidi=sndblst2.drv\r\n");
                s+=11;
                continue;
            }
        }
        *p++=*s++;
    }
    if(!seen||s!=(char*)win+n)fail();
    p=append(p,"\r\n[sndblst.drv]\r\nport=");
    p=append(p,audio<=2?"220":"240");
    p=append(p,audio&1?"\r\nint=5":"\r\nint=7");
    p=append(p,"\r\ndmachannel=1\r\n");
    store_new(temp,(byte*)start,p-start);
    if(movefile(ini,backup))fail();
    if(movefile(temp,ini)){
        if(movefile(backup,ini))say("\r\nRestore SYSTEM.S2 to SYSTEM.INI.$");
        fail();
    }
    say("\r\nAudio on. Backup SYSTEM.S2.$");
}

void install(void) {
    word i,j,k=0;
    dword c;
    upgrade=0;audio=1;
    for(;;){
    say("\r\nWfW 3.11 Standard Mode / R5 / 286\r\n"
        "Boot clean MS-DOS. 32 MiB free. Back up first.\r\n"
        "A = Audio: $");
    if(!audio)say("Off\r\n$");
    else{
        say("Sound Blaster 1.5 DMA1 $");
        say(audio<=2?"220h $":"240h $");
        say(audio&1?"IRQ5\r\n$":"IRQ7\r\n$");
    }
    say("No SB? A then N.\r\n"
        "U Upgrade 3.x   R Restore   Esc Quit\r\n"
        "Y = Clean install on C: $");
    i=upper(key());
    if(i!='A')break;
    say("\r\nSB DMA1. Match jumpers.\r\n"
        "1 220h IRQ5   2 220h IRQ7   3 240h IRQ5   4 240h IRQ7\r\n"
        "N Off   Esc Back: $");
    do{i=upper(key());}while(i!=27&&i!='N'&&(i<'1'||i>'4'));
    if(i!=27)audio=i=='N'?0:i-'0';
    }
    if(i=='R'){restore_old();return;}
    if(i=='U')begin_upgrade();
    else {
        if(i!='Y')quit();
        if (makedir("C:\\WINDOWS") || makedir("C:\\WINDOWS\\SYSTEM") ||
            makedir("C:\\NET") || makedir("C:\\TEMP")) fail();
    }
    for(i=0;i<256;i++) {
        c=i;
        for(j=0;j<8;j++) c=(c>>1)^((c&1)?0xedb88320UL:0);
        table[i]=c;
    }
    for (i=0;i<VOLUMES;i++) {
        for (;;) {
            src=openvol(volumes[i]);
            if (src>=0) break;
            say("\r\nInsert disk with $"); say(labels[i]);
            say(" in A: and press Enter (Esc to stop).$");
            if (key()==27) quit();
        }
        say("\r\nReading $"); say(labels[i]);
        pos=avail=0;
        while (k<ends[i]) { inflate(&files[k++]); say(".$"); }
        if (pos!=avail || getbytes(src,input,1)!=0 || closefile(src)) fail();
    }
    configure_audio();
    if(upgrade)finish_upgrade();
    say("\r\nFiles verified. Remove floppy. See C:\\CONFIG.R5 and C:\\WFW.BAT.\r\n$");
}
