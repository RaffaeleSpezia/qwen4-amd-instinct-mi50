/* Keep the first expert and its input fixed while changing its batch neighbour.
 * The CPU oracle dequantizes the original GGUF and accumulates in double. */
#include "backend_vulkan.h"
#include "ggml_quants.h"
#include <stdio.h>
#include <stdlib.h>
#include <math.h>

enum { D=2560, I=640, E=2 };
extern int lab_mv_float(int,const uint8_t*,int,int,const float*,float*);

static FILE *open_sample(const char *file, const char *mode) {
    char path[128];
    snprintf(path,sizeof(path),"/out/%s",file);
    FILE *f=fopen(path,mode);
    if (!f) {perror(path);exit(2);}
    return f;
}
static void save_row(const char *name,const float *row) {
    FILE *f=open_sample(name,"wbx");
    if (fwrite(row,sizeof(float),D,f)!=D || fclose(f)) exit(2);
}
int main(void) {
    if (!coli_vk_init("shaders/qmatmul.spv") || !coli_vk_xb_init(D,I,COLI_VK_ACT_SWIGLU,0,0,0)) return 3;
    float x[6][D],y[6][D],g[I],u[I],ref[D];
    FILE *in=open_sample("input.f32","rb");
    if (fread(x,sizeof(float),6*D,in)!=6*D || fclose(in)) return 2;
    ColiVkExpert *experts[E];
    ColiVkTensor *tensor[E][3]={{NULL}};
    const char *names[]={"gate","up","down"};
    FILE *weights[3];
    for (int p=0;p<3;p++) weights[p]=open_sample(names[p],"rb");
    for (int e=0;e<E;e++) {
        for (int p=0;p<3;p++) {
            int type=p==2?7:12,cols=p==2?I:D,rows=p==2?D:I;
            size_t bytes=(size_t)rows*gq_row_bytes(type,cols);
            uint8_t *raw=malloc(bytes);
            if (!raw || fread(raw,1,bytes,weights[p])!=bytes ||
                !coli_vk_tensor_ensure(&tensor[e][p],raw,NULL,100+type,cols,rows,0)) return 3;
            if (e==0) {
                if (p==2) for (int k=0;k<I;k++) g[k]=g[k]/(1.f+expf(-g[k]))*u[k];
                if (!lab_mv_float(type,raw,cols,rows,p==2?g:x[0],p==0?g:p==1?u:ref)) return 3;
            }
            free(raw);
        }
        experts[e]=coli_vk_xb_expert(tensor[e][0],tensor[e][1],tensor[e][2]);
        if (!experts[e]) return 3;
    }
    for (int p=0;p<3;p++) if (fgetc(weights[p])!=EOF || fclose(weights[p])) return 2;
    save_row("oracle.f32",ref);
    if (!coli_vk_xb_sub_reserve(6,2)) return 3;
    const float *inputs[6];
    float *outputs[6];
    for (int j=0;j<6;j++) {inputs[j]=x[j];outputs[j]=y[j];}
    for (int neighbor=4;neighbor<=5;neighbor++) {
        int rows[2]={1,neighbor};
        double ms=0;
        if (!coli_vk_xb_sub_issue(0,experts,rows,E,inputs,NULL) || !coli_vk_xb_sub_join(0,outputs,&ms)) return 3;
        save_row(neighbor==4 ? "compagno4.f32" : "compagno5.f32",y[0]);
        printf("neighbor_rows=%d gpu_ms=%.6f\n",neighbor,ms);
    }
    return 0;
}
