/* DOS 6.22, one local volume. Never open an old file for writing.
   The inflate window doubles as scratch space outside decompression. */
#define LIVE "C:\\WINDOWS"
#define OLD "C:\\WINOLD"
#define STAGE "C:\\R5STAGE"
#define NEW "C:\\R5WIN"
#define NETNEW "C:\\R5NET"
#define TMPNEW "C:\\R5TEMP"
#define SAVED "C:\\R5SAVED"
#define MARK "\\R5UP.OK"
static word upgrade;
static char target[100];
static int attrib(char *);
#pragma aux attrib = "mov ax,4300h" "int 21h" "jnc ok" "neg ax" "jmp endp1" "ok: mov ax,cx" "endp1:" parm [dx] value [ax] modify [cx]
static int movefile(char *,char *);
#pragma aux movefile = "push es" "push ds" "pop es" "mov ah,56h" "int 21h" "pop es" "sbb ax,ax" parm [dx] [di] value [ax]
static char *append(char *p,const char *s){
    while(*s)*p++=*s++;
    *p=0;
    return p;
}
static int upper(int c){return c>='a' && c<='z'?c-32:c;}
static int starts(const char *p,const char *s){
    while(*s)if(upper(*p++)!=upper(*s++))return 0;
    return 1;
}
static int equal(const char *p,const char *s){
    while(*s)if(upper(*p++)!=upper(*s++))return 0;
    return *p==0;
}
static int missing(char *p){return attrib(p)==-2;}
static int directory(char *p){int a=attrib(p);return a>=0 && (a&16);}
static void refuse(void){
    say("\r\nUpgrade stopped. Keep all files. See UPGRADE.TXT on disk 1.\r\n$");
    quit();
}
static int readsmall(char *path,byte *p,word cap){
    int f=openvol(path),n;
    if(f<0)return -1;
    n=getbytes(f,p,cap);
    if(closefile(f)||n<0||n>=cap)return -1;
    p[n]=0;return n;
}
static int win3(char *path,int shell){
    int f=openvol(path),n;word off,ver;
    if(f<0)return 0;
    n=getbytes(f,win,4096);
    if(closefile(f)||n<128||win[0]!='M'||win[1]!='Z')return 0;
    off=win[60]+256u*win[61];
    if(win[62]||win[63]||off>n-64||win[off]!='N'||win[off+1]!='E')return 0;
    ver=win[off+62]+256u*win[off+63];
    return shell?(ver==0x300||ver==0x30a||ver==0x30b):ver<=0x30b;
}
static int previous(char *root){
    char buf[80],*base=append(buf,root);
    append(base,"\\WIN.COM");if(attrib(buf)<0||directory(buf))return 0;
    append(base,"\\WIN.INI");if(attrib(buf)<0||directory(buf))return 0;
    append(base,"\\SYSTEM.INI");if(attrib(buf)<0||directory(buf))return 0;
    append(base,"\\SYSTEM\\KRNL286.EXE");if(!win3(buf,0))return 0;
    append(base,"\\PROGMAN.EXE");return win3(buf,1);
}
static void begin_upgrade(void){
    if(!previous(LIVE)||!missing(OLD)||!missing(STAGE)||!missing(LIVE MARK)||
       !missing(NEW)||!missing(SAVED)||!missing(NETNEW)||!missing(TMPNEW)||
       !missing("C:\\WFW.BAT")||!missing("C:\\GRPINIT.EXE")||!missing("C:\\CONFIG.R5")||
       (!missing("C:\\TEMP")&&!directory("C:\\TEMP"))||
       (!missing("C:\\NET")&&!directory("C:\\NET")))refuse();
    say("\r\nWindows 3.x found. Quit all software. Back up C: first.\r\n"
        "Keep 32 MiB free. After verification C:\\WINDOWS becomes C:\\WINOLD.\r\n"
        "Migrate selected preferences. Keep existing NET and TEMP. Y to proceed: $");
    if(upper(key())!='Y')quit();
    if(makedir(STAGE)||makedir(NEW)||makedir(NEW "\\SYSTEM")||
       makedir(NETNEW)||makedir(TMPNEW))refuse();
    upgrade=1;
}
static char *destination(char *name){
    if(!upgrade)return name;
    if(starts(name,LIVE "\\"))append(append(target,NEW),name+10);
    else if(starts(name,"C:\\NET\\"))append(append(target,NETNEW),name+6);
    else if(starts(name,"C:\\TEMP\\"))append(append(target,TMPNEW),name+7);
    else append(append(target,STAGE),name+2);
    return target;
}
static void store_new(char *path,byte *data,word n){
    int f=create(path);word i;
    if(f<0||putbytes(f,data,n)!=n||closefile(f))refuse();
    if(readsmall(path,win+24576,8192)!=n)refuse();
    for(i=0;i<n;i++)if(win[24576+i]!=data[i])refuse();
}
static char *split(char *line){
    while(*line&&*line!='\r'&&*line!='\n')line++;
    while(*line=='\r'||*line=='\n')*line++=0;
    return line;
}
static int number(char *p,word lo,word hi){
    word v=0,n=0;
    if(!*p)return 0;
    while(*p){
        if(*p<'0'||*p>'9'||++n>4)return 0;
        v=v*10+*p++-'0';
    }
    return v>=lo && v<=hi;
}
static void settings(void){
    char *src=(char*)win,*fresh=(char*)win+12288,*out=(char*)win+16384,*next,*q,*line;
    char *values[6];word i,inside=0,used=0;
    static char *keys[]={"Beep=","BorderWidth=","CursorBlinkRate=","DoubleClickSpeed=","KeyboardDelay=","KeyboardSpeed="};
    static word hi[]={0,49,9999,9999,3,31};
    for(i=0;i<6;i++)values[i]=0;
    if(readsmall(LIVE "\\WIN.INI",win,12288)<0){say("\r\nWIN.INI kept in backup only.$");return;}
    if(readsmall(NEW "\\WIN.INI",win+12288,4096)<0)refuse();
    for(;*src;src=next){
        next=split(src);
        if(*src=='[')inside=equal(src,"[windows]");
        if(!inside)continue;
        for(i=0;i<6;i++)if(starts(src,keys[i])){
            q=src;while(*q++!='=');
            if(!i&&audio)continue; /* Keep the new template's Beep=yes. */
            if(i?number(q,(i==2||i==3)?1:0,hi[i]):(equal(q,"yes")||equal(q,"no")))values[i]=q;
        }
    }
    inside=0;
    for(;*fresh;fresh=next){
        next=split(fresh);line=fresh;
        if(*fresh=='[')inside=equal(fresh,"[windows]");
        if(inside)for(i=0;i<6;i++)if(values[i]&&starts(fresh,keys[i])){
            out=append(out,keys[i]);line=values[i];used++;break;
        }
        out=append(append(out,line),"\r\n");
        if(out>(char*)win+23000)refuse();
    }
    if(used){
        store_new(NEW "\\WIN.UPG",win+16384,(word)(out-((char*)win+16384)));
        if(movefile(NEW "\\WIN.INI",STAGE "\\WIN.BAS")||movefile(NEW "\\WIN.UPG",NEW "\\WIN.INI"))refuse();
        say("\r\nPreferences migrated. Original WIN.INI retained.$");
    }
}
static void finish_upgrade(void){
    settings();
    store_new(NEW MARK,(byte*)"R5UP286",7);
    if(missing("C:\\TEMP")&&movefile(TMPNEW,"C:\\TEMP"))refuse();
    if(missing("C:\\NET")&&movefile(NETNEW,"C:\\NET"))refuse();
    if(movefile(STAGE "\\GRPINIT.EXE","C:\\GRPINIT.EXE")||
       movefile(STAGE "\\CONFIG.R5","C:\\CONFIG.R5")||
       movefile(STAGE "\\WFW.BAT","C:\\WFW.BAT"))refuse();
    if(movefile(LIVE,OLD))refuse();
    if(movefile(NEW,LIVE)){
        if(movefile(OLD,LIVE))say("\r\nRecover from DOS: REN C:\\WINOLD WINDOWS\r\n$");
        refuse();
    }
    say("\r\nUpgrade complete. Old installation in C:\\WINOLD.\r\n$");
}
static void restore_old(void){
    if(!previous(OLD)||!directory(STAGE)||!missing(SAVED)||
       readsmall(LIVE MARK,win,32)!=7||!equal((char*)win,"R5UP286"))refuse();
    say("\r\nKeep R5 in C:\\R5SAVED and restore C:\\WINOLD? Y to restore: $");
    if(upper(key())!='Y')quit();
    if(movefile(LIVE,SAVED))refuse();
    if(movefile(OLD,LIVE)){
        if(movefile(SAVED,LIVE))say("\r\nRecover from DOS: REN C:\\WINOLD WINDOWS\r\n$");
        refuse();
    }
    say("\r\nPrevious Windows restored. Do not run the R5 WFW.BAT.\r\n$");
}
