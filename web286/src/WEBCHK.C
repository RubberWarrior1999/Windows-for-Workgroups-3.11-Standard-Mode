/* DOS file comparison for the optional WEB286 disk. */
#include <stdio.h>
#include <string.h>
static unsigned char a[1024],b[1024];
static int equal(const char *name){
 char file[50];
 FILE *src,*dst;
 unsigned x,y;
 int ok=0;
 strcpy(file,"A:\\");strcat(file,name);
 src=fopen(file,"rb");
 if(!src)return 0;
 strcpy(file,"C:\\WS286\\");strcat(file,name);
 dst=fopen(file,"rb");
 if(dst){
  for(;;){
   x=fread(a,1,sizeof(a),src);
   y=fread(b,1,sizeof(b),dst);
   if(x!=y||memcmp(a,b,x))break;
   if(!x){
    ok=feof(src)&&feof(dst)&&!ferror(src)&&!ferror(dst)&&ftell(src)>0;
    break;
   }
  }
  fclose(dst);
 }
 fclose(src);
 if(!ok)printf("No coincide %s\n",name);
 return ok;
}
int main(void){
 if(!equal("WS286.DLL")||!equal("WEBVIEW.EXE")||!equal("WEB.BAT"))return 1;
 puts("WEB286_INSTALLED");
 return 0;
}
