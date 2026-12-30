/* Only an absolute 8.3 path in the directory of the selected module.
   WinExec must not resolve the helper from another working directory. */
static int sibling(HINSTANCE mod, char *path, const char *leaf) {
    UINT n,i;
    if(!mod)return 0;
    n=GetModuleFileName(mod,path,128);
    if(n<4 || n>=127 || path[1]!=':' || path[2]!='\\')return 0;
    path[n]=0;
    for(i=0;i<n;++i)if((BYTE)path[i]<=32 || path[i]=='"')return 0;
    while(n && path[n-1]!='\\')--n;
    if(n<3 || n+strlen(leaf)>=127)return 0;
    strcpy(path+n,leaf);
    return 1;
}
