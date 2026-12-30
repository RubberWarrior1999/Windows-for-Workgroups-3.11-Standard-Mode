/* Private IPX-only 286 candidate. This is not a Novell binary. */
#ifndef IPX286_PRIVATE_H
#define IPX286_PRIVATE_H
#include <windows.h>
#pragma pack(push,1)
typedef struct {void FAR *address;WORD size;} R5FRAG;
typedef struct R5ECB {void FAR *linkAddress;void FAR *ESRAddress;volatile BYTE inUseFlag,completionCode;WORD socketNumber;BYTE workspace[16],immediateAddress[6];WORD fragmentCount;R5FRAG fragmentDescriptor[5];} R5ECB;
#pragma pack(pop)
typedef int (FAR PASCAL *R5INIT)(DWORD FAR *,WORD,WORD);
typedef int (FAR PASCAL *R5OPEN)(DWORD,WORD FAR *,BYTE);
typedef void (FAR PASCAL *R5CLOSE)(DWORD,WORD);
typedef void (FAR PASCAL *R5POST)(DWORD,R5ECB FAR *);
typedef int (FAR PASCAL *R5CANCEL)(DWORD,R5ECB FAR *);
typedef void (FAR PASCAL *R5ADDRESS)(DWORD,BYTE FAR *);
typedef void (FAR PASCAL *R5YIELD)(void);
typedef int (FAR PASCAL *R5TERM)(DWORD);
typedef WORD (FAR PASCAL *R5QUERY)(WORD);
typedef WORD (FAR PASCAL *IXVERSION)(void);
typedef int (FAR PASCAL *IXTARGET)(DWORD,BYTE FAR*,BYTE FAR*,WORD FAR*);
typedef WORD (FAR PASCAL *IXLIMIT)(void);
typedef R5ECB IX286_ECB;
typedef R5FRAG IX286_FRAGMENT;
#define IX286_ABI 0x0100
#define IX286_LIMIT 576
#define IX286_CAPACITY 0xfd
#define IX286_INVALID 0xfe
#endif
