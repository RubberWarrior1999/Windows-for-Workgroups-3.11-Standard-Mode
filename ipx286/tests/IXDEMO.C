/* Win16 single-task sample with a private IPX286 ABI, for a fresh test profile. */
#define STRICT
#include "IPX286.H"
#include <stdio.h>
#include <string.h>
static FILE *logfile;
static IX286_ECB pending[9];
static BYTE data[9][80];
#define CHECK(cond) do { if(!(cond)){fprintf(logfile,"FAIL line=%u\n",(WORD)__LINE__);fflush(logfile);return 0;} }while(0)

static int cycle(WORD round) {
    HINSTANCE dll;
    DWORD token=0,t;
    WORD socket=0,i,j;
    MSG msg;
    R5INIT init;
    R5TERM term;
    R5OPEN open_socket;
    R5CLOSE close_socket;
    R5POST listen;
    R5CANCEL cancel;
    R5QUERY query;
    IXVERSION version;
    int rc;
    CHECK(!GetModuleHandle("IPX286"));
    dll=LoadLibrary("C:\\IX286\\IPX286.DLL");
    CHECK((UINT)dll>=32);
    version=(IXVERSION)GetProcAddress(dll,"IPX286VERSION");
    init=(R5INIT)GetProcAddress(dll,"IPXINITIALIZE");
    term=(R5TERM)GetProcAddress(dll,"IPX286SHUTDOWN");
    open_socket=(R5OPEN)GetProcAddress(dll,"IPXOPENSOCKET");
    close_socket=(R5CLOSE)GetProcAddress(dll,"IPXCLOSESOCKET");
    listen=(R5POST)GetProcAddress(dll,"IPXLISTENFORPACKET");
    cancel=(R5CANCEL)GetProcAddress(dll,"IPXCANCELEVENT");
    query=(R5QUERY)GetProcAddress(dll,"R5QUERY");
    CHECK(version && version()==IX286_ABI && init && term && open_socket &&
          close_socket && listen && cancel && query && query(5)==sizeof(IX286_ECB));
    CHECK(init(&token,9,576)==IX286_CAPACITY && !query(0));
    CHECK(init(&token,8,577)==IX286_CAPACITY && !query(0));
    CHECK(!init(&token,8,576) && token && !open_socket(token,&socket,0) && socket);
    CHECK(GetModuleHandle("IX286SRV") && query(11));
    memset(pending,0,sizeof(pending));
    memset(data,0x5a,sizeof(data));
    for(i=0;i<9;i++){
        pending[i].socketNumber=socket;
        pending[i].fragmentCount=1;
        pending[i].fragmentDescriptor[0].address=data[i];
        pending[i].fragmentDescriptor[0].size=64;
        listen(token,&pending[i]);
        if(i<8)CHECK(pending[i].inUseFlag==0xfe);
    }
    CHECK(!pending[8].inUseFlag && pending[8].completionCode==IX286_CAPACITY && query(1)==8);
    for(i=0;i<8;i++){
        rc=cancel(token,&pending[i]);
        CHECK(!rc && !pending[i].inUseFlag && pending[i].completionCode==0xfc);
        CHECK(query(1)==7-i);
    }
    listen(token,&pending[8]);
    CHECK(pending[8].inUseFlag==0xfe && query(1)==1);
    CHECK(!cancel(token,&pending[8]) && pending[8].completionCode==0xfc);
    for(i=0;i<9;i++)for(j=0;j<80;j++)CHECK(data[i][j]==0x5a);
    close_socket(token,socket);
    CHECK(!term(token));
    t=GetTickCount();
    while((query(11)||GetModuleUsage(dll)!=1) && GetTickCount()-t<5000UL){
        while(PeekMessage(&msg,NULL,0,0,PM_REMOVE)){
            TranslateMessage(&msg);
            DispatchMessage(&msg);
        }
        Yield();
    }
    CHECK(!query(0)&&!query(1)&&!query(3)&&!query(4)&&!query(6)&&!query(8)&&!query(9)&&!query(11));
    CHECK(GetModuleUsage(dll)==1);
    FreeLibrary(dll);
    CHECK(!GetModuleHandle("IPX286")&&!GetModuleHandle("IX286SRV"));
    fprintf(logfile,"DEMO n=%u socket=%04X pending=8 ninth=253 cancelled=9 guards=1 unloaded=1\n",round,socket);
    fflush(logfile);
    return 1;
}

int PASCAL WinMain(HINSTANCE self,HINSTANCE old,LPSTR cmd,int show) {
    WORD n;
    (void)self;(void)cmd;(void)show;
    if(old||GetWinFlags()!=0x13UL)return 1;
    logfile=fopen("C:\\IXDEMO.LOG","wx");
    if(!logfile)return 1;
    for(n=0;n<4;n++)if(!cycle(n)){
        fprintf(logfile,"R7RECOV_HARNESS_FAILURE\n");
        fclose(logfile);
        return 2;
    }
    fprintf(logfile,"IXDEMO_PASS\n");
    fclose(logfile);
    ExitWindows(0L,0);
    return 0;
}
