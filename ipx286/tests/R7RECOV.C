/* Isolated regression for cleanup, nested socket close and retry. */
#define STRICT
#include "IPX286.H"
#include <stdio.h>
#include <string.h>

static R5INIT initialize;
static R5OPEN open_socket;
static R5CLOSE close_socket;
static R5POST listen_packet, send_packet;
static R5TERM terminate;
static R5CANCEL cancel_event;
static R5ADDRESS get_address;
static R5YIELD yield_ipx;
static R5QUERY query;
static DWORD tested_context;
static WORD socket_a, socket_b, callback_a, callback_b, callback_term, callback_errors;
static WORD term_open_rc, term_socket, term_post_busy, term_post_code, nested_busy, nested_code;
static BYTE temp_buffer[96];
static R5ECB nested_ecb, term_ecb;

static void init_ecb(R5ECB *ecb, WORD socket, BYTE *buffer, WORD size)
{
    memset(ecb, 0, sizeof(*ecb));
    ecb->socketNumber = socket;
    ecb->fragmentCount = 1;
    ecb->fragmentDescriptor[0].address = buffer;
    ecb->fragmentDescriptor[0].size = size;
}

static void check_cancel(R5ECB FAR *ecb)
{
    if (ecb->inUseFlag || ecb->completionCode != 252)
        ++callback_errors;
}

void FAR __loadds __export OuterClose(R5ECB FAR *ecb);
void FAR __loadds __export InnerClose(R5ECB FAR *ecb);
void FAR __loadds __export DuringTerminate(R5ECB FAR *ecb);
#pragma aux OuterClose parm [es si]
#pragma aux InnerClose parm [es si]
#pragma aux DuringTerminate parm [es si]

void FAR __loadds __export OuterClose(R5ECB FAR *ecb)
{
    ++callback_a;
    check_cancel(ecb);
    close_socket(tested_context, socket_b);
}

void FAR __loadds __export InnerClose(R5ECB FAR *ecb)
{
    ++callback_b;
    check_cancel(ecb);
    init_ecb(&nested_ecb, socket_a, temp_buffer, sizeof(temp_buffer));
    listen_packet(tested_context, &nested_ecb);
    nested_busy = nested_ecb.inUseFlag;
    nested_code = nested_ecb.completionCode;
}

void FAR __loadds __export DuringTerminate(R5ECB FAR *ecb)
{
    ++callback_term;
    check_cancel(ecb);
    term_socket = 0;
    term_open_rc = open_socket(tested_context, &term_socket, 0);
    init_ecb(&term_ecb, socket_a, temp_buffer, sizeof(temp_buffer));
    listen_packet(tested_context, &term_ecb);
    term_post_busy = term_ecb.inUseFlag;
    term_post_code = term_ecb.completionCode;
}

static int wait_idle(R5ECB *ecb)
{
    DWORD start = GetTickCount();
    while (ecb->inUseFlag && GetTickCount() - start < 2000UL)
        yield_ipx();
    return !ecb->inUseFlag;
}

static int reopen(DWORD context, WORD expected)
{
    WORD assigned = expected;
    if (open_socket(context, &assigned, 0) || assigned != expected)
        return 0;
    close_socket(context, assigned);
    return 1;
}

static int exercise(FILE *log, HINSTANCE instance, DWORD control, WORD marker, WORD *correct)
{
    FARPROC outer, inner, on_term;
    R5ECB first, second, rx, tx;
    BYTE a[64], b[64], received[64], packet[48], address[10];
    WORD i, old_a, old_b, reopened_a, reopened_b, terminated, old_socket;

    outer = MakeProcInstance((FARPROC)OuterClose, instance);
    inner = MakeProcInstance((FARPROC)InnerClose, instance);
    on_term = MakeProcInstance((FARPROC)DuringTerminate, instance);
    if (!outer || !inner || !on_term)
        return 0;
    callback_a = callback_b = callback_term = callback_errors = 0;
    if (initialize(&tested_context, 8, 576))
        return 0;
    socket_a = socket_b = 0;
    if (open_socket(tested_context, &socket_a, 0) || open_socket(tested_context, &socket_b, 0))
        return 0;
    old_a = socket_a;
    old_b = socket_b;
    init_ecb(&first, socket_a, a, sizeof(a));
    init_ecb(&second, socket_b, b, sizeof(b));
    first.ESRAddress = (void FAR *)outer;
    second.ESRAddress = (void FAR *)inner;
    listen_packet(tested_context, &first);
    listen_packet(tested_context, &second);
    if (!first.inUseFlag || !second.inUseFlag)
        return 0;
    close_socket(tested_context, socket_a);
    if (nested_ecb.inUseFlag)
        cancel_event(tested_context, &nested_ecb);
    reopened_a = reopen(control, old_a);
    reopened_b = reopen(control, old_b);
    fprintf(log, "NESTED n=%u a=%u b=%u busy=%u cc=%u reopen=%u,%u errors=%u\n",
            marker, callback_a, callback_b, nested_busy, nested_code, reopened_a, reopened_b, callback_errors);
    fflush(log);
    if (!reopened_a || !reopened_b || first.inUseFlag || second.inUseFlag || nested_ecb.inUseFlag)
        return 0;
    if (nested_busy || nested_code != 254 || callback_a != 1 || callback_b != 1 || callback_errors)
        *correct = 0;

    socket_a = 0;
    if (open_socket(tested_context, &socket_a, 0))
        return 0;
    old_socket = socket_a;
    init_ecb(&first, socket_a, a, sizeof(a));
    first.ESRAddress = (void FAR *)on_term;
    listen_packet(tested_context, &first);
    if (!first.inUseFlag)
        return 0;
    terminated = terminate(tested_context);
    reopened_a = reopen(control, old_socket);
    reopened_b = term_open_rc ? 1 : reopen(control, term_socket);
    fprintf(log, "TERM n=%u rc=%u callback=%u open=%u posted=%u,%u reopen=%u,%u errors=%u\n",
            marker, terminated, callback_term, term_open_rc, term_post_busy, term_post_code,
            reopened_a, reopened_b, callback_errors);
    fflush(log);
    if (terminated || !reopened_a || !reopened_b || first.inUseFlag || term_ecb.inUseFlag)
        return 0;
    if (term_open_rc != 253 || term_post_busy || term_post_code != 254 || callback_term != 1 || callback_errors)
        *correct = 0;
    if (query(0) != 1 || query(1) || query(6) != 1 || query(8))
        return 0;

    socket_a = socket_b = 0;
    if (open_socket(control, &socket_a, 0) || open_socket(control, &socket_b, 0))
        return 0;
    get_address(control, address);
    memset(received, 0xa5, sizeof(received));
    memset(packet, 0, sizeof(packet));
    packet[0] = packet[1] = 255;
    memcpy(packet + 6, address, sizeof(address));
    memcpy(packet + 16, &socket_a, 2);
    for (i = 30; i < sizeof(packet); ++i)
        packet[i] = (BYTE)(i * 13U + marker);
    init_ecb(&rx, socket_a, received, sizeof(received));
    init_ecb(&tx, socket_b, packet, sizeof(packet));
    memcpy(tx.immediateAddress, address + 4, 6);
    listen_packet(control, &rx);
    send_packet(control, &tx);
    if (!wait_idle(&tx) || !wait_idle(&rx) || tx.completionCode || rx.completionCode ||
        memcmp(received + 30, packet + 30, sizeof(packet) - 30))
        return 0;
    for (i = sizeof(packet); i < sizeof(received); ++i)
        if (received[i] != 0xa5)
            return 0;
    close_socket(control, socket_a);
    close_socket(control, socket_b);
    fprintf(log, "RECOVER n=%u payload=18 guard=1 arenas=%u events=%u timers=%u\n",
            marker, query(0), query(1), query(6));
    fflush(log);
    FreeProcInstance(on_term);
    FreeProcInstance(inner);
    FreeProcInstance(outer);
    return query(0) == 1 && !query(1) && query(6) == 1;
}

int PASCAL WinMain(HINSTANCE instance, HINSTANCE previous, LPSTR command, int show)
{
    HINSTANCE dll;
    FILE *log = fopen("C:\\R7RECOV.LOG", "wx");
    DWORD control = 0;
    WORD cycle, correct = 1;
    DWORD start;
    MSG message;
    char provider[16];
    (void)previous;
    (void)command;
    (void)show;
    if (!log)
        return 1;
    GetPrivateProfileString("Recovery", "Provider", "IPX286.DLL", provider, sizeof(provider), "R7RECOV.INI");
    dll = LoadLibrary(provider);
    fprintf(log, "BEGIN provider=%s flags=%08lX\n", provider, GetWinFlags());
    if ((UINT)dll < 32 || GetWinFlags() != 0x13UL)
        goto failure;
    initialize = (R5INIT)GetProcAddress(dll, "IPXINITIALIZE");
    open_socket = (R5OPEN)GetProcAddress(dll, "IPXOPENSOCKET");
    close_socket = (R5CLOSE)GetProcAddress(dll, "IPXCLOSESOCKET");
    listen_packet = (R5POST)GetProcAddress(dll, "IPXLISTENFORPACKET");
    send_packet = (R5POST)GetProcAddress(dll, "IPXSENDPACKET");
    terminate = (R5TERM)GetProcAddress(dll, "IPX286SHUTDOWN");
    cancel_event = (R5CANCEL)GetProcAddress(dll, "IPXCANCELEVENT");
    get_address = (R5ADDRESS)GetProcAddress(dll, "IPXGETINTERNETWORKADDRESS");
    yield_ipx = (R5YIELD)GetProcAddress(dll, "IPXYIELD");
    query = (R5QUERY)GetProcAddress(dll, "R5QUERY");
    if (!initialize || !open_socket || !close_socket || !listen_packet || !send_packet ||
        !terminate || !cancel_event || !get_address || !yield_ipx || !query ||
        initialize(&control, 8, 576))
        goto failure;
    for (cycle = 0; cycle < 8; ++cycle)
        if (!exercise(log, instance, control, cycle, &correct))
            goto failure;
    if (terminate(control))
        goto failure;
    start = GetTickCount();
    while (query(11) && GetTickCount() - start < 5000UL) {
        while (PeekMessage(&message, NULL, 0, 0, PM_REMOVE)) {
            TranslateMessage(&message);
            DispatchMessage(&message);
        }
        Yield();
    }
    fprintf(log, "FINAL arenas=%u events=%u timers=%u abandoned=%u broker=%u broker_errors=%u guard=%u dpmi=%u\n",
            query(0), query(1), query(6), query(8), query(11), query(9), query(3), query(4));
    if (query(0) || query(1) || query(6) || query(8) || query(11) || query(9) || query(3) || query(4))
        goto failure;
    FreeLibrary(dll);
    fprintf(log, "R7RECOV_%s\n", correct ? "PASS" : "DISCREPANCY");
    fclose(log);
    ExitWindows(0L, 0);
    return correct ? 0 : 2;

failure:
    fprintf(log, "R7RECOV_HARNESS_FAILURE\n");
    fclose(log);
    return 1;
}
