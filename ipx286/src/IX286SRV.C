/* Own hidden Win16 broker. Original ToolHelp/USER task mechanisms only. */
#define STRICT
#include <windows.h>
#include <string.h>
#include "IXPATH.H"
typedef int(FAR PASCAL *ATTACH)(HWND);typedef int(FAR PASCAL *CHECK)(void);typedef void(FAR PASCAL *DISPATCH)(UINT);
static HINSTANCE dll;static ATTACH attach;static CHECK canclose,detach;static DISPATCH dispatch;static int attached;
LRESULT FAR PASCAL __export Proc(HWND w,UINT m,WPARAM a,LPARAM b){if(m==WM_CREATE){if(!attach(w))return -1;attached=1;if(!SetTimer(w,1,100,NULL))return -1;return 0;}if(m==WM_USER+41||m==WM_USER+42||m==WM_TIMER){dispatch(m);return 0;}if(m==WM_QUERYENDSESSION)return canclose();if(m==WM_CLOSE){if(canclose()&&detach()){attached=0;DestroyWindow(w);}return 0;}if(m==WM_DESTROY){KillTimer(w,1);if(attached){detach();attached=0;}PostQuitMessage(0);return 0;}return DefWindowProc(w,m,a,b);}
int PASCAL WinMain(HINSTANCE a,HINSTANCE b,LPSTR c,int show){char path[128];WNDCLASS wc;MSG m;HWND w;(void)b;(void)c;(void)show;if(!sibling(a,path,"IPX286.DLL")||!GetModuleHandle("IPX286"))return 1;dll=LoadLibrary(path);if((UINT)dll<32)return 1;attach=(ATTACH)GetProcAddress(dll,"R5BROKERATTACH");canclose=(CHECK)GetProcAddress(dll,"R5BROKERCANCLOSE");detach=(CHECK)GetProcAddress(dll,"R5BROKERDETACH");dispatch=(DISPATCH)GetProcAddress(dll,"R5BROKERMESSAGE");if(!attach||!canclose||!detach||!dispatch){FreeLibrary(dll);return 2;}memset(&wc,0,sizeof(wc));wc.lpfnWndProc=Proc;wc.hInstance=a;wc.lpszClassName="IX286SRV";if(!RegisterClass(&wc)){FreeLibrary(dll);return 3;}w=CreateWindow("IX286SRV","Private IPX resource owner",WS_POPUP,0,0,1,1,NULL,NULL,a,NULL);if(!w){if(attached){detach();attached=0;}FreeLibrary(dll);return 4;}while(GetMessage(&m,NULL,0,0)){TranslateMessage(&m);DispatchMessage(&m);}FreeLibrary(dll);return 0;}
