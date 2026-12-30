/* Own fresh-profile initializer using the documented Windows3.1 shell DDE API.
 * Refuses an existing Groups section; no deletion/replacement of user groups.
 * No original executable or private network/mail data is modified.
 */
#include <windows.h>
#include <ddeml.h>

static HFILE logfile;
static DWORD instance;
static HCONV conversation;
static FARPROC callback;
static void line(LPCSTR s){_lwrite(logfile,s,lstrlen(s));_lwrite(logfile,"\r\n",2);}
HDDEDATA FAR PASCAL ddeproc(UINT t,UINT f,HCONV c,HSZ a,HSZ b,HDDEDATA h,DWORD x,DWORD y){
 (void)t;(void)f;(void)c;(void)a;(void)b;(void)h;(void)x;(void)y;return NULL;
}
static int command(LPSTR s){
 DWORD result=0;HDDEDATA ack;char text[220];
 ack=DdeClientTransaction((LPBYTE)s,(DWORD)lstrlen(s)+1,conversation,0,0,XTYP_EXECUTE,15000UL,&result);
 wsprintf(text,"SHELL_EXEC ack=%u error=%u command=%s",ack!=0,DdeGetLastError(instance),s);line(text);
 return ack!=0;
}
static int group(LPCSTR name,LPCSTR filename){char text[160];wsprintf(text,"[CreateGroup(%s,C:\\WINDOWS\\%s)]",name,filename);return command(text);}
static int item(LPCSTR name,LPCSTR file){char text[160];wsprintf(text,"[AddItem(C:\\WINDOWS\\%s,%s)]",file,name);return command(text);}
int PASCAL WinMain(HINSTANCE app,HINSTANCE old,LPSTR tail,int show){
 HSZ service=0,topic=0;char keys[1024],text[100];int good;
 (void)old;(void)tail;(void)show;
 logfile=_lcreat("C:\\GRPINIT.LOG",0);if(logfile==HFILE_ERROR)return 1;
 wsprintf(text,"GRPINIT_START flags=%08lX",GetWinFlags());line(text);
 good=GetWinFlags()==0x13UL && FindWindow("Progman",NULL)!=NULL;
 if(GetPrivateProfileString("Groups",NULL,"",keys,sizeof(keys),"PROGMAN.INI")!=0){line("GRPINIT_REFUSED_EXISTING_GROUPS");good=0;}
 callback=MakeProcInstance((FARPROC)ddeproc,app);
 if(good)good=DdeInitialize(&instance,(PFNCALLBACK)callback,APPCMD_CLIENTONLY,0)==DMLERR_NO_ERROR;
 if(good){service=DdeCreateStringHandle(instance,"PROGMAN",CP_WINANSI);topic=DdeCreateStringHandle(instance,"PROGMAN",CP_WINANSI);conversation=DdeConnect(instance,service,topic,NULL);good=conversation!=NULL;}
 if(good)good=group("Main","MAIN.GRP") && item("File Manager","WINFILE.EXE") && item("Control Panel","CONTROL.EXE") && item("Print Manager","PRINTMAN.EXE") && item("PIF Editor","PIFEDIT.EXE");
 if(good)good=group("Accessories","ACCESSOR.GRP") && item("Notepad","NOTEPAD.EXE") && item("Write","WRITE.EXE") && item("Calculator","CALC.EXE") && item("Terminal","TERMINAL.EXE") && item("Media Player","SYSTEM\\MPLAYER.EXE") && item("Sound Recorder","SYSTEM\\SOUNDREC.EXE");
 if(good)good=group("Network","NETWORK.GRP") && item("ClipBook Viewer","CLIPBRD.EXE") && item("Microsoft Mail","SYSTEM\\MSMAIL.EXE") && item("Schedule Plus","SYSTEM\\SCHDPLUS.EXE");
 if(conversation)DdeDisconnect(conversation);
 if(service)DdeFreeStringHandle(instance,service);
 if(topic)DdeFreeStringHandle(instance,topic);
 if(instance)DdeUninitialize(instance);
 if(callback)FreeProcInstance(callback);
 if(good){WriteProfileString("windows","run","");line("GRPINIT_DONE_FUNCTIONAL");}
 else line("GRPINIT_DONE_FAIL");
 _lclose(logfile);return good?0:1;
}
