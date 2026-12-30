/* Two independent Win16 tasks, plus an ordinary client exiting mid-receive. */
#define STRICT
#include "IPX286.H"
#include <string.h>
#include <stdio.h>
#define LEFT 0x8652
#define RIGHT 0x8752
#define EXTRA 0x8452
#define ROUNDS 8
static DWORD token;
static R5INIT init;
static R5OPEN opens;
static R5CLOSE closes;
static R5TERM term;
static R5POST listenp,sendp;
static R5YIELD ipxyield;
static R5ADDRESS address;
static R5QUERY q,hold;
static WORD local,remote;
static BYTE addr[10],packet[576],buf[592];
static R5ECB rx,tx;
static FILE *logfile;
static HINSTANCE dll;
#define REQUIRE(x) do { if(!(x)) { fprintf(logfile,"FAIL line=%u\n",(WORD)__LINE__); fflush(logfile); return 0; } } while(0)
static void pump(void) {
    MSG m;
    while(PeekMessage(&m,NULL,0,0,PM_REMOVE)) {
        TranslateMessage(&m);
        DispatchMessage(&m);
    }
    ipxyield();
}
#define WAIT(x) do { DWORD t=GetTickCount(); while(!(x)&&GetTickCount()-t<9000UL) pump(); REQUIRE(x); } while(0)

static void prepare(R5ECB *e,BYTE *data,WORD n) {
    memset(e,0,sizeof(*e));
    e->socketNumber=local;
    e->fragmentCount=1;
    e->fragmentDescriptor[0].address=data;
    e->fragmentDescriptor[0].size=n;
}
static int arm(void) {
    memset(buf,0xa5,sizeof(buf));
    prepare(&rx,buf,576);
    listenp(token,&rx);
    REQUIRE(rx.inUseFlag==254);
    return 1;
}
static BYTE content(WORD seq,WORD i,WORD src) {
    return (BYTE)(i*17U+seq*53U+(src>>8));
}
static WORD size_for(WORD seq) {
    static WORD lengths[]={32,48,128,576};
    return lengths[seq%4];
}
static int send_data(WORD seq) {
    WORD i,n=size_for(seq);
    memset(packet,0,n);
    packet[0]=packet[1]=255;
    memcpy(packet+6,addr,10);
    memcpy(packet+16,&remote,2);
    for(i=30;i<n;i++)packet[i]=content(seq,i,local);
    prepare(&tx,packet,n);
    memcpy(tx.immediateAddress,addr+4,6);
    sendp(token,&tx);
    WAIT(!tx.inUseFlag);
    REQUIRE(!tx.completionCode);
    return 1;
}
static int receive_data(WORD seq) {
    WORD i,n=size_for(seq);
    WAIT(!rx.inUseFlag);
    REQUIRE(!rx.completionCode);
    REQUIRE((WORD)(buf[2]*256U+buf[3])==n);
    REQUIRE(!memcmp(buf+16,&local,2)&&!memcmp(buf+28,&remote,2));
    REQUIRE(!memcmp(buf+10,addr+4,6)&&!memcmp(buf+22,addr+4,6));
    for(i=30;i<n;i++)REQUIRE(buf[i]==content(seq,i,remote));
    for(i=n;i<sizeof(buf);i++)REQUIRE(buf[i]==0xa5);
    fprintf(logfile,"RX seq=%u bytes=%u exact=1 guard=1 sockets=1 nodes=1\n",seq,n);
    fflush(logfile);
    return 1;
}
static int exchange(WORD seq) {
    REQUIRE(send_data(seq));
    REQUIRE(receive_data(seq));
    return 1;
}
static int saturation(WORD round) {
    DWORD extra1=0,extra2=0,probe=1,old;
    WORD a=0x8852,b=0x8952,unused=0;
    REQUIRE(!init(&extra1,1,576) && !init(&extra2,1,576));
    REQUIRE(!opens(extra1,&a,0) && !opens(extra2,&b,0));
    REQUIRE(q(0)==4 && q(1)==2 && q(6)==4);
    REQUIRE(init(&probe,1,576)==IX286_CAPACITY && probe==0);
    REQUIRE(q(0)==4 && q(1)==2 && q(6)==4 && rx.inUseFlag==254);
    old=extra1;
    REQUIRE(!term(old) && q(0)==3);
    REQUIRE(!init(&extra1,1,576) && extra1!=old && LOWORD(old)==LOWORD(extra1));
    REQUIRE(opens(old,&unused,0)==IX286_INVALID && term(old)==IX286_INVALID);
    a=0x8852;
    REQUIRE(!opens(extra1,&a,0) && a==0x8852);
    REQUIRE(!term(extra2) && !term(extra1));
    REQUIRE(q(0)==2 && q(1)==2 && q(6)==2 && !q(4) && !q(9));
    fprintf(logfile,"LIMIT n=%u used=4 rejected=253 stale=254 reused=1 intact=2\n",round);
    fflush(logfile);
    return 1;
}
static int supervise(void) {
    HINSTANCE echo,child;
    DWORD t,elapsed;
    WORD i,s,errors;
    echo=(HINSTANCE)WinExec("C:\\R8ECHO.EXE",SW_HIDE);
    REQUIRE((UINT)echo>=32);
    for(i=0;i<ROUNDS;i++) {
        REQUIRE(arm());
        WAIT(q(0)==2&&q(1)==2&&q(6)==2);
        REQUIRE(q(7)==i&&!q(8)&&q(11));
        REQUIRE(saturation(i));
        fprintf(logfile,"LOADED n=%u refs=%u\n",i,GetModuleUsage(dll));
        fflush(logfile);
        if(hold)hold(1);
        errors=q(4);
        child=(HINSTANCE)WinExec("C:\\IXEXIT.EXE",SW_HIDE);
        REQUIRE((UINT)child>=32);
        WAIT(!GetModuleUsage(child));
        if(hold) {
            WAIT(q(4)>errors&&q(8)==1);
            t=GetTickCount();
            REQUIRE(q(0)==3&&q(1)==3&&q(7)==i);
            s=EXTRA;
            REQUIRE(opens(token,&s,0)==255);
            REQUIRE(exchange(i*2));
            while(GetTickCount()-t<2500UL)pump();
            elapsed=GetTickCount()-t;
            REQUIRE(q(0)==3&&q(8)==1&&q(7)==i&&q(4)-errors>=3);
            s=EXTRA;
            REQUIRE(opens(token,&s,0)==255);
            fprintf(logfile,"HOLD n=%u ms=%lu failures=%u occupied=2 live=1\n",i,elapsed,q(4)-errors);
            hold(0);
        }
        WAIT(q(7)==i+1&&!q(8)&&q(0)==2&&q(6)==2);
        REQUIRE(!q(9)&&!q(3)&&q(11)&&q(12)==i+1&&q(14)==i+1&&q(15)==i+1&&q(16)==i+1);
        REQUIRE(hold||!q(4));
        fprintf(logfile,"AFTER_EXIT n=%u refs=%u\n",i,GetModuleUsage(dll));
        fflush(logfile);
        s=EXTRA;
        REQUIRE(!opens(token,&s,0)&&s==EXTRA);
        closes(token,s);
        if(!hold) {
            REQUIRE(q(1)==2&&rx.inUseFlag==254);
            REQUIRE(exchange(i*2));
        }
        REQUIRE(arm());
        WAIT(q(1)==2);
        REQUIRE(exchange(i*2+1));
        fprintf(logfile,"CYCLE n=%u reclaims=%u cancels=%u reused=1 free=%lu\n",i,q(7),q(16),GetFreeSpace(0));
        fflush(logfile);
    }
    WAIT(!GetModuleUsage(echo)&&q(0)==1&&q(1)==0&&q(6)==1);
    return 1;
}
static int run(int responder) {
    WORD i;
    IXVERSION version;IXLIMIT limit;
    dll=LoadLibrary("IPX286.DLL");
    REQUIRE((UINT)dll>=32&&GetWinFlags()==0x13UL);
    version=(IXVERSION)GetProcAddress(dll,"IPX286VERSION");
    limit=(IXLIMIT)GetProcAddress(dll,"IPXGETMAXPACKETSIZE");
    REQUIRE(version&&limit&&version()==IX286_ABI&&limit()==IX286_LIMIT);
    REQUIRE(!GetModuleHandle("R6IPX9") && !GetModuleHandle("R5IPX8"));
    fprintf(logfile,"ABI=%04X flags=%08lX bytes=%u\n",version(),GetWinFlags(),limit());
    init=(R5INIT)GetProcAddress(dll,"IPXINITIALIZE");
    opens=(R5OPEN)GetProcAddress(dll,"IPXOPENSOCKET");
    closes=(R5CLOSE)GetProcAddress(dll,"IPXCLOSESOCKET");
    term=(R5TERM)GetProcAddress(dll,"R5TERMINATE");
    sendp=(R5POST)GetProcAddress(dll,"IPXSENDPACKET");
    listenp=(R5POST)GetProcAddress(dll,"IPXLISTENFORPACKET");
    ipxyield=(R5YIELD)GetProcAddress(dll,"IPXYIELD");
    address=(R5ADDRESS)GetProcAddress(dll,"IPXGETINTERNETWORKADDRESS");
    q=(R5QUERY)GetProcAddress(dll,"R5QUERY");
    hold=(R5QUERY)GetProcAddress(dll,"R8HOLD");
    REQUIRE(!hold);
    REQUIRE(init&&opens&&closes&&term&&sendp&&listenp&&ipxyield&&address&&q);
    local=responder?RIGHT:LEFT;
    remote=responder?LEFT:RIGHT;
    REQUIRE(!init(&token,8,576)&&!opens(token,&local,0));
    address(token,addr);
    fprintf(logfile,"START task=%u token=%08lX socket=%04X test=%u\n",(UINT)GetCurrentTask(),token,local,hold?1:0);
    fflush(logfile);
    if(responder) {
        for(i=0;i<ROUNDS*2;i++) {
            REQUIRE(arm());
            REQUIRE(receive_data(i));
            REQUIRE(send_data(i));
        }
    } else REQUIRE(supervise());
    REQUIRE(!term(token));
    if(!responder) {
        fprintf(logfile,"BEFORE_DETACH broker=%u refs=%u\n",q(11),GetModuleUsage(dll));
        fflush(logfile);
        WAIT(!q(11)&&GetModuleUsage(dll)==1);
        fprintf(logfile,"FINAL blocks=%u events=%u timers=%u orphans=%u broker=%u errors=%u guards=%u dpmi=%u refs=%u\n",
            q(0),q(1),q(6),q(8),q(11),q(9),q(3),q(4),GetModuleUsage(dll));
        REQUIRE(!q(0)&&!q(1)&&!q(6)&&!q(8)&&!q(9)&&!q(3));
    }
    FreeLibrary(dll);
    return 1;
}
int PASCAL WinMain(HINSTANCE a,HINSTANCE b,LPSTR c,int show) {
    int ok;
    (void)a;(void)b;(void)c;(void)show;
    logfile=fopen(RESPONDER?"C:\\R8ECHO.LOG":"C:\\R8LIVE.LOG","wx");
    if(!logfile)return 1;
    ok=run(RESPONDER);
    fprintf(logfile,ok?"R8_PASS\n":"R7RECOV_HARNESS_FAILURE\n");
    fclose(logfile);
#if !RESPONDER
    if(ok)ExitWindows(0L,0);
#endif
    return !ok;
}
