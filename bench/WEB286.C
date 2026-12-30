/* Two-machine HTTP/1.0 fixed-page demo, static test addresses on isolated link. */
#include <windows.h>
#include <winsock.h>
#include <string.h>

static HINSTANCE dll;
static short err;
static short (FAR PASCAL *createfn)(short,short,short,short FAR *);
static short (FAR PASCAL *bindfn)(short,void FAR *,short,short FAR *);
static short (FAR PASCAL *listenfn)(short,short,short FAR *);
static short (FAR PASCAL *connectfn)(short,void FAR *,short,short FAR *);
static short (FAR PASCAL *acceptfn)(short,void FAR *,int FAR *,short FAR *);
static short (FAR PASCAL *txfn)(short,void FAR *,short,short,short FAR *);
static short (FAR PASCAL *rxfn)(short,void FAR *,short,short,short FAR *);
static short (FAR PASCAL *endfn)(short,short FAR *);
#define send(a,b,c,d) txfn(a,b,c,d,&err)
#define recv(a,b,c,d) rxfn(a,b,c,d,&err)
#define closesocket(a) endfn(a,&err)
#define swap16(n) ((unsigned short)(((n)<<8)|((n)>>8)))

static char text[160],inbuf[2048];
static DWORD started;
static void trace(char *s){
 HFILE h=_lopen("C:\\WEB286.LOG",OF_WRITE|OF_SHARE_DENY_NONE);
 if(h==HFILE_ERROR)h=_lcreat("C:\\WEB286.LOG",0);
 if(h!=HFILE_ERROR){
  _llseek(h,0,2);_lwrite(h,s,lstrlen(s));_lwrite(h,"\r\n",2);_lclose(h);
 }
}
static void lognum(char *stage,int value){
 wsprintf(text,"%s result=%d ms=%lu",stage,value,GetTickCount()-started);trace(text);
}
static int pause286(DWORD ms){
 MSG m;DWORD t=GetTickCount();
 do{
  while(PeekMessage(&m,NULL,0,0,PM_REMOVE)){TranslateMessage(&m);DispatchMessage(&m);}
  Yield();
 }while(GetTickCount()-t<ms);
 return GetTickCount()-started<60000UL;
}
static void address(struct sockaddr_in *s,char k,int port){
 memset(s,0,sizeof(*s));s->sin_family=AF_INET;
 s->sin_addr.s_addr=(k=='A'?0x010200c0UL:0x020200c0UL);
 s->sin_port=swap16((u_short)port);
}

static const char request[]="GET / HTTP/1.0\r\nHost: 192.0.2.1:8080\r\n\r\n";
static const char page[]="<html><head><title>WfW 3.11</title></head><body>\r\n"
 "<h1>Windows for Workgroups 3.11</h1>\r\n"
 "<p>Hola desde el 80286 A. La pagina llego al equipo B por TCP/IP.</p>\r\n"
 "<p>Standard Mode | NE2000 | MS-DOS 6.22</p>\r\n</body></html>\r\n";
static char reply[512],body[256];
static int sendall(SOCKET s,const char *data){
 int n,left=lstrlen(data);
 while(left){
  n=send(s,(char *)data,left,0);
  if(n<=0||n>left)return 0;
  data+=n;left-=n;
 }
 return 1;
}
static int exchange(SOCKET s,char k){
 int n,used=0,tag=0,pos=0;char *a;
 wsprintf(reply,"HTTP/1.0 200 OK\r\nContent-Type: text/html\r\nContent-Length: %u\r\nConnection: close\r\n\r\n%s",
          (unsigned)lstrlen(page),page);
 if(k=='B'&&!sendall(s,request))return 0;
 while(used<2047){
  n=recv(s,inbuf+used,2047-used,0);
  if(n<=0||n>2047-used)return 0;
  used+=n;inbuf[used]=0;
  if(k=='A'&&strstr(inbuf,"\r\n\r\n")){
   if(strncmp(inbuf,"GET / HTTP/1.",13))return 0;
   trace("GET /");return sendall(s,reply);
  }
  if(k=='B'&&used>=lstrlen(reply)){
   if(used!=lstrlen(reply)||memcmp(inbuf,reply,used))return 0;
   trace("HTTP 200 exact");
   a=strstr(inbuf,"<body>")+6;
   for(;*a&&pos<255;a++){
    if(*a=='<')tag=1;
    else if(*a=='>')tag=0;
    else if(!tag)body[pos++]=*a;
   }
   body[pos]=0;
   return 1;
  }
 }
 return 0;
}
int PASCAL WinMain(HINSTANCE inst,HINSTANCE prev,LPSTR args,int show){
 char k=0;int ok=0,rc,n;int demo;SOCKET s=INVALID_SOCKET,client=INVALID_SOCKET;
 struct sockaddr_in local,remote;DWORD flags=GetWinFlags();
 (void)inst;(void)prev;(void)show;
 started=GetTickCount();wsprintf(text,"WEB286 flags=%08lX",flags);trace(text);
 if(!lstrcmpi(args,"A")||!lstrcmpi(args,"A TEST"))k='A';
 if(!lstrcmpi(args,"B")||!lstrcmpi(args,"B TEST"))k='B';
 demo=!lstrcmpi(args,"A TEST")||!lstrcmpi(args,"B TEST");
 if(!k){MessageBox(NULL,"WEB286 A = server, WEB286 B = client","WEB286",MB_OK);return 1;}
 if(!(flags&WF_PMODE)||(flags&WF_ENHANCED))goto finish;
 dll=LoadLibrary("C:\\TCP286\\WSOCKETS.DLL");
 if((UINT)dll<32){lognum("LOAD",(UINT)dll);goto finish;}
 trace("WSOCKETS");
#define LOADFN(f,name) if(!(*(FARPROC *)&f=GetProcAddress(dll,name)))goto cleanup
 LOADFN(createfn,"W_SOCKET");
 LOADFN(bindfn,"W_BIND");
 LOADFN(acceptfn,"W_ACCEPT");
 LOADFN(listenfn,"W_LISTEN");
 LOADFN(connectfn,"W_CONNECT");
 LOADFN(txfn,"W_SEND");
 LOADFN(rxfn,"W_RECV");
 LOADFN(endfn,"W_CLOSE_SOCKET");
 s=(SOCKET)createfn(AF_INET,SOCK_STREAM,0,&err);
 lognum("SOCKET",s);
 if(s==INVALID_SOCKET){lognum("ERR",err);goto cleanup;}
 address(&local,k,k=='A'?8080:18081);
 if(bindfn(s,&local,sizeof(local),&err)){lognum("BIND",err);goto cleanup;}
 trace("BOUND");
 if(k=='A'){
  if(listenfn(s,1,&err)){lognum("LISTEN",err);goto cleanup;}
  trace("LISTENING");if(demo)pause286(7200);
  n=sizeof(remote);client=(SOCKET)acceptfn(s,&remote,&n,&err);
  if(client==INVALID_SOCKET){lognum("ACCEPT",err);goto cleanup;}
  if(remote.sin_addr.s_addr!=0x020200c0UL)goto cleanup;
  trace("ACCEPTED");ok=exchange(client,k);
 }else{
  address(&remote,'A',8080);if(demo)pause286(3900UL);
  rc=connectfn(s,&remote,sizeof(remote),&err);
  if(rc){lognum("CONNECT",err);goto cleanup;}
  trace("CONNECTED");ok=exchange(s,k);
 }
 pause286(2000);
cleanup:
 if(client!=INVALID_SOCKET&&closesocket(client))ok=0;
 if(s!=INVALID_SOCKET&&closesocket(s))ok=0;
 FreeLibrary(dll);trace("UNLOADED");
finish:
 trace(ok?"TCP_OK":"TCP_FAIL");
 if(demo){
  HWND w=CreateWindow("STATIC",ok?(k=='B'?body:"HTTP/1.0 200 OK - 192.0.2.1:8080"):"HTTP failure",
    WS_POPUP|WS_BORDER|WS_VISIBLE|SS_CENTER,60,80,520,140,NULL,NULL,inst,NULL);
  if(w){UpdateWindow(w);pause286(13500);DestroyWindow(w);}
  ExitWindows(0,0);
 }else MessageBox(NULL,ok?(k=='B'?body:"HTTP 200 OK"):"Review C:\\WEB286.LOG",
                  "WEB286 | 192.0.2.1:8080",MB_OK);
 return !ok;
}
