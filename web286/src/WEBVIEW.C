/* WEB286/3. Win16 text browser for an isolated link. */
#include <windows.h>
#include <winsock.h>
#include <string.h>
#include <stdlib.h>

#define MAXPAGE 7800
static WSADATA info;
static char wire[8500],line[380],request[380];

static const char *site[]={"https://theretrohour.com/","https://theoldnet.com/"};
static int keyboard(MSG *);
static int cancelled;
static void notice(const char *);
static void errorpage(const char *);
static char address[201],url[210],history[8][210];
static HWND frame,document;
static int closing,busy,testing;
static DWORD start;
static void logmsg(const char *s){
 HFILE h;
 if(!testing)return;
 h=_lopen("C:\\WS286\\TRACE.LOG",OF_WRITE|OF_SHARE_DENY_NONE);
 if(h==HFILE_ERROR)h=_lcreat("C:\\WS286\\TRACE.LOG",0);
 if(h!=HFILE_ERROR){_llseek(h,0,2);_lwrite(h,s,lstrlen(s));_lwrite(h,"\r\n",2);_lclose(h);}
}
static void title(const char *s){
 SetWindowText(frame,s);logmsg(s);
}
/* The private WS286 profile posts the four client notifications. */
#define NETMSG (WM_USER+120)
static SOCKET active=INVALID_SOCKET;
static WORD events,neterr;
static int sequence;
static HWND links,search,openLink,find,refresh;
static char *targets[32],*form;
static int count;
static char name[96];
static void resource(const char *where){
 if(testing){
  wsprintf(line,"%s free=%lu user=%u gdi=%u",where,GetFreeSpace(0),
     GetFreeSystemResources(GFSR_USERRESOURCES),GetFreeSystemResources(GFSR_GDIRESOURCES));
  logmsg(line);
 }
}
static int savebody(int i,char *p,int bytes,const char *ext){
 HFILE h;int n;
 if(!testing)return 1;
 wsprintf(name,"C:\\WS286\\P%03d.%s",i,ext);
 h=_lcreat(name,0);if(h==HFILE_ERROR)return 0;
 n=_lwrite(h,p,bytes);
 return !_lclose(h)&&n==bytes;
}
static int render(char *p,int bytes,int i){
 char *end=p+bytes,*next;int n;
 if(!savebody(i,p,bytes,"RX"))return 0;
 if(strncmp(p,"WEB3\r\n",6))return 0;
 p+=6;
 while(p<end&&*p!='\r'){
  next=strstr(p,"\r\n");if(!next||next-p<3||next-p>201||p[1]!=' ')return 0;
  *next=0;
  if(*p=='F')form=p+2;
  else if(*p=='L'&&count<32){
   targets[count]=p+2;
   wsprintf(line,"%d   %s",count+1,p+2);
   if(SendMessage(links,CB_ADDSTRING,0,(LPARAM)(LPSTR)line)<0)return 0;
   count++;
  }else return 0;
  p=next+2;
 }
 if(end-p<3||strncmp(p,"\r\n",2))return 0;
 p+=2;n=end-p;
 if(lstrlen(p)!=n)return 0;
 SetWindowText(document,p);
 if(GetWindowTextLength(document)!=n)return 0;
 SendMessage(document,EM_SETSEL,0,0);
 UpdateWindow(document);
 if(testing){
  HGLOBAL mem=GlobalAlloc(GMEM_MOVEABLE,(DWORD)n+1);char *copy;int ok=0;
  if(!mem)return 0;
  copy=GlobalLock(mem);
  if(copy){
   ok=GetWindowText(document,copy,n+1)==n&&!memcmp(copy,p,n)&&savebody(i,copy,n,"TXT");
   GlobalUnlock(mem);
  }
  GlobalFree(mem);
  if(!ok)return 0;
 }
 if(count)SendMessage(links,CB_SETCURSEL,0,0);
 wsprintf(line,"WEB286   |   %s",url);title(line);
 wsprintf(line,"HTTP 200    |    %d bytes    |    %d enlaces    |    %s",bytes,count,
    strstr(p,"[Vista parcial]")?"Vista parcial":form?"Buscar con F8":"Vista de texto");
 notice(line);
 return 1;
}
static void dispatch(MSG *m){
 if(!keyboard(m)){TranslateMessage(m);DispatchMessage(m);}
}
static int waitnet(WORD wanted){
 MSG msg;
 while(!cancelled&&!closing&&!neterr&&GetTickCount()-start<30000UL){
  if(events&wanted)return 1;
  if(!GetMessage(&msg,NULL,0,0)){closing=1;break;}
  dispatch(&msg);
 }
 return 0;
}
static void resetPage(void){
 count=0;form=NULL;
 SendMessage(links,CB_RESETCONTENT,0,0);
 SetWindowText(search,"");
 EnableWindow(links,FALSE);EnableWindow(search,FALSE);
 EnableWindow(openLink,FALSE);EnableWindow(find,FALSE);
}
static int fetch(int i){
 struct sockaddr_in a;int n,rc=0,r,sent=0,total;
 char *p,*cl,*h;int size;DWORD elapsed;
 const char *problem="No se pudo conectar a la pasarela en 192.0.2.1:8080.";
 resetPage();start=GetTickCount();events=neterr=0;sequence=i%64;
 if(testing){wsprintf(line,"START %d",i);logmsg(line);resource("before");}
 title("WEB286   |   Abriendo p\341gina...");
 active=socket(AF_INET,SOCK_STREAM,0);if(active==INVALID_SOCKET)goto done;
 memset(&a,0,sizeof(a));a.sin_family=AF_INET;
 a.sin_addr.s_addr=inet_addr("192.0.2.2");a.sin_port=htons(18081+i);
 if(bind(active,(struct sockaddr *)&a,sizeof(a)))goto done;
 if(WSAAsyncSelect(active,frame,NETMSG+sequence,FD_CONNECT|FD_READ|FD_WRITE|FD_CLOSE))goto done;
 a.sin_addr.s_addr=inet_addr("192.0.2.1");a.sin_port=htons(8080);
 if(connect(active,(struct sockaddr *)&a,sizeof(a))&&WSAGetLastError()!=WSAEWOULDBLOCK)goto done;
 if(!waitnet(FD_CONNECT)||!waitnet(FD_WRITE))goto done;
 n=sizeof(a);
 if(getpeername(active,(struct sockaddr *)&a,&n)||a.sin_addr.s_addr!=inet_addr("192.0.2.1")||a.sin_port!=htons(8080))goto done;
 wsprintf(request,"GET /read/%s HTTP/1.0\r\nHost: 192.0.2.1:8080\r\nUser-Agent: WEB286/3\r\nX-WEB286: 3\r\nConnection: close\r\n\r\n",url);
 total=lstrlen(request);
 while(sent<total){
  r=send(active,request+sent,total-sent,0);
  if(r<0&&WSAGetLastError()==WSAEWOULDBLOCK){
   events&=~FD_WRITE;
   if(!waitnet(FD_WRITE))goto done;
   continue;
  }
  if(r<=0)goto done;
  sent+=r;
 }
 notice("Esperando respuesta...");
 problem="Respuesta incompleta o demasiado grande.";
 n=0;
 for(;;){
  if(!waitnet(FD_READ|FD_CLOSE))goto done;
  if(!(events&FD_READ))break;
  events&=~FD_READ;
  r=recv(active,wire+n,min(384,sizeof(wire)-1-n),0);
  if(r<=0)goto done;
  n+=r;
  if(testing){wsprintf(line,"READ %d",r);logmsg(line);}
  if(n>=sizeof(wire)-1)goto done;
 }
 wire[n]=0;
 if(n<13||strncmp(wire,"HTTP/1.0 ",9)||lstrlen(wire)!=n)goto done;
 p=strstr(wire,"\r\n\r\n");cl=strstr(wire,"\r\nContent-Length: ");
 if(!p||!cl||cl>=p)goto done;
 size=atoi(cl+18);p+=4;
 if(size<1||size>MAXPAGE||wire+n-p!=size)goto done;
 if(atoi(wire+9)!=200){
  if(size>190)p[190]=0;
  wsprintf(line,"Error %d. %s",atoi(wire+9),p);problem=line;goto done;
 }
 h=strstr(wire,"\r\nContent-Type: text/plain\r\n");
 if(!h||h>=p)goto done;
 problem="No se pudo mostrar esta p\341gina en la memoria disponible.";
 rc=render(p,size,i);
done:
 elapsed=GetTickCount()-start;
 if(active!=INVALID_SOCKET){
  WSAAsyncSelect(active,frame,0,0);
  if(closesocket(active))rc=0;
  active=INVALID_SOCKET;
 }
 if(!rc){
  resetPage();title("WEB286   |   Error de carga");
  if(cancelled)problem="Carga cancelada.";
  else if(elapsed>=30000UL)problem="Tiempo de espera agotado.";
  else if(neterr)problem="La pasarela interrumpi\363 la conexi\363n.";
  errorpage(problem);
 }
 if(testing){wsprintf(line,"END %d %d %lu",i,rc,elapsed);logmsg(line);resource("after");}
 EnableWindow(links,count>0);EnableWindow(openLink,count>0);
 EnableWindow(search,form!=NULL);EnableWindow(find,form!=NULL);
 cancelled=0;
 return rc;
}

/* Spanish Win16 front end. Address input uses printable URL characters. */
static int pending,tries;

static int current=-1,total;
static HWND entry,status,go,back,forward,stop;
static void notice(const char *s){
 if(status){SetWindowText(status,s);UpdateWindow(status);}
 logmsg(s);
}
static void errorpage(const char *description){
 char msg[620];
 wsprintf(msg,"No se pudo abrir la p\341gina\r\n\r\n%s\r\n\r\n%s\r\n\r\nPuedes corregir la direcci\363n o volver a la p\341gina anterior.",url,description);
 SetWindowText(document,msg);notice(description);
}
static void focusbar(void){
 SetFocus(entry);SendMessage(entry,EM_SETSEL,0,MAKELONG(0,-1));
}
static void action(int n){
 if(busy){if(n==6)cancelled=1;return;}
 if(n==1||n==2)SetWindowText(entry,site[n-1]);
 if(n==4||n==5){
  int dest=current+(n==4?-1:1);
  if(dest<0||dest>=total)return;
  current=dest;SetWindowText(entry,history[current]);
 }
 if(n==7){focusbar();return;}
 if((n>=1&&n<=5)||n==8||(n>=10&&n<=12))pending=n;
}
static int normalize(void){
 int len,i;char *p;
 GetWindowText(entry,address,sizeof(address));
 p=address;while(*p==' ')p++;
 len=lstrlen(p);while(len&&p[len-1]==' ')p[--len]=0;
 if(!len){url[0]=0;return 0;}
 if(strchr(p,'#'))*strchr(p,'#')=0;
 if(!*p)return 0;
 if(!strnicmp(p,"https://",8)||!strnicmp(p,"http://",7))lstrcpy(url,p);
 else if(strchr(p,':')){lstrcpy(url,p);return 0;}
 else wsprintf(url,"https://%s",p);
 len=lstrlen(url);
 if(len>199)return 0;
 p=strstr(url,"://")+3;
 if(!*p||*p=='/')return 0;
 for(i=0;p[i];i++)if((unsigned char)p[i]<33||(unsigned char)p[i]>126||p[i]=='\\')return 0;
 SetWindowText(entry,url);return 1;
}
static char dnsname[200],dnsip[18];
static int lookup(void){
 char *p;int n;struct hostent *h;struct in_addr addr4;
 dnsip[0]=0;
 if(!normalize()){errorpage("Escribe un nombre DNS o una IPv4.");return 0;}
 p=strstr(url,"://")+3;
 n=strcspn(p,":/?#");
 if(!n||n>=sizeof(dnsname)){errorpage("Nombre no v\341lido.");return 0;}
 memcpy(dnsname,p,n);dnsname[n]=0;
 busy=1;notice("Resolviendo nombre en el 286...");
 h=gethostbyname(dnsname);
 busy=0;
 if(!h){
  wsprintf(line,"DNS %d. Sin respuesta para %s. Revisa el nombre, DNR y el servidor.",WSAGetLastError(),dnsname);
  SetWindowText(document,line);notice(line);title("WEB286   |   DNS");return 0;
 }
 memcpy(&addr4,h->h_addr_list[0],4);lstrcpy(dnsip,inet_ntoa(addr4));
 wsprintf(line,"%s   =   %s",dnsname,dnsip);
 notice(line);title("WEB286   |   DNS");
 wsprintf(line,"Consulta de nombre en Windows 3.11\r\n\r\nNombre     %s\r\nIPv4          %s\r\n\r\nPulsa Ir para abrir la p\341gina con su nombre original.",dnsname,dnsip);
 SetWindowText(document,line);return 1;
}
static int navigate(int cmd);
static int readpage(void){
 int n=pending,ok;
 pending=0;
 if(n==8){resetPage();return lookup();}
 if(!navigate(n))return 0;
 if(!normalize()){errorpage("Usa una direcci\363n HTTP o HTTPS sin espacios, de hasta 199 caracteres.");return 0;}
 if(n!=4&&n!=5&&(current<0||strcmp(url,history[current]))){
  if(current==7){memmove(history,history+1,sizeof(history[0])*7);current--;}
  lstrcpy(history[++current],url);total=current+1;
 }
 EnableWindow(back,current>0);EnableWindow(forward,current+1<total);
 busy=1;cancelled=0;
 EnableWindow(stop,TRUE);EnableWindow(go,FALSE);EnableWindow(entry,FALSE);
 notice("Conectando a la pasarela de texto...");
 ok=fetch(tries++);
 if(tries>=1000)tries=0;
 EnableWindow(go,TRUE);EnableWindow(entry,TRUE);EnableWindow(stop,FALSE);
 busy=0;SetFocus(document);
 return ok;
}
static HWND item(HINSTANCE inst,const char *type,const char *label,int id,long style,int x,int y,int w,int h){
 return CreateWindow(type,label,WS_CHILD|WS_VISIBLE|style,x,y,w,h,frame,(HMENU)id,inst,NULL);
}
LRESULT FAR PASCAL __export WindowProc(HWND w,UINT m,WPARAM p,LPARAM l){
 int width,height;
 if(m==WM_CLOSE){closing=1;return 0;}
 if(m==NETMSG+sequence&&p==active&&active!=INVALID_SOCKET){
  events|=LOWORD(l);if(HIWORD(l))neterr=HIWORD(l);
  if(testing){wsprintf(line,"EVENT %u %u",LOWORD(l),HIWORD(l));logmsg(line);}
  return 0;
 }
 if(m==WM_COMMAND&&p==32&&HIWORD(l)==CBN_SELCHANGE){SetFocus(links);return 0;}
 if(m==WM_COMMAND&&((p>=1&&p<=8)||(p>=10&&p<=12))){action(p);return 0;}
 if(m==WM_GETMINMAXINFO){
  POINT FAR *limits=(POINT FAR *)l;
  limits[3].x=636;limits[3].y=250;return 0;
 }
 if(m==WM_SIZE&&document&&p!=SIZE_MINIMIZED){
  width=LOWORD(l);height=HIWORD(l);
  if(entry){
   MoveWindow(entry,91,6,width-212,24,TRUE);
   MoveWindow(go,width-116,5,42,26,TRUE);
   MoveWindow(stop,width-70,5,64,26,TRUE);
  }
  MoveWindow(document,6,99,width-12,height-131,TRUE);
  MoveWindow(status,8,height-25,width-16,21,TRUE);return 0;
 }
 return DefWindowProc(w,m,p,l);
}
static void controls(HINSTANCE inst){
 entry=item(inst,"EDIT","",9,WS_BORDER|ES_AUTOHSCROLL|WS_TABSTOP,91,6,410,24);
 SendMessage(entry,EM_LIMITTEXT,199,0);
 item(inst,"STATIC","Direcci\363n",0,SS_CENTER,6,10,80,19);
 go=item(inst,"BUTTON","&Ir",3,BS_DEFPUSHBUTTON,506,5,42,26);
 stop=item(inst,"BUTTON","Parar",6,0,552,5,64,26);
 back=item(inst,"BUTTON","< Atr\341s",4,0,6,36,74,26);
 forward=item(inst,"BUTTON","Adelante >",5,0,84,36,94,26);
 refresh=item(inst,"BUTTON","Actualizar",10,0,182,36,92,26);
 item(inst,"BUTTON","DNS",8,0,278,36,51,26);
 item(inst,"BUTTON","The Retro Hour",1,0,337,36,144,26);
 item(inst,"BUTTON","The Old Net",2,0,485,36,126,26);
 links=item(inst,"COMBOBOX","",32,CBS_DROPDOWNLIST|WS_VSCROLL,6,69,307,195);
 openLink=item(inst,"BUTTON","Abrir",11,0,317,67,60,26);
 search=item(inst,"EDIT","",33,WS_BORDER|ES_AUTOHSCROLL,385,68,148,24);
 SendMessage(search,EM_LIMITTEXT,48,0);
 find=item(inst,"BUTTON","Buscar",12,0,537,67,74,26);
 EnableWindow(stop,FALSE);EnableWindow(back,FALSE);EnableWindow(forward,FALSE);
 resetPage();
}
static int navigate(int cmd){
 char *p;int i,n;
 if(cmd==11){
  i=(int)SendMessage(links,CB_GETCURSEL,0,0);
  if(i<0||i>=count)return 0;
  SetWindowText(entry,targets[i]);
 }else if(cmd==12){
  char field[50],dest[204];
  if(!form)return 0;
  if(!GetWindowText(search,field,sizeof(field))){SetFocus(search);return 0;}
  lstrcpy(dest,form);n=lstrlen(dest);
  for(p=field;*p;p++){
   if((unsigned char)*p<32||(unsigned char)*p>126||n>196){
    notice("Acorta la b\372squeda y usa letras sin acentos.");return 0;
   }
   if((*p>='a'&&*p<='z')||(*p>='A'&&*p<='Z')||(*p>='0'&&*p<='9'))dest[n++]=*p;
   else if(*p==' ')dest[n++]='+';
   else {wsprintf(dest+n,"%%%02X",(unsigned)(unsigned char)*p);n+=3;}
  }
  dest[n]=0;SetWindowText(entry,dest);
 }else if(cmd==10&&current>=0)SetWindowText(entry,history[current]);
 return 1;
}

static int init(HINSTANCE inst,HINSTANCE prev){
 WNDCLASS wc;
 if(!prev){
  memset(&wc,0,sizeof(wc));wc.lpfnWndProc=WindowProc;wc.hInstance=inst;
  wc.hCursor=LoadCursor(NULL,IDC_ARROW);wc.hbrBackground=(HBRUSH)(COLOR_BTNFACE+1);
  wc.lpszClassName="WS286VIEW";if(!RegisterClass(&wc))return 0;
 }
 frame=CreateWindow("WS286VIEW","WEB286   |   Lector web de texto",WS_OVERLAPPEDWINDOW,2,2,636,453,NULL,NULL,inst,NULL);
 if(!frame)return 0;
 controls(inst);
 document=item(inst,"EDIT",
 "WEB286    /    Windows for Workgroups 3.11\r\n\r\nEscribe una direcci\363n y pulsa Intro o elige un favorito.\r\n\r\nF2   The Retro Hour      F3   The Old Net      F4   DNS\r\nF5   Actualizar      F6   Direcci\363n      F7   Enlaces      F8   Buscar\r\n\r\nPara abrir un enlace, pulsa F7, elige con las flechas y pulsa Intro.\r\nF9 Atr\341s    F10 Adelante    Esc Parar\r\n\r\nBuscar se activa cuando hay un formulario GET sencillo.",
  30,WS_BORDER|WS_VSCROLL|ES_MULTILINE|ES_AUTOVSCROLL|ES_READONLY,6,99,610,290);
 status=item(inst,"STATIC","Listo. Vista de texto. No introduzcas datos personales.",31,SS_LEFT,8,395,610,20);
 ShowWindow(frame,SW_SHOWMAXIMIZED);UpdateWindow(frame);
 focusbar();
 return document&&status&&entry&&stop&&go&&links&&find&&search&&openLink&&refresh;
}
static int keyboard(MSG *m){
 if(!entry)return 0;
 if(m->message==WM_SYSKEYDOWN){
  if(m->wParam==VK_F10){action(5);return 1;}
  if(m->wParam==VK_LEFT||m->wParam==VK_RIGHT){action(m->wParam==VK_LEFT?4:5);return 1;}
 }
 if(m->message!=WM_KEYDOWN)return 0;
 switch(m->wParam){
 case VK_F2:action(1);return 1;
 case VK_F3:action(2);return 1;
 case VK_F4:action(8);return 1;
 case VK_F5:action(10);return 1;
 case VK_F9:action(4);return 1;
 case VK_F10:action(5);return 1;
 case VK_F7:if(!busy&&count)SetFocus(links);return 1;
 case VK_F8:if(!busy&&form)SetFocus(search);return 1;
 case VK_F6:action(7);return 1;
 case VK_ESCAPE:action(6);return 1;
 case VK_RETURN:
  if(m->hwnd==links){action(11);return 1;}
  if(m->hwnd==search){action(12);return 1;}
  if(m->hwnd==entry){action(3);return 1;}break;
 case VK_TAB:if(m->hwnd==entry)SetFocus(document);else focusbar();return 1;
 }
 return 0;
}
int PASCAL WinMain(HINSTANCE inst,HINSTANCE prev,LPSTR args,int show){
 MSG msg;int n;
 (void)show;
 testing=!lstrcmpi(args,"TRACE");
 if(!init(inst,prev))return 2;
 wsprintf(line,"WEBVIEW flags=%08lX",GetWinFlags());logmsg(line);
 n=WSAStartup(0x101,&info);
 if(n)notice("WinSock no se pudo iniciar. Revisa TCP286 y WSOCKETS.DLL.");
 else logmsg(info.szDescription);
 while(!closing&&GetMessage(&msg,NULL,0,0)){
  dispatch(&msg);
  if(!n&&pending)readpage();
 }
 if(!n){n=WSACleanup();logmsg(n?"CLEANUP_FAIL":"CLEANUP_OK");}
 DestroyWindow(frame);
 return n!=0;
}
