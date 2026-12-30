/* Win16 comparative workload. Private copies only. Final time post-DOS captured by TICK10.COM. */
#include <windows.h>
#include <toolhelp.h>
#include <string.h>
static HFILE log10;
static char buffer[180];
static void mark(UINT step,UINT status){
 DWORD t=GetTickCount();DWORD f=GetFreeSpace(0);
 wsprintf(buffer,"%u %u %lu %lu %u %u %08lX\r\n",step,status,t,f,GetFreeSystemResources(GFSR_USERRESOURCES),GetFreeSystemResources(GFSR_GDIRESOURCES),GetWinFlags());
 _lwrite(log10,buffer,lstrlen(buffer));
}
static void pump(void){
 MSG m;
 while(PeekMessage(&m,NULL,0,0,PM_REMOVE)){TranslateMessage(&m);DispatchMessage(&m);}
 Yield();
}
static int note(UINT j){
 HWND w,e;DWORD started;char text[64];UINT a;
 if(FindWindow("Notepad",NULL))return 0;
 mark(j,1);started=GetTickCount();
 a=WinExec("C:\\WINDOWS\\NOTEPAD.EXE C:\\KNOWN.TXT",SW_SHOWNORMAL);if(a<32)return 0;
 do{pump();w=FindWindow("Notepad",NULL);e=w?GetWindow(w,GW_CHILD):NULL;
    if(e&&GetClassName(e,text,63)&&!lstrcmpi(text,"edit")&&SendMessage(e,WM_GETTEXT,63,(LPARAM)(LPSTR)text)&&!lstrcmp(text,"LAB286-VGA-READ"))break;
 }while(GetTickCount()-started<10000UL);
 if(!e||lstrcmp(text,"LAB286-VGA-READ")||SendMessage(e,EM_GETMODIFY,0,0L))return 0;
 mark(j+1,1);started=GetTickCount();PostMessage(w,WM_CLOSE,0,0L);
 while(IsWindow(w)&&GetTickCount()-started<6000UL)pump();
 if(IsWindow(w))return 0;
 mark(j+2,1);return 1;
}
static int draw(void){
 UINT i;HDC base=GetDC(NULL),dc;HBITMAP b,old;int ok=1;
 if(!base)return 0;
 dc=CreateCompatibleDC(base);b=CreateBitmap(128,64,1,1,NULL);
 if(!dc||!b)return 0;
 old=SelectObject(dc,b);if(!old)ok=0;
 for(i=0;i<256&&ok;i++){
  if(!PatBlt(dc,0,0,128,64,BLACKNESS)||!PatBlt(dc,1,1,64,32,WHITENESS))ok=0;
  if(!BitBlt(dc,65,1,60,32,dc,1,1,SRCCOPY))ok=0;
  if(GetPixel(dc,0,0)!=RGB(0,0,0)||GetPixel(dc,99,20)!=RGB(255,255,255)||GetPixel(dc,125,1)!=0)ok=0;
 }
 if(old)SelectObject(dc,old);
 if(!DeleteObject(b)||!DeleteDC(dc))ok=0;
 ReleaseDC(NULL,base);return ok;
}
static int heap10(void){
 UINT i;HGLOBAL h;LPSTR p;
 for(i=0;i<512;i++){
    h=GlobalAlloc(GMEM_MOVEABLE|GMEM_ZEROINIT,1024UL);if(!h)return 0;
    p=GlobalLock(h);if(!p||p[0]||p[1023])return 0;
    p[1023]=(char)i;
    GlobalUnlock(h);if(GlobalFree(h))return 0;
 }
 return 1;
}
static int block10(void){
 HGLOBAL a,b;LPSTR s,d;UINT k,i;HFILE f;
 a=GlobalAlloc(GMEM_MOVEABLE,8192UL);b=GlobalAlloc(GMEM_MOVEABLE,8192UL);
 if(!a||!b)return 0;
 s=GlobalLock(a);d=GlobalLock(b);if(!s||!d)return 0;
 for(i=0;i<8192;i++)s[i]=(char)(i*17+1);
 mark(40,1);
 for(k=0;k<128;k++){s[k]=(char)(k+7);memcpy(d,s,8192);if(d[k]!=s[k])return 0;}
 if(memcmp(s,d,8192))return 0;
 mark(41,1);
 f=_lcreat("C:\\DATA10.BIN",0);if(f==HFILE_ERROR)return 0;
 for(i=0;i<16;i++)if(_lwrite(f,d,8192)!=8192)return 0;
 if(_lclose(f)==HFILE_ERROR)return 0;
 mark(42,1);
 f=_lopen("C:\\DATA10.BIN",OF_READ);if(f==HFILE_ERROR)return 0;
 for(i=0;i<16;i++){memset(d,0,8192);if(_lread(f,d,8192)!=8192||memcmp(d,s,8192))return 0;}
 if(_lclose(f)==HFILE_ERROR)return 0;
 mark(43,1);
 GlobalUnlock(a);GlobalUnlock(b);
 return !GlobalFree(a)&&!GlobalFree(b);
}
int PASCAL WinMain(HINSTANCE inst,HINSTANCE prev,LPSTR cmd,int show){
 int ok,cycle; (void)inst;(void)prev;(void)cmd;(void)show;
 log10=_lcreat("C:\\PROBE10.LOG",0);if(log10==HFILE_ERROR)return 1;
 for(cycle=0;cycle<10;cycle++) {
 ok=(GetWinFlags()&0x1f)==0x13;mark(0,ok);
 if(ok)ok=note(10);
 if(ok)ok=note(20);
 if(ok){mark(30,1);ok=draw();mark(31,ok);}
 if(ok){mark(32,1);ok=heap10();mark(33,ok);}
 if(ok)ok=block10();
 mark(99,ok);if(!ok)break;
 }
 _lclose(log10);
 return !ok;
}
