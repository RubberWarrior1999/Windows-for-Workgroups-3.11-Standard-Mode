#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <direct.h>
#include <dos.h>

#define ROOT "C:\\TCP286\\"
#define CFG "C:\\CONFIG.SYS"
#define BAT "C:\\AUTOEXEC.BAT"
#define TITLE "TCP286"
#define OLD_CFG "DEVICE=C:\\WINDOWS\\HIMEM.SYS\r\nFILES=60\r\nBUFFERS=10\r\nLASTDRIVE=Z\r\n"
#define OLD_BAT "@ECHO OFF\r\nVER\r\nECHO DOS_READY\r\n"
#define MY_BAT "@ECHO OFF    \r\nCALL C:\\WFW.BAT\r\n"
static const char startup[] =
 "@ECHO OFF\r\nSET CONFIG=STD286\r\nSET TEMP=C:\\TEMP\r\n"
 "CALL C:\\TCP286\\TCPON.BAT\r\nC:\r\nCD \\\r\n"
 "IF NOT \"%TCP286%\"==\"READY\" GOTO FAIL\r\n";
static const char finish[] =
 "PATH C:\\TCP286\\MODE;%PATH%\r\nCALL C:\\TCP286\\MODE\\WIN.BAT /S\r\n"
 "GOTO END\r\n:FAIL\r\nECHO TCP286 failed. Run C:\\TCP286\\RETURN.BAT from DOS.\r\n:END\r\n";
static const char restore[] =
 "@ECHO OFF\r\nIF NOT EXIST C:\\TCP286\\CHECKCFG.COM GOTO FAIL\r\n"
 "C:\\TCP286\\CHECKCFG.COM S\r\nIF ERRORLEVEL 1 GOTO FAIL\r\n"
 "COPY /B /V /Y C:\\TCP286\\CONFIG.SAV C:\\CONFIG.SYS >NUL\r\n"
 "COPY /B /V /Y C:\\TCP286\\AUTOEXEC.SAV C:\\AUTOEXEC.BAT >NUL\r\n"
 "C:\\TCP286\\CHECKCFG.COM\r\nIF ERRORLEVEL 1 GOTO FAIL\r\n"
 "ECHO TCP286_RESTORED - Restart the computer.\r\nGOTO END\r\n"
 ":FAIL\r\nECHO Restore failed. Check CONFIG.SAV and AUTOEXEC.SAV before rebooting.\r\n:END\r\n";
static struct entry {char *name; unsigned long bytes,crc;} media[]={
#include "MEDIA.H"
 {NULL,0,0}
};
static unsigned long table[256];
static unsigned char buf[4096];
static char module[144],src[168],dst[96],str1[1024],str2[1024],prior[128];
static char port[16],irq[16],ip[32],dns[32],issue[220];
static int addr[4],server[4],io,interruptNo;
static int exists(const char *p){
 unsigned a;
 return _dos_getfileattr(p,&a)==0;
}
static void initcrc(void){
 unsigned i,j;
 for(i=0;i<256;i++){
  unsigned long x=i;
  for(j=0;j<8;j++)x=(x>>1)^((x&1)?0xedb88320UL:0UL);
  table[i]=x;
 }
}
/* A second read verifies bytes on the destination, including the final block. */
static int transfer(const char *p,const char *target,const struct entry *e){
 FILE *f,*t=NULL;
 size_t n,i;
 unsigned long sum=~0UL,total=0;
 int ok=1;
 f=fopen(p,"rb");
 if(!f)return 0;
 if(target && (exists(target)||(t=fopen(target,"wb"))==NULL)){fclose(f);return 0;}
 while((n=fread(buf,1,sizeof(buf),f))!=0){
  total+=n;
  if(total>e->bytes || (t && fwrite(buf,1,n,t)!=n)){ok=0;break;}
  for(i=0;i<n;i++)sum=table[(sum^buf[i])&255]^(sum>>8);
 }
 if(ferror(f))ok=0;
 if(fclose(f))ok=0;
 if(t && fclose(t))ok=0;
 return ok && total==e->bytes && (~sum)==e->crc;
}
static int get(const char *p,char *s,unsigned cap){
 FILE *f=fopen(p,"rb");
 unsigned n;
 int ok;
 if(!f)return 0;
 n=fread(s,1,cap,f);
 ok=!ferror(f) && n<cap && !memchr(s,0,n);
 fclose(f);
 if(ok)s[n]=0;
 return ok;
}
static int matches(const char *path,const char *s){
 return get(path,(char*)buf,sizeof(buf))&&!strcmp((char*)buf,s);
}
static int put(const char *path,const char *s){
 FILE *f;
 int ok;
 if(exists(path)||(f=fopen(path,"wb"))==NULL)return 0;
 ok=fwrite(s,1,strlen(s),f)==strlen(s);
 if(fclose(f))ok=0;
 return ok && matches(path,s);
}
static int decimal(const char *s){
 int v=0;
 if(!*s || strlen(s)>2)return -1;
 while(*s){if(*s<'0'||*s>'9')return -1;v=v*10+*s++-'0';}
 return v;
}
static int parse(const char *s,int *a){
 int j,len,val;
 for(j=0;j<4;j++){
  len=val=0;
  while(*s>='0'&&*s<='9'){
   if(++len>3 || (len>1 && s[-1]=='0' && val==0))return 0;
   val=val*10+*s++-'0';
  }
  if(!len||val>255)return 0;
  a[j]=val;
  if(j!=3 && *s++!='.')return 0;
 }
 return *s==0 && a[3]>0 && a[3]<255 &&
 (a[0]==10 || (a[0]==192 && a[1]==168) ||
 (a[0]==172 && a[1]>=16 && a[1]<=31) ||
 (a[0]==192 && a[1]==0 && a[2]==2));
}
#include "OEM.H"
struct nic {
 char *title,*file,*section,*driver,*portKey,*irqKey;
};
static struct nic cards[]={
 {"NE2000 o compatible","NE2000.DOS","MS$NE2000","MS2000$","IOBASE","INTERRUPT"},
 {"NE1000 o compatible","NE1000.DOS","MS$NE1000","MS1000$","IOBASE","INTERRUPT"},
 {"3Com EtherLink 16 (exp.)","ELNK16.DOS","MS$ELNK16","ELNK16$","IOBASE",""},
 {"3Com EtherLink III","ELNK3.DOS","MS$ELNK3","ELNK3$","IOADDRESS",""},
 {"Intel EtherExpress 16 (exp.)","EXP16.DOS","MS$EE16","EXP16$","IOADDRESS","IRQ"},
 {"EtherLink II 3C503 ISA","ELNKII.DOS","MS$ELNKII","ELNKII$","",""},
 {"WD8003E ISA","SMCMAC.DOS","MS$W8003E","SMCMAC$","",""}
 OEM_ENTRY
};
#define NUM_NICS ((int)(sizeof(cards)/sizeof(cards[0])))
static int card;
static struct nic *nic;
static void selectnic(HWND w){
 card=(int)SendDlgItemMessage(w,105,CB_GETCURSEL,0,0L);
 if(card<0 || card>=NUM_NICS)card=0;
 nic=&cards[card];
 EnableWindow(GetDlgItem(w,101),*nic->portKey!=0);
 EnableWindow(GetDlgItem(w,102),*nic->irqKey!=0);
 SetDlgItemText(w,102,(*nic->irqKey || card==5 || card==6)?"3":(card>6?"OEM":"Auto"));
 SetDlgItemText(w,101,card>6?"OEM":(card==4?"310":"300"));
}
static int valid(HWND w){
 GetDlgItemText(w,101,port,sizeof(port));GetDlgItemText(w,102,irq,sizeof(irq));
 GetDlgItemText(w,103,ip,sizeof(ip));GetDlgItemText(w,104,dns,sizeof(dns));
 if(*nic->portKey){
 strcpy(issue,"Usa un puerto entre 280 y 380 en pasos de 20 (hex).");
 if(strlen(port)!=3 || strspn(port,"0123456789abcdefABCDEF")!=3)return 101;
 io=(int)strtol(port,NULL,16);
 if(card<2 && (io<0x280 || io>0x380 || io%32))return 101;
 if(card>=2){
  strcpy(issue,"Puerto incompatible con la tarjeta seleccionada.");
  if(io<0x200 || io>0x3f0 || io%16)return 101;
  if(card==4 && ((io>0x270 && io<0x300)||io>0x370))return 101;
 }
 strcpy(issue,"IRQ incompatible con la tarjeta. Verifica los jumpers y las IRQ libres.");
 interruptNo=decimal(irq);
 if((card==1 && interruptNo>9)||(card==4 && interruptNo>11))return 102;
 if(*nic->irqKey && !(interruptNo==3||interruptNo==4||interruptNo==5||interruptNo==9||
      interruptNo==10||interruptNo==11||interruptNo==12||interruptNo==15))return 102;
 }
 strcpy(issue,"Usa una IPv4 privada o 192.0.2.x con host entre 1 y 254.");
 if(!parse(ip,addr))return 103;
 strcpy(issue,"El DNS debe ser otro equipo de la misma red /24. Tambien puedes dejarlo vacio.");
 if(*dns && (!parse(dns,server)||memcmp(addr,server,3*sizeof(int))||addr[3]==server[3]))return 104;
 return 0;
}

static int setup(HWND w){
 struct diskfree_t space;
 struct entry *e;
 char *point;
 int a=0,b=0,c=0;
 strcpy(issue,"Se requiere WfW 3.11 R5 en C:\\WINDOWS y MS-DOS 6.22.");
 if(!exists("C:\\WINDOWS\\WIN.COM")||!exists("C:\\WINDOWS\\SYSTEM\\KRNL286.EXE")||
    !exists("C:\\WINDOWS\\HIMEM.SYS")||!exists("C:\\WFW.BAT"))return 0;
 strcpy(issue,"Ya existe TCP286, un archivo de trabajo o WINSOCK.DLL. No se ha reemplazado nada.");
 if(exists("C:\\TCP286")||exists("C:\\WINDOWS\\WINSOCK.DLL")||exists("C:\\WINDOWS\\SYSTEM\\WINSOCK.DLL")
  ||exists("C:\\T286.CFG")||exists("C:\\T286.BAT"))return 0;
 strcpy(issue,"Arranque personalizado. Se conserva sin cambios. Revisa TCP286.TXT para instalar desde DOS.");
 if(!matches(CFG,OLD_CFG)||!get(BAT,prior,sizeof(prior)) ||
    (strcmp(prior,OLD_BAT)&&strcmp(prior,MY_BAT)))return 0;
 strcpy(issue,"Se requieren al menos 2 MiB libres en C:.");
 if(_dos_getdiskfree(3,&space)||
   (unsigned long)space.avail_clusters*space.sectors_per_cluster*space.bytes_per_sector<2097152UL)return 0;
 wsprintf(str1,"%s en %s, IRQ %s\r\nIP %s /24    DNS %s\r\n\r\n"
  "Se guardaran CONFIG.SYS y AUTOEXEC.BAT y se activara TCP/IP al arrancar.\r\n\r\n"
  "Continuar con la instalacion?",nic->title,port,irq,ip,*dns?dns:"sin configurar");
 if(MessageBox(w,str1,TITLE,MB_YESNO|MB_ICONQUESTION|MB_DEFBUTTON2)!=IDYES)return -1;
 SetDlgItemText(w,IDOK,"Copiando...");
 UpdateWindow(w);
 strcpy(issue,"No se pudo crear TCP286, MODE o TEMP. Arranque sin cambios.");
 if(mkdir("C:\\TCP286")||mkdir(ROOT "MODE")||(!exists("C:\\TEMP")&&mkdir("C:\\TEMP")))return 0;
 initcrc();
 for(e=media;e->name;e++){
  int j;
  for(j=0;j<NUM_NICS;j++)if(!strcmp(e->name,cards[j].file))break;
  if(j<NUM_NICS && j!=card)continue;
  strcpy(src,module);strcat(src,e->name);
  strcpy(dst,ROOT);
  if(!strcmp(e->name,"WIN.BAT"))strcat(dst,"MODE\\");
  strcat(dst,e->name);
  if(!transfer(src,dst,e)||!transfer(dst,NULL,e)){
   wsprintf(issue,"Error de copia o CRC en %s. El arranque sigue intacto. Revisa C:\\TCP286.",e->name);return 0;
  }
 }
 strcpy(issue,"No se pudo verificar la configuracion o las copias. Arranque sin cambios.");
 wsprintf(str1,"[network.setup]\r\nversion=0x3110\r\nnetcard=%s,1,%s,1\r\ntransport=tcpip,TCPIP_XIF\r\n"
  "lana0=%s,1,tcpip\r\n\r\n[protman]\r\nDriverName=PROTMAN$\r\n\r\n[%s]\r\n"
  "DriverName=%s\r\n",nic->section,nic->section,nic->section,nic->section,nic->driver);
 if(*nic->portKey)wsprintf(str1+strlen(str1),"%s=0x%X\r\n",nic->portKey,io);
 else if(card==5)strcat(str1,"IOADDRESS=0x300\r\nINTERRUPT=3\r\nDMACHANNEL=3\r\nDATATRANSFER=pio_byte\r\nTRANSCEIVER=onboard\r\n");
 else if(card==6)strcat(str1,"IOBASE=0x300\r\nIRQ=3\r\nRAMADDRESS=0xD000\r\n");
#ifdef OEM_PARAMS
 else strcat(str1,OEM_PARAMS);
#endif
 if(*nic->irqKey)wsprintf(str1+strlen(str1),"%s=%d\r\n",nic->irqKey,interruptNo);
 wsprintf(str1+strlen(str1),"\r\n[TCPIP_XIF]\r\nDriverName=TCPIP$\r\n"
  "BINDINGS=%s\r\nLANABASE=0\r\nDisableDHCP=1\r\nIPAddress0=%d %d %d %d\r\n"
  "SubNetMask0=255 255 255 0\r\nNBSessions=4\r\n",nic->section,addr[0],addr[1],addr[2],addr[3]);
 if(!put(ROOT "PROTOCOL.INI",str1)||!get(ROOT "UTILA.INI",str1,sizeof(str1)))return 0;
 point=strstr(str1,"hostname=RNODEA");
 if(!point)return 0;
 *point=0;
 wsprintf(str2,"%shostname=NODE%d%s",str1,addr[3],point+15);
 if(*dns)wsprintf(str2+strlen(str2),"\r\n[dnr]\r\ndrivername=DNR$\r\nbindings=TCPIP_XIF\r\n"
  "nameserver0=%d %d %d %d\r\ndomain=test\r\n",server[0],server[1],server[2],server[3]);
 if(!put(ROOT "TCPUTILS.INI",str2)||!put(ROOT "CONFIG.SAV",OLD_CFG)||
  !put(ROOT "AUTOEXEC.SAV",prior)||!put(ROOT "RETURN.BAT",restore))return 0;
 if(!get(ROOT "CONFIG.TCP",str1,sizeof(str1))||!(point=strstr(str1,"[STD286]\r\n")))return 0;
 strcpy(str2,OLD_CFG "DOS=HIGH\r\n");point+=10;
 {char *device=strstr(point,"NE2000.DOS");
  if(!device)return 0;
  *device=0;strcat(str2,point);strcat(str2,nic->file);strcat(str2,device+10);
 }
 if(!put("C:\\T286.CFG",str2))return 0;
 strcpy(str1,startup);
 if(*dns)strcat(str1,"C:\\TCP286\\DNR.EXE\r\nIF ERRORLEVEL 1 GOTO FAIL\r\n");
 strcat(str1,finish);
 if(!put("C:\\T286.BAT",str1)||!matches(CFG,OLD_CFG)||!matches(BAT,prior))return 0;
 /* Commit only after the payload, recovery and both staged files verify. */
 strcpy(issue,"No se activo TCP/IP. El arranque anterior sigue intacto.");
 if(rename(BAT,ROOT "OLD.BAT"))return 0;
 a=1;
 if(rename("C:\\T286.BAT",BAT))goto undo;
 b=1;
 if(rename(CFG,ROOT "OLD.SYS"))goto undo;
 c=1;
 if(rename("C:\\T286.CFG",CFG))goto undo;
 if(matches(CFG,str2)&&matches(BAT,str1))return 1;
 if(rename(CFG,"C:\\T286.CFG"))goto manual;
undo:
 if(c && rename(ROOT "OLD.SYS",CFG))goto manual;
 if(b && rename(BAT,"C:\\T286.BAT"))goto manual;
 if(a && rename(ROOT "OLD.BAT",BAT))goto manual;
 if(matches(CFG,OLD_CFG)&&matches(BAT,prior))return 0;
manual:
 strcpy(issue,"Cierra Windows. Desde DOS ejecuta C:\\TCP286\\RETURN.BAT antes de reiniciar.");
 return 0;
}
BOOL FAR PASCAL __export dialog(HWND w,UINT msg,WPARAM id,LPARAM param){
 int code;
 if(msg==WM_COMMAND && id==105 && HIWORD(param)==CBN_SELCHANGE){selectnic(w);return TRUE;}
 if(msg==WM_INITDIALOG){
  for(code=0;code<NUM_NICS;code++)SendDlgItemMessage(w,105,CB_ADDSTRING,0,(LPARAM)(LPSTR)cards[code].title);
  SendDlgItemMessage(w,105,CB_SETCURSEL,0,0L);selectnic(w);
  SetDlgItemText(w,103,"192.0.2.2");
  for(code=101;code<=104;code++)SendDlgItemMessage(w,code,EM_LIMITTEXT,code<103?8:24,0L);
  return TRUE;
 }
 if(msg==WM_CLOSE||(msg==WM_COMMAND&&id==IDCANCEL)){EndDialog(w,0);return TRUE;}
 if(msg!=WM_COMMAND||id!=IDOK)return FALSE;
 code=valid(w);
 if(code){
  MessageBox(w,issue,TITLE,MB_OK|MB_ICONEXCLAMATION);
  SetFocus(GetDlgItem(w,code));SendDlgItemMessage(w,code,EM_SETSEL,0,MAKELONG(0,-1));return TRUE;
 }
 code=setup(w);
 if(code<0)return TRUE;
 if(!code){MessageBox(w,issue,TITLE,MB_OK|MB_ICONSTOP);EndDialog(w,0);return TRUE;}
 code=MessageBox(w,"TCP/IP instalado. Retira el disquete y guarda tu trabajo.\r\n"
  "Para restaurar, ejecuta C:\\TCP286\\RETURN.BAT desde DOS.\r\n\r\nReiniciar el equipo ahora?",
  TITLE,MB_YESNO|MB_ICONQUESTION|MB_DEFBUTTON2);
 EndDialog(w,code==IDYES?1:2);
 return TRUE;
}
int PASCAL WinMain(HINSTANCE ins,HINSTANCE prev,LPSTR cmd,int show){
 DLGPROC proc;
 char *p;
 int r;
 (void)cmd;(void)show;
 if(prev)return 0;
 if(!GetModuleFileName(ins,module,sizeof(module))||!(p=strrchr(module,'\\')))return 1;
 p[1]=0;
 proc=(DLGPROC)MakeProcInstance((FARPROC)dialog,ins);
 if(!proc)return 1;
 r=DialogBox(ins,MAKEINTRESOURCE(100),NULL,proc);
 FreeProcInstance((FARPROC)proc);
 if(r<0)MessageBox(NULL,"No se pudo abrir el instalador.",TITLE,MB_OK|MB_ICONSTOP);
 if(r==1 && !ExitWindows(EW_REBOOTSYSTEM,0))
  MessageBox(NULL,"Reinicio pendiente. Sal de Windows y reinicia desde DOS.",TITLE,MB_OK);
 return 0;
}
