#include "ggml_quants.h"
#include <stdlib.h>

/* Decode the original GGUF row, keep the input activation in floating point
 * and accumulate in double as in the independent Vulkan fixture. */
int lab_mv_float(int type,const uint8_t *raw,int cols,int rows,const float *x,float *out) {
    if(cols<=0 || cols>2560 || cols%32)return 0;
    float w[2560];
    size_t stride=gq_row_bytes(type,cols);
    for(int r=0;r<rows;r++) {
        if(gq_dequant_row(type,raw+(size_t)r*stride,w,cols))return 0;
        double acc=0;
        for(int i=0;i<cols;i++)acc+=(double)x[i]*w[i];
        out[r]=(float)acc;
    }
    return 1;
}
