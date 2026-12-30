/* Private broker owns DOS buffers. Notification callback only latches/posts. */
#define R5_ALLOC_MESSAGE (WM_USER+41)
#define R5_RETIRE_MESSAGE (WM_USER+42)
static HWND broker_window;static HTASK broker_task;static int broker_starting,broker_used,allocation_request=-1,allocation_done;
static WORD reclaimed,broker_errors,notices,last_allocation_task,valid_retire_buffers,retire_task_gone,orphan_cancelled;
static void maybe_stop_broker(void){if(broker_used&&broker_window&&!active_arenas&&allocation_request<0)PostMessage(broker_window,WM_CLOSE,0,0L);}
BOOL FAR PASCAL __loadds __export R5BrokerNotice(WORD event,DWORD value){WORD i;HTASK task;(void)value;if(event!=NFY_EXITTASK)return FALSE;task=GetCurrentTask();for(i=0;i<CONTEXTS;i++)if(contexts[i].token&&contexts[i].owner==task){contexts[i].abandoned=1;notices++;}if(broker_window)PostMessage(broker_window,R5_RETIRE_MESSAGE,0,0L);return FALSE;}
int FAR PASCAL __loadds __export R5BrokerAttach(HWND w){if(broker_window||GetWindowTask(w)!=GetCurrentTask()||GetWinFlags()!=0x13UL)return 0;if(!NotifyRegister(GetCurrentTask(),(LPFNNOTIFYCALLBACK)R5BrokerNotice,NF_NORMAL))return 0;broker_window=w;broker_task=GetCurrentTask();broker_used=0;return 1;}
int FAR PASCAL __loadds __export R5BrokerCanClose(void){return active_arenas==0&&allocation_request<0;}
int FAR PASCAL __loadds __export R5BrokerDetach(void){if(GetCurrentTask()!=broker_task||!R5BrokerCanClose())return 0;if(!NotifyUnRegister(broker_task))return 0;broker_task=0;broker_window=0;return 1;}
static void retire_abandoned(CONTEXT *c){WORD i;int busy=0;if(!c->token||!c->abandoned||c->polling)return;if(IsBadReadPtr(c->arena,SCRATCH+64U)){broker_errors++;return;}
 if(!c->retire_started){c->retire_started=GetTickCount();valid_retire_buffers++;if(!IsTask(c->owner))retire_task_gone++;}
 for(i=0;i<c->maxecbs;i++)if(c->slots[i].active){if(!guards(c,i)){broker_errors++;return;}if(rme(c,i)->busy)api(c,6,0,i*STRIDE,0,NULL);}
 while(c->nsockets) {
  i=c->nsockets-1;
  if(api(c,1,c->sockets[i],0,0,NULL)==0x100)return;
  remove_socket_from_context(c,i);
 }
 api(c,10,0,0,0,NULL);for(i=0;i<c->maxecbs;i++)if(c->slots[i].active&&rme(c,i)->busy)busy=1;
 if(busy){if(GetTickCount()-c->retire_started>2000UL&&!c->retire_reported){broker_errors++;c->retire_reported=1;}return;}
 for(i=0;i<c->maxecbs;i++)if(c->slots[i].active){c->slots[i].active=0;c->slots[i].user=NULL;active_events--;orphan_cancelled++;}
 /* USER retires a dead client's task timers. Never KillTimer(NULL,id) from
    this different task, where that id could belong to an unrelated timer. */
 if(IsTask(c->owner)){broker_errors++;return;}c->timer=0;
 if(GlobalDosFree(c->selector)){broker_errors++;return;}memset(c,0,sizeof(*c));active_arenas--;reclaimed++;
}
void FAR PASCAL __loadds __export R5BrokerMessage(UINT message){WORD i;DWORD dos;CONTEXT *c;if(GetCurrentTask()!=broker_task){broker_errors++;return;}
 if(message==R5_ALLOC_MESSAGE&&allocation_request>=0){broker_used=1;i=(WORD)allocation_request;if(i>=CONTEXTS){broker_errors++;allocation_done=-1;allocation_request=-1;return;}c=&contexts[i];if(c->token){broker_errors++;allocation_done=-1;allocation_request=-1;return;}dos=GlobalDosAlloc(SCRATCH+64L);last_allocation_task=(WORD)GetCurrentTask();if(!LOWORD(dos)){memset(c,0,sizeof(*c));allocation_done=-1;}else{c->selector=LOWORD(dos);c->segment=HIWORD(dos);c->arena=MK_FP(c->selector,0);_fmemset(c->arena,0,SCRATCH+64U);c->token=MAKELONG(i+1,++generation);active_arenas++;allocation_done=1;}allocation_request=-1;}
 if(message==R5_RETIRE_MESSAGE||message==WM_TIMER)for(i=0;i<CONTEXTS;i++)retire_abandoned(&contexts[i]);maybe_stop_broker();
}
static void broker_pump(void){MSG m;while(PeekMessage(&m,NULL,0,0,PM_REMOVE)){TranslateMessage(&m);DispatchMessage(&m);}Yield();}
static int ensure_broker(void){DWORD start;UINT launched;char path[128];if(broker_window&&IsWindow(broker_window)&&IsTask(broker_task))return 1;if(broker_starting)return 0;if(!sibling(self_instance,path,"IX286SRV.EXE"))return 0;
broker_starting=1;launched=WinExec(path,SW_HIDE);if(launched<32){broker_starting=0;return 0;}start=GetTickCount();while(!broker_window&&GetTickCount()-start<3000UL)broker_pump();broker_starting=0;return broker_window&&IsWindow(broker_window)&&IsTask(broker_task);}
int FAR PASCAL __loadds __export IPXInitialize(DWORD FAR *token,WORD count,WORD maxpacket){WORD i;DWORD start;CONTEXT *c;RMREGS r;
 if(!token||IsBadWritePtr(token,sizeof(DWORD))||count<1||count>SLOTS||maxpacket<30||maxpacket>LIMIT)return PRIVATE_CAPACITY;*token=0;
 memset(&r,0,sizeof(r));r.ax=0x7a00;if(!simulate(0x2f,&r)||((WORD)r.ax&255)!=255)return 0xF0;if(!ensure_broker()||allocation_request>=0)return PRIVATE_CAPACITY;
 for(i=0;i<CONTEXTS&&contexts[i].token;i++);if(i==CONTEXTS)return PRIVATE_CAPACITY;c=&contexts[i];memset(c,0,sizeof(*c));c->owner=GetCurrentTask();c->maxecbs=count;c->maxpacket=maxpacket;allocation_done=0;allocation_request=i;
 if(!PostMessage(broker_window,R5_ALLOC_MESSAGE,0,0L)){allocation_request=-1;memset(c,0,sizeof(*c));return PRIVATE_CAPACITY;}
 start=GetTickCount();while(!allocation_done&&GetTickCount()-start<3000UL)broker_pump();if(allocation_done!=1){if(allocation_request==(int)i){allocation_request=-1;memset(c,0,sizeof(*c));}maybe_stop_broker();return PRIVATE_CAPACITY;}
 c->timer=SetTimer(NULL,0,55,(TIMERPROC)R5Timer);if(!c->timer){if(!GlobalDosFree(c->selector)){memset(c,0,sizeof(*c));active_arenas--;}else broker_errors++;maybe_stop_broker();return PRIVATE_CAPACITY;}*token=c->token;return 0;
}
