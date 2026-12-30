/* O020 · derivato da ricette/costo-miss-vulkan.c. Tre collocazioni (tutto HBM, 4 esperti reali in RAM, tutti in RAM) x due bracci
 * (0 originale, 1 gate/up dei residenti accanto alla copia: lab_stage_split). Stesse rotte, pesi, uscite; parete per MoE. */
#define main upstream_chain_suite_main
#include "test_vk_chain.c"
#undef main
#ifdef COLI_LAB_VERIFY_FETCH
extern int lab_flash_fetch_words(int,unsigned*,unsigned long long*);
#endif
extern int lab_mv(int,const uint8_t*,int,int,const float*,float*);
extern int lab_mv_float(int,const uint8_t*,int,int,const float*,float*);
extern int lab_stage_split;

#ifndef COLI_LAB_ROWS
#define COLI_LAB_ROWS 3
#endif
enum { SAMPLES=12, ROWS=COLI_LAB_ROWS, TOP=10, WIDTH=2560, INTER=640, LIMIT=30 };

static ColiVkTensor *upload_native(int host, int type, int cols, int rows, const uint8_t *raw) {
    ColiVkTensor *t=NULL;
    if(!host) return coli_vk_tensor_ensure(&t,raw,NULL,100+type,cols,rows,0) ? t : NULL;
    uint8_t *dst;
    size_t stride,rb=gq_row_bytes(type,cols);
    float *scales;
    if(!coli_vk_tier_tensor_pad(2,&t,100+type,cols,rows,0,0,0,&dst,&stride,&scales))return NULL;
    for(int r=0;r<rows;r++) memcpy(dst+r*stride,raw+r*rb,rb);
    return coli_vk_tensor_commit(&t,1) ? t : NULL;
}

int main(int argc,char **argv){
    if(argc!=4)return 2;
    const int tg=atoi(argv[1]),td=atoi(argv[2]);
    int ids[ROWS*TOP],n,cold[LIMIT],cold_slots=0;
    FILE *routes=fopen("/samples/rotte.txt","r");
    if(!routes||fscanf(routes,"%d",&n)!=1||n<10||n>LIMIT)return 2;
    for(int e=0;e<n;e++)if(fscanf(routes,"%d",cold+e)!=1)return 2;
    for(int j=0;j<ROWS*TOP;j++){
        if(fscanf(routes,"%d",ids+j)!=1||ids[j]<0||ids[j]>=n)return 2;
        cold_slots+=cold[ids[j]];
    }
    fclose(routes);
    int frequency[LIMIT]={0},cold_distinct=0,cold_reused=0;
    for(int j=0;j<ROWS*TOP;j++)frequency[ids[j]]++;
    for(int e=0;e<n;e++)if(cold[e] && frequency[e]){
        cold_distinct++;
        if(frequency[e]>1)cold_reused++;
    }
    if(cold_distinct!=4 || (ROWS==3 && cold_slots!=4) || (ROWS==4 && !cold_reused))return 2;
    if(!coli_vk_init("shaders/qmatmul.spv")||!vkc_init()||!coli_vk_xb_init(WIDTH,INTER,COLI_VK_ACT_SWIGLU,0,0,0))return 2;
    float x[ROWS*WIDTH],weights[ROWS*TOP],ref[ROWS*WIDTH]={0};
    for(int s=0;s<ROWS;s++)for(int j=0;j<WIDTH;j++)x[s*WIDTH+j]=sinf((j+7*s)*0.073f)*0.3f;
    for(int j=0;j<ROWS*TOP;j++)weights[j]=(j%TOP+1)/55.f;
    static uint32_t table[3][LIMIT*COLI_VK_XB_ENTRY];
    ColiVkExpert *owners[3][LIMIT]={0};
    FILE *files[3];const char *name[]={"gate","up","down"};
    for(int p=0;p<3;p++){
        char path[128];snprintf(path,sizeof path,"/samples/%s/%s",argv[3],name[p]);
        if(!(files[p]=fopen(path,"rb")))return 3;
    }
    int (*mv)(int,const uint8_t*,int,int,const float*,float*)=td==7?lab_mv_float:lab_mv;
    for(int e=0;e<n;e++){
        uint8_t *raw[3];
        ColiVkTensor *v[2][3]={{0}};   /* [0] HBM, [1] pool RAM */
        for(int p=0;p<3;p++){
            int t=p==2?td:tg,cols=p==2?INTER:WIDTH,rows=p==2?WIDTH:INTER;
            size_t bytes=rows*gq_row_bytes(t,cols);
            raw[p]=malloc(bytes);
            if(!raw[p]||fread(raw[p],1,bytes,files[p])!=bytes)return 3;
            if(!(v[0][p]=upload_native(0,t,cols,rows,raw[p])))return 3;
            if(!(v[1][p]=upload_native(1,t,cols,rows,raw[p])))return 3;   /* copia nel pool RAM per ogni esperto (collocazione 2) */
        }
        for(int a0=0;a0<3;a0++){ int a=a0==0?0:a0==1?2:1;   /* 0 tutto HBM, 1 freddi reali in RAM, 2 tutti in RAM */
            uint32_t *entry=table[a]+e*COLI_VK_XB_ENTRY; int ram=a==2||(a==1&&cold[e]);
            if(a==1&&!cold[e])memcpy(entry,table[0]+e*COLI_VK_XB_ENTRY,COLI_VK_XB_ENTRY*sizeof(uint32_t));
            else if(a==1)memcpy(entry,table[2]+e*COLI_VK_XB_ENTRY,COLI_VK_XB_ENTRY*sizeof(uint32_t));
            else {
                owners[a][e]=coli_vk_xb_expert(v[a?1:0][0],v[a?1:0][1],v[a?1:0][2]);
                if(!owners[a][e]||!coli_vk_xb_expert_entry(owners[a][e],entry))return 3;
            }
            if(!entry[18]||entry[21]!=(uint32_t)ram)return 3;
        }
        for(int j=0;j<ROWS*TOP;j++)if(ids[j]==e){
            int s=j/TOP;float g[INTER],u[INTER],d[WIDTH];
            if(!mv(tg,raw[0],WIDTH,INTER,x+s*WIDTH,g)||!mv(tg,raw[1],WIDTH,INTER,x+s*WIDTH,u))return 4;
            for(int i=0;i<INTER;i++)g[i]=(float)((double)g[i]/(1.+exp(-(double)g[i]))*u[i]);
            if(!mv(td,raw[2],INTER,WIDTH,g,d))return 4;
            for(int i=0;i<WIDTH;i++)ref[s*WIDTH+i]+=weights[j]*d[i];
        }
        for(int p=0;p<3;p++)free(raw[p]);
    }
    for(int p=0;p<3;p++){if(fgetc(files[p])!=EOF)return 3;fclose(files[p]);}
    VkcBuf *xb=up(x,ROWS*WIDTH),*wb=up(weights,ROWS*TOP),*ib=vkc_buf(sizeof ids,VKC_DEV);
    VkcBuf *tb[3]={vkc_buf(sizeof table[0],VKC_DEV),vkc_buf(sizeof table[1],VKC_DEV),vkc_buf(sizeof table[2],VKC_DEV)};
    VkcBuf *hb=vkc_buf(ROWS*TOP*(WIDTH+INTER)*4,VKC_DEV),*hr=vkc_buf(ROWS*TOP*(WIDTH+INTER)*4,VKC_DOWN),*yb=vkc_buf(sizeof ref,VKC_DOWN);
    VkcMoe mp={ROWS,TOP,WIDTH,INTER,0,0.f,0.f,0.f,0,0,WIDTH,0,TOP,0,TOP,0,WIDTH,0,1,100+tg,100+td,n,0,0};
    if(!xb||!wb||!ib||!tb[0]||!tb[1]||!tb[2]||!hb||!hr||!yb||!vkc_begin())return 4;
    if(!vkc_write(ib,0,ids,sizeof ids))return 4;
    for(int a=0;a<3;a++)if(!vkc_write(tb[a],0,table[a],sizeof table[a]))return 4;
    if(!vkc_submit(1))return 4;
    const int ram_slots[3]={0,cold_slots,ROWS*TOP}, ram_distinct[3]={0,cold_distinct,0};
    int all_distinct=0; for(int e=0;e<n;e++)all_distinct+=frequency[e]>0;
    static float control[ROWS*WIDTH], hid_ctrl[3][ROWS*TOP*(WIDTH+INTER)];
    int have_control=0;
    /* giro -1: riscaldamento di ogni (collocazione, braccio) con verifiche di byte, uscite e righe intermedie; poi SAMPLES giri alternati */
    for(int round=-1;round<SAMPLES;round++)for(int pl=0;pl<3;pl++)for(int pass=0;pass<2;pass++){
        int arm=round<0?pass:(round+pass+pl)%2, batch=round<0?1:8;
        lab_stage_split=arm;
        double start=bnow();
        if(!vkc_begin())return 4;
        for(int k=0;k<batch;k++)if(!vkc_moe(xb,ib,wb,tb[pl],hb,yb,&mp))return 4;
        if(!vkc_submit(1))return 4;
        double us_end=bnow();
        if(round<0 && (!vkc_begin()||!vkc_copy(hr,0,hb,0,ROWS*TOP*(WIDTH+INTER))||!vkc_submit(1)))return 4;   /* rilettura fuori dal tempo */
        double us=(us_end-start)*1e6/batch,delta=0,norm=0;
        const float *got=vkc_ptr(yb);
        for(int i=0;i<ROWS*WIDTH;i++){ if(!isfinite(got[i]))return 5; double dif=(double)got[i]-ref[i];delta+=dif*dif;norm+=(double)ref[i]*ref[i]; }
        double l2=sqrt(delta/norm);
        if(!have_control){memcpy(control,got,sizeof control);have_control=1;}
        int identical=!memcmp(control,got,sizeof control);
        /* righe intermedie (gate/up e down di ogni coppia) uguali al controllo della stessa collocazione */
        const float *h=vkc_ptr(hr); int hid_same=1;
        if(round<0){ if(arm==0)memcpy(hid_ctrl[pl],h,sizeof hid_ctrl[pl]); else hid_same=!memcmp(hid_ctrl[pl],h,sizeof hid_ctrl[pl]); }
        printf("round=%d place=%d ram_slots=%d arm=%d us=%.4f L2=%.9g identical=%d hid_identical=%d\n",round,pl,ram_slots[pl],arm,us,l2,identical,hid_same);fflush(stdout);
#ifdef COLI_LAB_VERIFY_FETCH
        if(round==-1){
            unsigned parts;unsigned long long words; size_t bytes=2*gq_row_bytes(tg,WIDTH)*INTER;
            int dist=pl==2?all_distinct:ram_distinct[pl];
            if(!lab_flash_fetch_words(ROWS*TOP,&parts,&words))return 6;
            printf("place=%d arm=%d copied_parts=%u payload=%llu expected=%zu\n",pl,arm,parts,words*4,(size_t)dist*bytes);
            if(parts!=2u*dist || words*4!=(unsigned long long)dist*bytes)return 6;
            char file[128];snprintf(file,sizeof file,"/out/%s-p%d-arm%d.f32",argv[3],pl,arm);
            FILE *f=fopen(file,"wbx");if(!f||fwrite(got,sizeof control,1,f)!=1||fclose(f))return 5;
        }
#endif
        if(!identical||!hid_same||!isfinite(l2)||l2>=2e-5)return 5;
    }
    VkcBuf *buffers[]={xb,wb,ib,tb[0],tb[1],tb[2],hb,hr,yb};
    for(unsigned i=0;i<sizeof buffers/sizeof *buffers;i++)vkc_free(buffers[i]);
    for(int a=0;a<3;a++)for(int e=0;e<n;e++)if(owners[a][e])coli_vk_xb_expert_free(owners[a][e]);
    vkc_shutdown();coli_vk_shutdown();return 0;
}
