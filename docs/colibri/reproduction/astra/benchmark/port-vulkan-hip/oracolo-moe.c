#include "ggml_quants.h"
/* The engine's file decoder and activation quantizer, with a CPU double accumulator. */
int lab_mv(int type,const uint8_t *raw,int cols,int rows,const float *x,float *out) {
    int8_t w[2560],q[2560];float scale[160],minimum[160],dx[80];int32_t xs[160];
    if(cols>2560 || cols%32)return 0;
    gq_quant_act_ref(x,cols,q,dx,xs);
    size_t rb=gq_row_bytes(type,cols);
    for(int r=0;r<rows;r++){
        if(gq_unpack_row(type,raw+(size_t)r*rb,cols,w,scale,minimum))return 0;
        double acc=0;
        for(int h=0;h<cols/16;h++){
            int dot=0;
            for(int j=16*h;j<16*h+16;j++)dot+=(int)q[j]*w[j];
            acc+=(double)dx[h/2]*((double)scale[h]*dot-(double)minimum[h]*xs[h]);
        }
        out[r]=(float)acc;
    }
    return 1;
}
