/* Private IPX-only Win16/286 backend, socket recovery candidate. Original vendor DLL untouched.
 * Public IPX argument layouts follow the vendor's published Win16 examples.
 * Cooperative polling and original Win16 timers; protected ESR callback via ES:SI.
 */
#include "IPX286.H"
#include <dos.h>
#include <string.h>
#include <stddef.h>
#include <toolhelp.h>
#pragma pack(push,1)
typedef struct {DWORD link,esr;volatile BYTE busy,cc;WORD socket;BYTE workspace[16],immediate[6];WORD count;DWORD pointer;WORD size;} RMECB;
typedef struct {DWORD di,si,bp,reserved,bx,dx,cx,ax;WORD flags,es,ds,fs,gs,ip,cs,sp,ss;} RMREGS;
#pragma pack(pop)
#define CONTEXTS 4
#define SLOTS 8
#define STRIDE 672
#define LIMIT 576
#define SCRATCH (SLOTS*STRIDE)
#define PRIVATE_INVALID 0xFE
#define PRIVATE_CAPACITY 0xFD
typedef struct {R5ECB FAR *user;WORD capacity,socket;BYTE receive,active;} SLOT;
typedef struct {DWORD token;HTASK owner;WORD selector,segment,maxecbs,maxpacket;BYTE FAR *arena;WORD sockets[8],nsockets,timer,polling,terminating;BYTE socket_closing[8],abandoned,retire_reported;DWORD retire_started;SLOT slots[SLOTS];} CONTEXT;
static CONTEXT contexts[CONTEXTS];
static WORD generation=1,active_arenas,active_events,dispatched_callbacks,guard_errors,dpmi_errors;
static int pumping;
static int simulate(BYTE interrupt_number,RMREGS *rm){union REGS in,out;struct SREGS seg;memset(&in,0,sizeof(in));segread(&seg);in.w.ax=0x300;in.w.bx=interrupt_number;seg.es=FP_SEG(rm);in.w.di=FP_OFF(rm);int86x(0x31,&in,&out,&seg);if(out.w.cflag){dpmi_errors++;return 0;}return 1;}
static WORD api(CONTEXT *c,WORD fn,WORD dx,WORD off,BYTE al,WORD *returned){RMREGS r;memset(&r,0,sizeof(r));r.bx=fn;r.dx=dx;r.ax=al;r.es=c->segment;r.si=off;if(!simulate(0x7a,&r))return 0x100;if(returned)*returned=(WORD)r.dx;return (WORD)r.ax&255;}
static CONTEXT *find(DWORD token){WORD i;for(i=0;i<CONTEXTS;i++)if(token&&contexts[i].token==token&&!contexts[i].abandoned&&contexts[i].owner==GetCurrentTask())return &contexts[i];return NULL;}
static int socket_index(const CONTEXT *c, WORD socket)
{
    WORD index;
    for (index=0; index<c->nsockets; ++index)
        if (c->sockets[index]==socket)
            return (int)index;
    return -1;
}

static int socket_accepts_posts(const CONTEXT *c, WORD socket)
{
    int index=socket_index(c,socket);
    return index>=0 && !c->socket_closing[index];
}

static void remove_socket_from_context(CONTEXT *c, WORD index)
{
    WORD last=--c->nsockets;
    c->sockets[index]=c->sockets[last];
    c->socket_closing[index]=c->socket_closing[last];
    c->socket_closing[last]=0;
}
static RMECB FAR *rme(CONTEXT *c,WORD i){return (RMECB FAR *)(c->arena+i*STRIDE);}
static int guards(CONTEXT *c,WORD i){WORD n;BYTE FAR *p=c->arena+i*STRIDE+64+LIMIT;for(n=0;n<16;n++)if(p[n]!=0x5a){guard_errors++;return 0;}return 1;}
static void invoke_esr(FARPROC callback,R5ECB FAR *ecb){
 _asm {
  push ds
  push es
  push si
  push di
  les si,ecb
  call dword ptr callback
  pop di
  pop si
  pop es
  pop ds
 }
}
void FAR PASCAL __loadds __export R5Timer(HWND w,UINT m,UINT timer,DWORD ticks);
static void finish(CONTEXT *c,WORD i){SLOT *s=&c->slots[i];RMECB FAR *r=rme(c,i);R5ECB FAR *u=s->user;BYTE FAR *packet=c->arena+i*STRIDE+64;WORD j,n,pos=0,amount;BYTE code=r->cc;FARPROC callback;
 if(!s->active||r->busy)return;callback=(FARPROC)u->ESRAddress;
 if(!guards(c,i))code=PRIVATE_CAPACITY;
 if(s->receive&&code==0){n=(WORD)packet[2]*256U+packet[3];if(n<30||n>s->capacity)code=PRIVATE_CAPACITY;else for(j=0;j<u->fragmentCount&&pos<n;j++){amount=u->fragmentDescriptor[j].size;if(amount>n-pos)amount=n-pos;_fmemcpy(u->fragmentDescriptor[j].address,packet+pos,amount);pos+=amount;}}
 _fmemcpy(u->immediateAddress,r->immediate,6);u->completionCode=code;u->inUseFlag=0;s->active=0;s->user=NULL;active_events--;if(callback){dispatched_callbacks++;invoke_esr(callback,u);}
}
static void poll_context(CONTEXT *c){WORD i;DWORD token;if(!c->token||c->polling)return;token=c->token;c->polling=1;api(c,10,0,0,0,NULL);for(i=0;i<c->maxecbs&&c->token==token;i++)finish(c,i);if(c->token==token)c->polling=0;}
void FAR PASCAL __loadds __export IPXRelinquishControl(void){WORD i;if(pumping)return;pumping=1;for(i=0;i<CONTEXTS;i++)if(contexts[i].owner==GetCurrentTask()&&!contexts[i].abandoned)poll_context(&contexts[i]);pumping=0;}
void FAR PASCAL __loadds __export R5Timer(HWND w,UINT m,UINT timer,DWORD ticks){(void)w;(void)m;(void)timer;(void)ticks;IPXRelinquishControl();}
void FAR PASCAL __loadds __export IPXYield(void){IPXRelinquishControl();Yield();IPXRelinquishControl();}
static HINSTANCE self_instance;
#include "IXPATH.H"
#include "IXOWNER.INC"
WORD FAR PASCAL __loadds __export IPX286Version(void) {return IX286_ABI;}
int FAR PASCAL __loadds __export IPXOpenSocket(DWORD token,WORD FAR *socket,BYTE type){CONTEXT *c=find(token);WORD rc,actual;
 if(!c||!socket||IsBadWritePtr(socket,2))return PRIVATE_INVALID;if(c->terminating||c->nsockets==8)return PRIVATE_CAPACITY;
 rc=api(c,0,*socket,0,type,&actual);if(!rc){c->socket_closing[c->nsockets]=0;c->sockets[c->nsockets++]=actual;*socket=actual;}return rc;
}
static void post(DWORD token,R5ECB FAR *u,int receive){CONTEXT *c=find(token);WORD i,j,total=0,pos=0;DWORD sum=0;RMECB FAR *r;BYTE FAR *packet;
 if(!u||IsBadWritePtr(u,sizeof(R5ECB)))return;
 if(c&&!c->terminating&&!u->inUseFlag&&socket_accepts_posts(c,u->socketNumber)){
  /* Completion can run a client callback which retires this context. */
  poll_context(c);
  c=find(token);
  if(IsBadWritePtr(u,sizeof(R5ECB)))return;
 }
 if(!c||c->terminating||u->inUseFlag||u->fragmentCount<1||u->fragmentCount>5||!socket_accepts_posts(c,u->socketNumber)){if(!u->inUseFlag)u->completionCode=PRIVATE_INVALID;return;}
 if(u->ESRAddress&&IsBadCodePtr((FARPROC)u->ESRAddress)){u->completionCode=PRIVATE_INVALID;return;}
 for(j=0;j<u->fragmentCount;j++){WORD n=u->fragmentDescriptor[j].size;void FAR *p=u->fragmentDescriptor[j].address;sum+=n;if(sum>c->maxpacket||!p||(receive?IsBadWritePtr(p,n):IsBadReadPtr(p,n))){u->completionCode=PRIVATE_CAPACITY;return;}}
 if(sum<30){u->completionCode=PRIVATE_CAPACITY;return;}total=(WORD)sum;
 for(i=0;i<c->maxecbs&&c->slots[i].active;i++);if(i==c->maxecbs){u->completionCode=PRIVATE_CAPACITY;return;}
 r=rme(c,i);packet=c->arena+i*STRIDE+64;_fmemset(r,0,sizeof(*r));_fmemset(packet,0xa5,LIMIT);_fmemset(packet+LIMIT,0x5a,16);
 if(!receive)for(j=0;j<u->fragmentCount;j++){WORD n=u->fragmentDescriptor[j].size;_fmemcpy(packet+pos,u->fragmentDescriptor[j].address,n);pos+=n;}
 r->socket=u->socketNumber;r->count=1;r->pointer=MAKELONG(i*STRIDE+64,c->segment);r->size=total;_fmemcpy(r->immediate,u->immediateAddress,6);
 c->slots[i].user=u;c->slots[i].capacity=total;c->slots[i].socket=r->socket;c->slots[i].receive=(BYTE)receive;c->slots[i].active=1;active_events++;u->completionCode=0;u->inUseFlag=receive?0xfe:0xff;
 j=api(c,receive?4:3,0,i*STRIDE,0,NULL);if(j){r->busy=0;r->cc=(BYTE)(j==0x100?PRIVATE_INVALID:j);}finish(c,i);
}
void FAR PASCAL __loadds __export IPXListenForPacket(DWORD token,R5ECB FAR *ecb){post(token,ecb,1);}
void FAR PASCAL __loadds __export IPXSendPacket(DWORD token,R5ECB FAR *ecb){post(token,ecb,0);}
int FAR PASCAL __loadds __export IPXCancelEvent(DWORD token,R5ECB FAR *u){CONTEXT *c=find(token);WORD i,rc;if(!c)return PRIVATE_INVALID;for(i=0;i<c->maxecbs;i++)if(c->slots[i].active&&c->slots[i].user==u){rc=api(c,6,0,i*STRIDE,0,NULL);finish(c,i);return rc;}return 0xFF;}
/* Track each closing socket independently when cancellation calls the client. */
static int close_owned_socket(DWORD token, WORD socket)
{
    CONTEXT *c=find(token);
    WORD slot;
    int index;
    BYTE was_closing;

    if (!c || (index=socket_index(c,socket))<0)
        return 1;
    was_closing=c->socket_closing[index];
    if (was_closing && c->terminating!=2)
        return 1;
    c->socket_closing[index]=1;

    for (slot=0; slot<c->maxecbs; ++slot) {
        if (!c->slots[slot].active || c->slots[slot].socket!=socket)
            continue;
        IPXCancelEvent(token,c->slots[slot].user);
        if (find(token)!=c || socket_index(c,socket)<0)
            return 1;
    }
    index=socket_index(c,socket);
    if (api(c,1,socket,0,0,NULL)==0x100) {
        c->socket_closing[index]=was_closing;
        return 0;
    }
    remove_socket_from_context(c,(WORD)index);
    poll_context(c);
    return 1;
}

void FAR PASCAL __loadds __export IPXCloseSocket(DWORD token, WORD socket)
{
    close_owned_socket(token,socket);
}
void FAR PASCAL __loadds __export IPXGetInternetworkAddress(DWORD token,BYTE FAR *address){CONTEXT *c=find(token);if(!c||!address||IsBadWritePtr(address,10))return;api(c,9,0,SCRATCH,0,NULL);_fmemcpy(address,c->arena+SCRATCH,10);}
int FAR PASCAL __loadds __export IPXGetLocalTarget(DWORD token,BYTE FAR *dest,BYTE FAR *immediate,WORD FAR *ticks){CONTEXT *c=find(token);RMREGS r;WORD rc;if(!c||!dest||!immediate||!ticks||IsBadReadPtr(dest,12)||IsBadWritePtr(immediate,6)||IsBadWritePtr(ticks,2))return PRIVATE_INVALID;_fmemcpy(c->arena+SCRATCH,dest,12);memset(&r,0,sizeof(r));r.bx=2;r.es=c->segment;r.si=SCRATCH;r.di=SCRATCH+16;if(!simulate(0x7a,&r))return PRIVATE_INVALID;rc=(WORD)r.ax&255;if(!rc){_fmemcpy(immediate,c->arena+SCRATCH+16,6);*ticks=(WORD)r.cx;}return rc;}
WORD FAR PASCAL __loadds __export IPXGetMaxPacketSize(void){return LIMIT;}
WORD FAR PASCAL __loadds __export R5Query(WORD which){if(which==0)return active_arenas;if(which==1)return active_events;if(which==2)return dispatched_callbacks;if(which==3)return guard_errors;if(which==4)return dpmi_errors;if(which==5)return sizeof(R5ECB);if(which==6){WORD i,n=0;for(i=0;i<CONTEXTS;i++)if(contexts[i].timer)n++;return n;}if(which==7)return reclaimed;if(which==8){WORD i,n=0;for(i=0;i<CONTEXTS;i++)if(contexts[i].abandoned)n++;return n;}if(which==9)return broker_errors;if(which==10)return (WORD)broker_task;if(which==11)return broker_window!=NULL;if(which==12)return notices;if(which==13)return last_allocation_task;if(which==14)return valid_retire_buffers;if(which==15)return retire_task_gone;if(which==16)return orphan_cancelled;return 0xffff;}
int FAR PASCAL __loadds __export R5Terminate(DWORD token){CONTEXT *c=find(token);WORD i;DWORD start;if(!c)return PRIVATE_INVALID;if(c->terminating==2)return PRIVATE_CAPACITY;c->terminating=2;if(c->timer){KillTimer(NULL,c->timer);c->timer=0;}
 for(i=0;i<c->maxecbs;i++)if(c->slots[i].active)IPXCancelEvent(token,c->slots[i].user);
 while(c->nsockets) {
  if(!close_owned_socket(token,c->sockets[c->nsockets-1])) {
   c->terminating=1;
   return PRIVATE_CAPACITY;
  }
 }
 start=GetTickCount();for(;;){int live=0;poll_context(c);for(i=0;i<c->maxecbs;i++)if(c->slots[i].active)live=1;if(!live)break;if(GetTickCount()-start>2000L){c->terminating=1;return PRIVATE_CAPACITY;}Yield();}
 if(GlobalDosFree(c->selector)){c->terminating=1;return PRIVATE_CAPACITY;}memset(c,0,sizeof(*c));active_arenas--;maybe_stop_broker();return 0;
}
int FAR PASCAL __loadds LibMain(HINSTANCE instance,WORD data,WORD heap,LPSTR command){self_instance=instance;(void)data;(void)command;if(heap)UnlockData(0);return sizeof(R5ECB)==66&&sizeof(RMECB)==42&&sizeof(RMREGS)==50;}
int FAR PASCAL __loadds __export WEP(int reason){WORD i;(void)reason;for(i=0;i<CONTEXTS;i++)if(contexts[i].token&&!contexts[i].abandoned&&contexts[i].owner==GetCurrentTask())R5Terminate(contexts[i].token);return 1;}

int FAR PASCAL __loadds __export IPX286Shutdown(DWORD token) {return R5Terminate(token);}
