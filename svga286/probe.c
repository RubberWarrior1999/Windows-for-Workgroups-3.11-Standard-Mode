#include <windows.h>
static HFILE logfd;
static BYTE pat[96*48*2];
static char line[200],drv[40];
static void log4(char *k,long a,long b,long c,long d){
 wsprintf(line,"%s %ld %ld %ld %ld\r\n",k,a,b,c,d);
 _lwrite(logfd,line,lstrlen(line));
}
#define white RGB(255,255,255)
#define black RGB(0,0,0)
static int check(HDC dc,int x,int y,COLORREF v){
 return GetPixel(dc,x,y)==v;
}
static void resources(int i){
 log4("FREE",i,GetFreeSystemResources(GFSR_USERRESOURCES),GetFreeSystemResources(GFSR_GDIRESOURCES),GetFreeSpace(0));
}
static void blits(HDC dc){
 int r,i,j,ok;
 HDC m=CreateCompatibleDC(dc);
 HBITMAP bmp=CreateCompatibleBitmap(dc,96,48),old;
 DWORD len,t;BITMAP b;
 if(!m||!bmp||!GetObject(bmp,sizeof(b),&b)){log4("ALLOCFAIL",0,0,0,0);goto done;}
 len=(DWORD)b.bmWidthBytes*b.bmHeight*b.bmPlanes;
 for(i=0;i<sizeof(pat);i++)pat[i]=i*37;
 log4("DDB",len,b.bmBitsPixel,b.bmPlanes,b.bmWidthBytes);
 if(len<=sizeof(pat)){
  for(r=0;r<4;r++){
   DWORD part=0;
   ok=0;t=GetTickCount();
   for(j=0;j<64;j++){
    if(SetBitmapBits(bmp,len,pat)!=len)break;
    old=SelectObject(m,bmp);
    if(!old)break;
    if(BitBlt(dc,8,8,96,48,m,0,0,SRCCOPY))ok++;
    SelectObject(m,old);
   }
   part=GetTickCount()-t;log4("UPLOAD",r,ok,64,part);
  }
 }
 old=SelectObject(m,bmp);
 if(old){
  int p=PatBlt(m,0,0,96,48,BLACKNESS)&&PatBlt(m,0,0,48,48,WHITENESS);
  int q=BitBlt(dc,12,70,96,48,m,0,0,SRCCOPY)&&check(dc,14,73,white)&&check(dc,90,73,black);
  int z=StretchBlt(dc,10,125,192,96,m,0,0,96,48,SRCCOPY)&&check(dc,12,127,white)&&check(dc,170,200,black);
  log4("BLIT",p,q,z,1);
  for(r=0;r<4;r++){
   ok=0;t=GetTickCount();
   for(j=0;j<128;j++)if(BitBlt(dc,12,70,96,48,m,0,0,SRCCOPY))ok++;
   log4("COPY",r,ok,128,GetTickCount()-t);
  }
  SelectObject(m,old);
 }
done:
 if(bmp)DeleteObject(bmp);
 if(m)DeleteDC(m);
}
static void other(HDC dc,int w,int h){
 int x,y,k,good=0,n=0,span,pitch,clip,scroll;
 DWORD j,sz;
 HGDIOBJ font;
 HCURSOR save;
 RECT rc;
 static struct {BITMAPINFOHEADER bi; RGBQUAD col[2];} dib;
 static BYTE px[32];
 SaveDC(dc);
 PatBlt(dc,0,0,w,h,BLACKNESS);
 IntersectClipRect(dc,30,30,80,80);PatBlt(dc,10,10,100,100,WHITENESS);
 RestoreDC(dc,-1);
 clip=check(dc,29,30,black)&&check(dc,30,30,white)&&check(dc,79,79,white)&&check(dc,80,80,black);
 SetRect(&rc,10,10,110,110);
 scroll=ScrollDC(dc,10,5,&rc,&rc,NULL,NULL)&&check(dc,85,70,white)&&check(dc,32,35,black);
 SetTextColor(dc,white);SetBkColor(dc,black);
 font=SelectObject(dc,GetStockObject(ANSI_FIXED_FONT));
 k=TextOut(dc,120,34,"SVGA286 ABC123",14);
 if(font)SelectObject(dc,font);
 for(y=34;y<54;y++)for(x=120;x<224;x+=3)if(check(dc,x,y,white))good++;
 log4("CLIP_SCROLL_TEXT_INK",clip,scroll,k,good);
 save=SetCursor(LoadCursor(NULL,IDC_WAIT));k=GetCursor()==LoadCursor(NULL,IDC_WAIT);
 SetCursor(save);log4("CURSOR",k,GetCursor()==save,0,0);
 dib.bi.biSize=sizeof(BITMAPINFOHEADER);dib.bi.biWidth=8;dib.bi.biHeight=8;
 dib.bi.biPlanes=1;dib.bi.biBitCount=1;dib.bi.biSizeImage=32;
 dib.col[1].rgbRed=dib.col[1].rgbGreen=dib.col[1].rgbBlue=255;
 for(x=0;x<8;x++)px[x*4]=0xf0;
 k=SetDIBitsToDevice(dc,120,80,8,8,0,0,0,8,px,(BITMAPINFO*)&dib,DIB_RGB_COLORS);
 log4("DIB",k,check(dc,121,81,white),check(dc,126,81,black),0);

 log4("DIBRGB",GetPixel(dc,121,81),GetPixel(dc,126,81),GetPixel(dc,120,80),GetPixel(dc,122,87));
 for(y=0;y<=400;y+=40){
  int bits=0,errs=0;
  PatBlt(dc,120,y,8,8,BLACKNESS);
  k=SetDIBitsToDevice(dc,120,y,8,8,0,0,0,8,px,(BITMAPINFO*)&dib,DIB_RGB_COLORS);
  for(x=0;x<8;x++){
   int z;
   if(check(dc,120+x,y+1,white))bits|=(1<<x);
   for(z=0;z<8;z++)if(!check(dc,120+x,y+z,x<4?white:black))errs++;
  }
  log4("DIBROW",y,k,bits,errs);
 }
 for(x=0;x<8;x++){
  PatBlt(dc,120+x,80,8,8,BLACKNESS);
  k=SetDIBitsToDevice(dc,120+x,80,8,8,0,0,0,8,px,(BITMAPINFO*)&dib,DIB_RGB_COLORS);
  log4("DIBCOL",x,k,GetPixel(dc,121+x,81),GetPixel(dc,126+x,81));
 }
 span=(GetDeviceCaps(dc,BITSPIXEL)+7)/8;
 pitch=GetDeviceCaps(dc,PLANES)>1?w/8:w*span;
 sz=(DWORD)h*pitch;good=0;
 for(j=65536L;j+32<sz;j+=65536L){
  int z;
  for(z=-8;z<8;z++){
   DWORD a=j+z*span;
   y=(int)(a/pitch);x=(int)(a%pitch)/span;
   if(GetDeviceCaps(dc,PLANES)>1)x*=8;
   SetPixel(dc,x,y,(z&1)?black:white);
  }
  for(z=-8;z<8;z++){
   DWORD a=j+z*span;
   y=(int)(a/pitch);x=(int)(a%pitch)/span;
   if(GetDeviceCaps(dc,PLANES)>1)x*=8;
   good+=check(dc,x,y,(z&1)?black:white);n++;
  }
 }
 log4("BOUNDARY",good,n,pitch,sz);
}
static void palettes(HDC dc){
 static struct {WORD ver,n;PALETTEENTRY col[2];} a,b;
 HPALETTE one,two,old;
 COLORREF c,d,e;
 if(!(GetDeviceCaps(dc,RASTERCAPS)&RC_PALETTE)){log4("TRUE_OR_FIXED",0,0,0,0);return;}
 a.ver=b.ver=0x300;a.n=b.n=2;
 a.col[1].peRed=208;a.col[1].peGreen=64;
 b.col[1].peBlue=208;b.col[1].peGreen=64;
 one=CreatePalette((LOGPALETTE*)&a);two=CreatePalette((LOGPALETTE*)&b);
 if(!one||!two){log4("PALFAIL",0,0,0,0);goto done;}
 old=SelectPalette(dc,one,FALSE);RealizePalette(dc);
 SetPixel(dc,8,8,PALETTEINDEX(1));c=GetPixel(dc,8,8);
 SelectPalette(dc,two,FALSE);RealizePalette(dc);
 SetPixel(dc,8,8,PALETTEINDEX(1));d=GetPixel(dc,8,8);
 SelectPalette(dc,one,FALSE);RealizePalette(dc);
 SetPixel(dc,8,8,PALETTEINDEX(1));e=GetPixel(dc,8,8);
 log4("PAL",c,d,e,c==e&&GetRValue(c)>150&&GetBValue(d)>150&&c!=d);
 if(old){SelectPalette(dc,old,TRUE);RealizePalette(dc);}
done:
 if(one)DeleteObject(one);
 if(two)DeleteObject(two);
}
/* 1/4/8 bpp. Alternating rows distinguished by a shifting white marker.
   Every sample reads the entire 8 by 36 target and two guard rows. */
static struct { BITMAPINFOHEADER bi; RGBQUAD table[256]; } ext;
static BYTE bytes4[8*36];
static void dibcase(HDC dc,int depth,int height,int top,int bottom,int id){
 int x,y,i,k,n,stride,errs=0,guard=0;
 int x0=200,y0=96;
 stride=(depth==8)?8:4;
 n=height-top-bottom;if(n<0)n=0;
 ext.bi.biSize=sizeof(BITMAPINFOHEADER);ext.bi.biWidth=8;ext.bi.biHeight=height;
 ext.bi.biPlanes=1;ext.bi.biBitCount=depth;ext.bi.biSizeImage=stride*height;
 ext.bi.biClrUsed=1<<depth;
 ext.table[1].rgbBlue=ext.table[1].rgbGreen=ext.table[1].rgbRed=255;
 for(i=0;i<sizeof(bytes4);i++)bytes4[i]=0;
 for(y=0;y<height;y++){
  x=y%8;i=(height-1-y)*stride;
  if(depth==1)bytes4[i]=128>>x;
  if(depth==4)bytes4[i+x/2]=(x&1)?1:16;
  if(depth==8)bytes4[i+x]=1;
 }
 PatBlt(dc,x0-1,y0-1,10,38,BLACKNESS);
 SaveDC(dc);
 IntersectClipRect(dc,x0,y0+top,x0+8,y0+height-bottom);
 k=SetDIBitsToDevice(dc,x0,y0,8,height,0,0,0,height,bytes4,(BITMAPINFO *)&ext,DIB_RGB_COLORS);
 RestoreDC(dc,-1);
 for(y=-1;y<=36;y++)for(x=-1;x<=8;x++){
  int outside=x<0||x>=8||y<top||y>=height-bottom;
  if(!check(dc,x0+x,y0+y,(!outside&&x==(y%8))?white:black)){
   if(outside)guard++;else errs++;
  }
 }
 log4("SCAN",id,depth,n,k);
 log4("PIX",id,height,errs,guard);
}
static void scancheck(HDC dc){
 int d,k,depth;
 for(d=0;d<3;d++){
  depth=d==0?1:d==1?4:8;
  for(k=0;k<6;k++)dibcase(dc,depth,1<<k,0,0,d*10+k);
  dibcase(dc,depth,17,3,4,d*10+6);
  dibcase(dc,depth,13,0,8,d*10+7);
  dibcase(dc,depth,8,8,0,d*10+8);
 }
}

int PASCAL WinMain(HINSTANCE h,HINSTANCE p,LPSTR args,int show){
 int i,w=GetSystemMetrics(SM_CXSCREEN),y=GetSystemMetrics(SM_CYSCREEN);
 HWND win;HDC dc;HBITMAP bm;
 logfd=_lcreat("C:\\VTEST.LOG",0);
 GetPrivateProfileString("boot","display.drv","?",drv,40,"SYSTEM.INI");
 log4(drv,GetWinFlags(),w,y,0);
 resources(0);
 win=CreateWindow("STATIC","",WS_POPUP|WS_VISIBLE|SS_BLACKRECT,0,0,w,y,NULL,NULL,h,NULL);
 if(!win)return 1;
 UpdateWindow(win);dc=GetDC(win);
 log4("CAPS",GetDeviceCaps(dc,PLANES),GetDeviceCaps(dc,BITSPIXEL),GetDeviceCaps(dc,NUMCOLORS),GetDeviceCaps(dc,RASTERCAPS));
 other(dc,w,y);
 scancheck(dc);
 palettes(dc);
 blits(dc);
 for(i=0;i<64;i++){
  HDC m=CreateCompatibleDC(dc);
  bm=CreateCompatibleBitmap(dc,48,32);
  if(bm)DeleteObject(bm);
  if(m)DeleteDC(m);
  if(!m||!bm)break;
  if(i%16==15)resources(i+1);
 }
 ReleaseDC(win,dc);DestroyWindow(win);resources(65);
 log4("FIN",i,0,0,0);_lclose(logfd);
 return 0;
}
