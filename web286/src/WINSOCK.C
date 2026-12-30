/* WS286. Restricted WinSock 1.1 TCP profile via original PC Sockets. */
#include <windows.h>
#include <winsock.h>
#include <string.h>
#define WSAPI FAR PASCAL __loadds
#define PC FAR PASCAL
#define LIMIT 16
typedef unsigned char Mask[8];
static HINSTANCE library;
static HTASK owner;
static int refs,last,err;
static SOCKET handles[LIMIT];
static int count;
static char numeric[18];
static int (PC *createfn)(int,int,int,int *);
static int (PC *bindfn)(int,const void *,int,int *);
static int (PC *listenfn)(int,int,int *);
static int (PC *connectfn)(int,const void *,int,int *);
static int (PC *acceptfn)(int,void *,int *,int *);
static int (PC *txfn)(int,const char *,int,int,int *);
static int (PC *rxfn)(int,char *,int,int,int *);
static int (PC *endfn)(int,int *);
static int (PC *iofn)(int,int,void *,int *);
static int (PC *peerfn)(int,void *,int *,int *);
static int (PC *namefn)(int,void *,int *,int *);
static struct hostent *(PC *resolvefn)(const char *,void *);
static union {struct hostent host;char buffer[2048];} result;
static char *list[2],*aliases[1],host[254];
static u_long ip;
static int resolving;
/* One nonblocking TCP client for the owning Win16 task.
   The timer runs on its message queue. Never call app code from the timer. */
static struct {
 HWND hwnd; UINT msg,timer; SOCKET fd;
 long mask; int phase,writable,posted,inTick,bytes,offset;
 char data[512];
} watch;
static void unwatch(void){
 if(watch.timer)KillTimer(NULL,watch.timer);
 watch.timer=0;watch.mask=0;
}
static void forget(void){
 unwatch();memset(&watch,0,sizeof(watch));watch.fd=INVALID_SOCKET;
}
static int (PC *selectfn)(int,void *,void *,void *,struct timeval *,int *);
static int fail(int code){last=code;return SOCKET_ERROR;}
static int translate(int result){
 if(result>=0)return result;
 /* HP PC Sockets string IDs. The two ranges are not aligned. */
 if(err>=100&&err<=120)return fail(WSAENOTSOCK+(err-100));
 switch(err){
 case 121:return fail(WSAETIMEDOUT);
 case 122:return fail(WSAECONNREFUSED);
 case 123:return fail(WSANOTINITIALISED);
 case 124:return fail(WSAEHOSTUNREACH);
 case 125:return fail(WSAEWOULDBLOCK);
 case 126:return fail(WSAEINPROGRESS);
 case 127:return fail(WSAEALREADY);
 case 128:return fail(WSAVERNOTSUPPORTED);
 case 129:return fail(WSAEINVAL);
 case 130:return fail(WSAEMFILE);
 case 131:return fail(WSAEFAULT);
 case 132:return fail(WSAENOBUFS);
 }
 return fail(WSAENETDOWN);
}
static int ready(void){
 if(refs&&owner==GetCurrentTask())return 1;
 fail(WSANOTINITIALISED);return 0;
}
static int indexof(SOCKET s){
 int i;
 if(!ready())return -1;
 for(i=0;i<count;i++)if(handles[i]==s)return i;
 return fail(WSAENOTSOCK);
}
static SOCKET record(int n){
 if(n<0)return (SOCKET)translate(n);
 if(count==LIMIT){endfn(n,&err);return (SOCKET)fail(WSAEMFILE);}
 handles[count++]=n;return n;
}
static int loadpc(void){
 library=LoadLibrary("C:\\TCP286\\WSOCKETS.DLL");
 if((UINT)library<32){library=NULL;return 0;}
#define FN(f,n) if(!(*(FARPROC *)&f=GetProcAddress(library,n)))goto bad
 FN(createfn,"W_SOCKET");FN(bindfn,"W_BIND");FN(listenfn,"W_LISTEN");
 FN(connectfn,"W_CONNECT");FN(acceptfn,"W_ACCEPT");FN(txfn,"W_SEND");
 FN(rxfn,"W_RECV");FN(endfn,"W_CLOSE_SOCKET");FN(iofn,"W_IOCTL");
 FN(peerfn,"W_GETPEERNAME");FN(namefn,"W_GETSOCKNAME");FN(selectfn,"W_SELECT");
 FN(resolvefn,"W_GETHOSTBYNAME");
 return 1;
bad:
 FreeLibrary(library);library=NULL;return 0;
}
int WSAPI WSAStartup(WORD version,LPWSADATA data){
 if(!data)return WSAEFAULT;
 if(!LOBYTE(version))return WSAVERNOTSUPPORTED;
 if(refs&&(GetCurrentTask()!=owner||refs>=32767))return WSAEPROCLIM;
 if(!refs&&!loadpc())return WSASYSNOTREADY;
 if(!refs)forget();
 owner=GetCurrentTask();refs++;last=0;
 memset(data,0,sizeof(*data));data->wHighVersion=0x101;
 data->wVersion=version==1?1:0x101;
 lstrcpy(data->szDescription,"WS286 PC Sockets - TCP subset");
 lstrcpy(data->szSystemStatus,"Ready");data->iMaxSockets=LIMIT;
 return 0;
}
int WSAPI WSACleanup(void){
 int bad=0;
 if(!ready())return SOCKET_ERROR;
 if(resolving)return fail(WSAEINPROGRESS);
 if(--refs)return 0;
 forget();
 while(count)if(endfn(handles[--count],&err))bad=1;
 FreeLibrary(library);library=NULL;owner=NULL;
 return bad?fail(WSAENETDOWN):0;
}
int WSAPI WSAGetLastError(void){return last;}
void WSAPI WSASetLastError(int e){last=e;}
SOCKET WSAPI socket(int af,int type,int protocol){
 if(!ready())return INVALID_SOCKET;
 if(af!=AF_INET)return (SOCKET)fail(WSAEAFNOSUPPORT);
 if(type!=SOCK_STREAM|| (protocol!=0&&protocol!=IPPROTO_TCP))return (SOCKET)fail(WSAEPROTONOSUPPORT);
 if(count>=LIMIT)return (SOCKET)fail(WSAEMFILE);
 return record(createfn(af,type,protocol,&err));
}
int WSAPI closesocket(SOCKET s){
 int i=indexof(s),rc;if(i<0)return -1;
 rc=endfn(s,&err);if(rc)return translate(rc);
 if(s==watch.fd)forget();
 handles[i]=handles[--count];return 0;
}
int WSAPI bind(SOCKET s,const struct sockaddr *a,int n){
 if(indexof(s)<0)return -1;
 if(!a||n<16)return fail(WSAEFAULT);
 return translate(bindfn(s,a,16,&err));
}
int WSAPI connect(SOCKET s,const struct sockaddr *a,int n){
 if(indexof(s)<0)return -1;
 if(!a||n<16)return fail(WSAEFAULT);
 {int rc=connectfn(s,a,16,&err);
  if(watch.timer&&s==watch.fd&&(rc==0||err==125||err==126))watch.phase=1;
  if(rc<0&&err==126)return fail(WSAEWOULDBLOCK);
  return translate(rc);}
}
int WSAPI listen(SOCKET s,int n){
 if(indexof(s)<0)return -1;
 return translate(listenfn(s,n,&err));
}
SOCKET WSAPI accept(SOCKET s,struct sockaddr *a,int *n){
 struct sockaddr temp;int size=16;
 if(indexof(s)<0)return INVALID_SOCKET;
 if(!a){a=&temp;n=&size;}
 if(!n||*n<16)return (SOCKET)fail(WSAEFAULT);
 return record(acceptfn(s,a,n,&err));
}
int WSAPI getpeername(SOCKET s,struct sockaddr *a,int *n){
 if(indexof(s)<0)return -1;
 if(!a||!n||*n<16)return fail(WSAEFAULT);
 return translate(peerfn(s,a,n,&err));
}
int WSAPI getsockname(SOCKET s,struct sockaddr *a,int *n){
 if(indexof(s)<0)return -1;
 if(!a||!n||*n<16)return fail(WSAEFAULT);
 return translate(namefn(s,a,n,&err));
}
int WSAPI ioctlsocket(SOCKET s,long cmd,u_long *value){
 unsigned long v;int rc;
 if(indexof(s)<0)return -1;
 if(!value)return fail(WSAEFAULT);
 if(cmd!=FIONBIO&&cmd!=FIONREAD)return fail(WSAEINVAL);
 if(cmd==FIONBIO&&!*value&&watch.timer&&s==watch.fd)return fail(WSAEINVAL);
 v=cmd==FIONBIO&&*value?1:0;
 rc=iofn(s,cmd==FIONBIO?1:2,&v,&err);
 if(!rc&&cmd==FIONREAD)*value=v+(s==watch.fd?watch.bytes:0);
 return translate(rc);
}
int WSAPI send(SOCKET s,const char *data,int n,int flags){
 if(indexof(s)<0)return -1;
 if(!data||n<0)return fail(WSAEFAULT);
 if(flags)return fail(WSAEOPNOTSUPP);
 /* Keep the PC Sockets call within a single small TSR buffer.
    As on WinSock the caller must advance by the actual byte count. */
 {int rc=n?translate(txfn(s,data,n>960?960:n,0,&err)):0;
 if(rc<0&&last==WSAEWOULDBLOCK&&watch.fd==s)watch.writable=1;
 return rc;}
}
int WSAPI recv(SOCKET s,char *data,int n,int flags){
 if(indexof(s)<0)return -1;
 if(!data||n<=0)return fail(WSAEFAULT);
 if(flags)return fail(WSAEOPNOTSUPP);
 if(s==watch.fd){
  watch.posted=0;
  if(watch.bytes){
   if(n>watch.bytes)n=watch.bytes;
   memcpy(data,watch.data+watch.offset,n);
   watch.bytes-=n;watch.offset+=n;
   return n;
  }
  if(watch.phase==3)return 0;
 }
 return translate(rxfn(s,data,n>960?960:n,0,&err));
}
static int notify(int event,int error){
 if(!(watch.mask&event))return 1;
 return PostMessage(watch.hwnd,watch.msg,watch.fd,MAKELONG(event,error));
}
static void sample(void){
 struct sockaddr_in a;int n=sizeof(a),rc;
 if(watch.phase==1){
  if(peerfn(watch.fd,&a,&n,&err))return;
  if(!notify(FD_CONNECT,0))return;
  watch.phase=2;watch.writable=1;
 }
 if(watch.phase!=2)return;
 if(watch.writable){
  fd_set w;struct timeval tv;
  w.fd_count=1;w.fd_array[0]=watch.fd;tv.tv_sec=tv.tv_usec=0;
  if(select(0,NULL,&w,NULL,&tv)>0&&notify(FD_WRITE,0))watch.writable=0;
 }
 if(watch.posted||!(watch.mask&(FD_READ|FD_CLOSE)))return;
 if(!watch.bytes){
  rc=rxfn(watch.fd,watch.data,sizeof(watch.data),0,&err);
  if(rc<0&&err==125)return;
  if(rc<=0){
   if(rc<0)translate(rc);
   if(notify(FD_CLOSE,rc<0?last:0))watch.phase=3;
   return;
  }
  watch.offset=0;watch.bytes=rc;
 }
 if(notify(FD_READ,0))watch.posted=1;
}
void FAR PASCAL __export __loadds NetTick(HWND h,UINT m,UINT id,DWORD now){
 int saved=last;
 (void)h;(void)m;(void)now;
 if(!watch.timer||id!=watch.timer||watch.inTick||owner!=GetCurrentTask())return;
 if(!IsWindow(watch.hwnd)){unwatch();return;}
 watch.inTick=1;sample();watch.inTick=0;last=saved;
}
int WSAPI WSAAsyncSelect(SOCKET s,HWND hwnd,u_int msg,long mask){
 u_long one=1;
 if(indexof(s)<0)return SOCKET_ERROR;
 if(!mask){if(s==watch.fd)unwatch();return 0;}
 if(!IsWindow(hwnd)||GetWindowTask(hwnd)!=owner||!msg)return fail(WSAEINVAL);
 if(mask&~(FD_CONNECT|FD_READ|FD_WRITE|FD_CLOSE))return fail(WSAEOPNOTSUPP);
 if(watch.fd!=INVALID_SOCKET&&watch.fd!=s&&(watch.timer||watch.bytes))return fail(WSAENOBUFS);
 if(ioctlsocket(s,FIONBIO,&one))return SOCKET_ERROR;
 if(watch.fd!=s)forget();
 watch.fd=s;watch.hwnd=hwnd;watch.msg=msg;watch.mask=mask;watch.posted=0;
 if(!watch.timer)watch.timer=SetTimer(NULL,0,55,(TIMERPROC)NetTick);
 if(!watch.timer){unwatch();return fail(WSAENOBUFS);}
 return 0;
}
int WSAPI __WSAFDIsSet(SOCKET s,fd_set *set){
 unsigned i;
 if(set&&set->fd_count<=FD_SETSIZE)for(i=0;i<set->fd_count;i++)if(set->fd_array[i]==s)return 1;
 return 0;
}
static int tomask(fd_set *set,Mask m){
 unsigned i,id;
 memset(m,0,8);
 if(!set)return 0;
 if(set->fd_count>FD_SETSIZE)return fail(WSAEINVAL);
 for(i=0;i<set->fd_count;i++){
  id=set->fd_array[i]&255;
  if(id>=64||indexof(set->fd_array[i])<0)return fail(WSAENOTSOCK);
  m[id/8]|=1<<(id%8);
 }
 return set->fd_count;
}
static int frommask(fd_set *set,Mask m){
 unsigned i,n=0,id;
 if(!set)return 0;
 for(i=0;i<set->fd_count;i++){
  id=set->fd_array[i]&255;
  if(m[id/8]&(1<<(id%8)))set->fd_array[n++]=set->fd_array[i];
 }
 set->fd_count=n;return n;
}
int WSAPI select(int nfds,fd_set *r,fd_set *w,fd_set *x,const struct timeval *tv){
 Mask a,b,c;struct timeval timeout;int rc;
 (void)nfds;
 if(!ready())return -1;
 if(tomask(r,a)<0||tomask(w,b)<0||tomask(x,c)<0)return -1;
 if((!r||!r->fd_count)&&(!w||!w->fd_count)&&(!x||!x->fd_count))return fail(WSAEINVAL);
 if(tv)timeout=*tv;
 rc=selectfn(64,r?a:NULL,w?b:NULL,x?c:NULL,tv?&timeout:NULL,&err);
 if(rc<0)return translate(rc);
 return frommask(r,a)+frommask(w,b)+frommask(x,c);
}
u_short WSAPI htons(u_short v){return (v<<8)|(v>>8);}
u_short WSAPI ntohs(u_short v){return htons(v);}
u_long WSAPI htonl(u_long v){return ((u_long)htons((WORD)v)<<16)|htons((WORD)(v>>16));}
u_long WSAPI ntohl(u_long v){return htonl(v);}
u_long WSAPI inet_addr(const char *p){
 u_long v=0;int i,num;
 if(!p)return INADDR_NONE;
 for(i=0;i<4;i++){
  if(*p<'0'||*p>'9')return INADDR_NONE;
  num=0;
  while(*p>='0'&&*p<='9'){num=num*10+*p++-'0';if(num>255)return INADDR_NONE;}
  v|=(u_long)num<<(8*i);
  if(i<3&&*p++!='.')return INADDR_NONE;
 }
 return *p?INADDR_NONE:v;
}
char * WSAPI inet_ntoa(struct in_addr a){
 BYTE *b=(BYTE *)&a;
 wsprintf(numeric,"%u.%u.%u.%u",b[0],b[1],b[2],b[3]);return numeric;
}
struct hostent * WSAPI gethostbyname(const char *name){
 int i,n=0;char ch;struct hostent *h;
 if(!ready())return NULL;
 if(resolving){fail(WSAEINPROGRESS);return NULL;}
 if(!name){fail(WSAEFAULT);return NULL;}
 for(i=0;(ch=name[i])!=0;i++){
  if(i>=253)goto invalid;
  if(ch=='.'){
   if(!n||name[i-1]=='-')goto invalid;
   n=0;
  }else{
   if(ch=='-'&&!n)goto invalid;
   if(!(ch>='0'&&ch<='9')&&!(ch>='A'&&ch<='Z')&&!(ch>='a'&&ch<='z')&&ch!='-')goto invalid;
   if(++n>63)goto invalid;
  }
 }
 if(!i||!n||name[i-1]=='-')goto invalid;
 lstrcpy(host,name);
 memset(&result,0,sizeof(result));
 ip=inet_addr(host);
 if(ip!=INADDR_NONE||!strcmp(host,"255.255.255.255")){
  list[0]=(char *)&ip;list[1]=NULL;aliases[0]=NULL;
  h=&result.host;h->h_name=host;h->h_aliases=aliases;
  h->h_addrtype=AF_INET;h->h_length=4;h->h_addr_list=list;
 }else{
  resolving=1;
  h=resolvefn(host,&result);
  resolving=0;
  if(!h||h->h_addrtype!=AF_INET||h->h_length!=4||!h->h_addr_list||!h->h_addr_list[0]){
   fail(WSAHOST_NOT_FOUND);return NULL;
  }
 }
 last=0;return h;
invalid:
 fail(WSAEINVAL);return NULL;
}
int WSAPI LibMain(HINSTANCE inst,WORD d,WORD heap,LPSTR cmd){
 (void)inst;(void)d;(void)cmd;if(heap)UnlockData(0);return 1;
}
int WSAPI WEP(int reason){
 (void)reason;
 if(refs&&GetCurrentTask()==owner){refs=1;WSACleanup();}
 return 1;
}
