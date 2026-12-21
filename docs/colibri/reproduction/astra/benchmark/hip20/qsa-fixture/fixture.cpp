#include <hip/hip_runtime.h>
#include "cuda_chain.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#define H(x) do {hipError_t err=(x);if(err!=hipSuccess){std::fprintf(stderr,"%s: %s\n",#x,hipGetErrorString(err));std::exit(2);}}while(0)
#define COLI_PDL_WAIT()
#include "control.cuh"
#include "qsa-gfx906.cuh"
static float value(unsigned x) {
    x=(x^(x>>16))*0x7feb352du;x=(x^(x>>15))*0x846ca68bu;x^=x>>16;
    return (static_cast<int>(x%2001)-1000)/997.f;
}
static void candidate(int mode, const float* q, const float* k, float* s, CcQsa p) {
    const int blocks=(p.pos_base+p.S)/p.R, n=mode?16:128;
    const dim3 grid((std::max(blocks,1)+n-1)/n,p.S);
    if(mode)hipLaunchKernelGGL(qsa_score_gfx906,grid,dim3(64),0,0,q,k,s,p);
    else hipLaunchKernelGGL(cc_qsa_score_k,grid,dim3(128),0,0,q,k,s,p);
    H(hipGetLastError());
}
int main() {
    hipDeviceProp_t prop{};H(hipGetDeviceProperties(&prop,0));
    if(std::strncmp(prop.gcnArchName,"gfx906",6))return 3;
    constexpr int max_blocks=17000, dims=128, heads=4, max_rows=4;
    constexpr int qoff=3, koff=7, pitch=heads*dims+13;
    const size_t kn=max_blocks*dims+koff, qn=max_rows*pitch+qoff, sn=max_rows*2*max_blocks;
    float *hostk,*k,*q,*out[2];H(hipHostMalloc(&hostk,kn*sizeof(float),hipHostMallocMapped));
    H(hipHostGetDevicePointer(reinterpret_cast<void**>(&k),hostk,0));
    for(size_t i=0;i<kn;i++)hostk[i]=value(i+17);
    std::vector<float> hq(qn);for(size_t i=0;i<qn;i++)hq[i]=value(i);
    H(hipMalloc(&q,qn*4));H(hipMemcpy(q,hq.data(),qn*4,hipMemcpyHostToDevice));
    for(auto &o:out)H(hipMalloc(&o,sn*4));
    hipEvent_t begin,end;H(hipEventCreate(&begin));H(hipEventCreate(&end));
    int pos[]={2046,2051,3857,3857,65536}, rows[]={1,4,1,3,4};
    for(size_t t=0;t<sizeof(pos)/sizeof(*pos);t++){
        CcQsa p{};p.mode=1;p.ID=dims;p.IQ=heads;p.R=4;p.S=rows[t];p.pos_base=pos[t];p.budget=2048;
        p.q_row=pitch;p.q_off=qoff;p.pk_off=koff;p.nbmax=max_blocks;
        for(int m=0;m<2;m++){H(hipMemset(out[m],0x25,sn*4));candidate(m,q,k,out[m],p);}
        std::vector<float> x(sn),y(sn);
        H(hipMemcpy(x.data(),out[0],sn*4,hipMemcpyDeviceToHost));H(hipMemcpy(y.data(),out[1],sn*4,hipMemcpyDeviceToHost));
        if(std::memcmp(x.data(),y.data(),sn*4)){std::fprintf(stderr,"mismatch pos=%d rows=%d\n",p.pos_base,p.S);return 1;}
        unsigned changed=0,expected=0;float sentinel;std::memset(&sentinel,0x25,4);
        for(size_t i=0;i<sn;i++)changed+=(x[i]!=sentinel);
        for(int r=0;r<p.S;r++){int blocks=(p.pos_base+r+1)/p.R;if(blocks>p.budget/p.R)expected+=blocks;}
        if(changed!=expected)return 5;
        std::printf("pos=%d rows=%d bit_exact=1 scores=%u\n",p.pos_base,p.S,changed);
        if(t<2)continue;
        for(int trial=0;trial<6;trial++){
            for(int z=0;z<2;z++){
                const int m=(z+trial)%2;
                H(hipEventRecord(begin));for(int i=0;i<5;i++)candidate(m,q,k,out[m],p);
                H(hipEventRecord(end));H(hipEventSynchronize(end));float ms;H(hipEventElapsedTime(&ms,begin,end));
                std::printf("pos=%d rows=%d trial=%d variant=%d us=%.3f\n",p.pos_base,p.S,trial,m,ms*200.f);
            }
        }
    }
    H(hipEventDestroy(begin));H(hipEventDestroy(end));for(auto o:out)H(hipFree(o));H(hipFree(q));H(hipHostFree(hostk));
}
