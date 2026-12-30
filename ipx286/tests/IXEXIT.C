/* Own ordinary client lifecycle diagnostic of our private IPX candidate only. */
#define STRICT
#include "IPX286.H"
#include <string.h>
static R5ECB rx;static BYTE buffer[576];
int PASCAL WinMain(HINSTANCE a,HINSTANCE b,LPSTR c,int show){char out[200];HINSTANCE dll;R5INIT init;R5OPEN opens;R5POST listenp;R5QUERY query;DWORD token=0;WORD socket=0x8452;int rc=1;HFILE lf;(void)a;(void)b;(void)c;(void)show;
 lf=_lopen("C:\\R5LIFC.LOG",OF_WRITE|OF_SHARE_DENY_NONE);if(lf==HFILE_ERROR)lf=_lcreat("C:\\R5LIFC.LOG",0);if(lf==HFILE_ERROR)return 1;_llseek(lf,0L,2);
 dll=LoadLibrary("IPX286.DLL");if((UINT)dll<32)goto done;
 init=(R5INIT)GetProcAddress(dll,"IPXINITIALIZE");opens=(R5OPEN)GetProcAddress(dll,"IPXOPENSOCKET");listenp=(R5POST)GetProcAddress(dll,"IPXLISTENFORPACKET");query=(R5QUERY)GetProcAddress(dll,"R5QUERY");if(!init||!opens||!listenp||!query)goto done;
 if(init(&token,8,576)||opens(token,&socket,0))goto done;memset(&rx,0,sizeof(rx));rx.socketNumber=socket;rx.fragmentCount=1;rx.fragmentDescriptor[0].address=buffer;rx.fragmentDescriptor[0].size=sizeof(buffer);listenp(token,&rx);if(!rx.inUseFlag)goto done;
 wsprintf(out,"CHILD_NORMAL_EXIT task=%u token=%08lX socket=%04X pending=%u arenas=%u events=%u timers=%u flags=%08lX\r\n",(UINT)GetCurrentTask(),token,socket,rx.inUseFlag,query(0),query(1),query(6),GetWinFlags());_lwrite(lf,out,lstrlen(out));rc=0;
done:
 _lclose(lf);
 /* Balance this client's load. Leave the receive and context pending so
    the broker must still recover them on the actual task exit. */
 if((UINT)dll>=32)FreeLibrary(dll);
 return rc;
}
