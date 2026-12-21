/* Paired placement on the original Vulkan operators with the same exact routes and GGUF weights. */
#define main upstream_chain_suite_main
#include "test_vk_chain.c"
#undef main
#ifdef COLI_LAB_VERIFY_FETCH
extern int lab_flash_fetch_words(int,unsigned*,unsigned long long*);
#endif
extern int lab_mv(int,const uint8_t*,int,int,const float*,float*);
extern int lab_mv_float(int,const uint8_t*,int,int,const float*,float*);

#ifndef COLI_LAB_ROWS
#define COLI_LAB_ROWS 3
#endif
enum { SAMPLES=5, ROWS=COLI_LAB_ROWS, TOP=10, WIDTH=2560, INTER=640, LIMIT=30 };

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
    uint32_t table[2][LIMIT*COLI_VK_XB_ENTRY]={0};
    ColiVkExpert *owners[2][LIMIT]={0};
    FILE *files[3];const char *name[]={"gate","up","down"};
    for(int p=0;p<3;p++){
        char path[128];snprintf(path,sizeof path,"/samples/%s/%s",argv[3],name[p]);
        if(!(files[p]=fopen(path,"rb")))return 3;
    }
    int (*mv)(int,const uint8_t*,int,int,const float*,float*)=td==7?lab_mv_float:lab_mv;
    for(int e=0;e<n;e++){
        uint8_t *raw[3];
        ColiVkTensor *v[2][3]={{0}};
        for(int p=0;p<3;p++){
            int t=p==2?td:tg,cols=p==2?INTER:WIDTH,rows=p==2?WIDTH:INTER;
            size_t bytes=rows*gq_row_bytes(t,cols);
            raw[p]=malloc(bytes);
            if(!raw[p]||fread(raw[p],1,bytes,files[p])!=bytes)return 3;
            if(!(v[0][p]=upload_native(0,t,cols,rows,raw[p])))return 3;
            if(cold[e]&&!(v[1][p]=upload_native(1,t,cols,rows,raw[p])))return 3;
        }
        for(int a=0;a<2;a++){
            uint32_t *entry=table[a]+e*COLI_VK_XB_ENTRY;
            if(a&&!cold[e])memcpy(entry,table[0]+e*COLI_VK_XB_ENTRY,COLI_VK_XB_ENTRY*sizeof(uint32_t));
            else {
                owners[a][e]=coli_vk_xb_expert(v[a][0],v[a][1],v[a][2]);
                if(!owners[a][e]||!coli_vk_xb_expert_entry(owners[a][e],entry))return 3;
            }
            if(!entry[18]||entry[21]!=(uint32_t)(a&&cold[e]))return 3;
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
    VkcBuf *tb[2]={vkc_buf(sizeof table[0],VKC_DEV),vkc_buf(sizeof table[1],VKC_DEV)};
    VkcBuf *hb=vkc_buf(ROWS*TOP*(WIDTH+INTER)*4,VKC_DEV),*yb=vkc_buf(sizeof ref,VKC_DOWN);
    VkcMoe mp={ROWS,TOP,WIDTH,INTER,0,0.f,0.f,0.f,0,0,WIDTH,0,TOP,0,TOP,0,WIDTH,0,1,100+tg,100+td,n,0,0};
    if(!xb||!wb||!ib||!tb[0]||!tb[1]||!hb||!yb||!vkc_begin())return 4;
    if(!vkc_write(ib,0,ids,sizeof ids)||!vkc_write(tb[0],0,table[0],sizeof table[0])||!vkc_write(tb[1],0,table[1],sizeof table[1])||!vkc_submit(1))return 4;
#ifdef COLI_LAB_VERIFY_FETCH
    const char *selected=getenv("COLI_FLASH_DECODE_STAGE");
    int verify_stage=selected && ((!strcmp(selected,"q8") && td==8) || !strcmp(selected,"q8-q51") || !strcmp(selected,"q8-q51-gu-compact"));
#endif
    float baseline[ROWS*WIDTH];
    for(int round=-1;round<SAMPLES;round++)for(int pass=0;pass<2;pass++){
        int arm=round<0?pass:(round+pass)%2;
        int batch=round<0?1:8;
#ifdef COLI_LAB_PROFILE_FETCH
        if(round>=0)vkc_prof_begin_decode();
#endif
        double start=bnow();
        if(!vkc_begin())return 4;
        for(int k=0;k<batch;k++)if(!vkc_moe(xb,ib,wb,tb[arm],hb,yb,&mp))return 4;
        if(!vkc_submit(1))return 4;
        double us=(bnow()-start)*1e6/batch,delta=0,norm=0;
#ifdef COLI_LAB_PROFILE_FETCH
        if(round>=0){
            fprintf(stderr,"[LAB] round=%d cold=%d batch=%d\n",round,arm*4,batch);
            vkc_prof_print();
        }
#endif
        const float *got=vkc_ptr(yb);
        for(int i=0;i<ROWS*WIDTH;i++){
            if(!isfinite(got[i]))return 5;
            double dif=(double)got[i]-ref[i];delta+=dif*dif;norm+=(double)ref[i]*ref[i];
        }
        double l2=sqrt(delta/norm);
        if(round==-1&&arm==0)memcpy(baseline,got,sizeof baseline);
        int identical=!memcmp(baseline,got,sizeof baseline);
        printf("round=%d host=%d us=%.4f L2=%.9g identical=%d\n",round,arm*4,us,l2,identical);fflush(stdout);
#ifdef COLI_LAB_VERIFY_FETCH
        if(verify_stage && round==-1){
            unsigned parts;unsigned long long words;
            int gate_only=td==7 && getenv("COLI_LAB_VERIFY_GATE_ONLY")!=NULL;
            unsigned extra_down=gate_only && getenv("COLI_LAB_VERIFY_REPEATS") ? cold_reused : 0;
            unsigned expected_parts=arm*((gate_only?2u:3u)*cold_distinct+extra_down);
            size_t bytes=2*gq_row_bytes(tg,WIDTH)*INTER;
            if(!gate_only)bytes+=gq_row_bytes(td,INTER)*WIDTH;
            size_t payload=arm*(cold_distinct*bytes+extra_down*gq_row_bytes(td,INTER)*WIDTH);
            if(!lab_flash_fetch_words(ROWS*TOP,&parts,&words))return 6;
            printf("arm=%d copied_parts=%u payload=%llu expected=%zu\n",arm,parts,words*4,payload);
            if(parts!=expected_parts || words*4!=payload)return 6;
        }
#endif
        if(round==-1){
            char file[128];snprintf(file,sizeof file,"/out/%s-%d.f32",argv[3],arm*4);
            FILE *f=fopen(file,"wbx");if(!f||fwrite(got,sizeof baseline,1,f)!=1||fclose(f))return 5;
        }
        if(!identical||!isfinite(l2)||l2>=2e-5)return 5;
    }
#ifdef COLI_LAB_VERIFY_FETCH
    if(getenv("COLI_FLASH_REUSE_GU") && td==7){
        int elected[8],count=0,first=-1,second=-1;
        for(int i=0;i<8;i++)elected[i]=-1;
        for(int j=0;j<ROWS*TOP;j++){
            int e=ids[j],slot=e%8;
            if(!cold[e] || elected[slot]>=0)continue;
            elected[slot]=e;
            if(count==0)first=e;
            if(count==1)second=e;
            count++;
        }
        if(count<2 || count>=cold_distinct)return 7; // fixture exercises a collision
        // Cold weights change addresses for two previously cached expert IDs.
        // Compare both the changed and restored tables with their all-HBM twins.
        float expected[ROWS*WIDTH];
        for(int phase=0;phase<3;phase++){
            for(int arm=0;arm<2;arm++){
                if(phase){
                    uint32_t tmp[COLI_VK_XB_ENTRY];
                    uint32_t *a=table[arm]+first*COLI_VK_XB_ENTRY,*b=table[arm]+second*COLI_VK_XB_ENTRY;
                    memcpy(tmp,a,sizeof tmp);memcpy(a,b,sizeof tmp);memcpy(b,tmp,sizeof tmp);
                }
                if(!vkc_begin() || !vkc_write(tb[arm],0,table[arm],sizeof table[arm]) ||
                   !vkc_moe(xb,ib,wb,tb[arm],hb,yb,&mp) || !vkc_submit(1))return 7;
                const float *got=vkc_ptr(yb);
                if(!arm){
                    memcpy(expected,got,sizeof expected);
                    if((memcmp(expected,baseline,sizeof expected)==0)!=(phase!=1))return 7;
                }else{
                    unsigned parts;unsigned long long words;
                    size_t miss=cold_distinct-count+(phase?2:0);
                    if(memcmp(expected,got,sizeof expected) || !lab_flash_fetch_words(ROWS*TOP,&parts,&words))return 7;
                    printf("cache_phase=%d misses=%zu parts=%u payload=%llu identical=1\n",phase,miss,parts,words*4);
                    if(parts!=2*miss || words*4!=miss*(2*gq_row_bytes(tg,WIDTH)*INTER))return 7;
                }
            }
        }
    }
#endif
    VkcBuf *buffers[]={xb,wb,ib,tb[0],tb[1],hb,yb};
    for(unsigned i=0;i<sizeof buffers/sizeof *buffers;i++)vkc_free(buffers[i]);
    for(int a=0;a<2;a++)for(int e=0;e<n;e++)if(owners[a][e])coli_vk_xb_expert_free(owners[a][e]);
    vkc_shutdown();coli_vk_shutdown();return 0;
}
