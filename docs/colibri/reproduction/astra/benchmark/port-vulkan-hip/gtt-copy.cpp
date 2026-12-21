#include <hip/hip_runtime_api.h>
#include "cuda_chain.h"
#include "hip_lab_gtt.h"
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <vector>
extern "C" int coli_flash_gtt_promote(void *const *,const void *const *,const size_t *,int,unsigned *);
int main(int argc,char **argv) {
    if(argc!=2 || !cc_init(0)) return 1;
    const size_t sizes[3]={921600,921600,1228800}, stride=sizes[0]+sizes[1]+sizes[2];
    void *host=nullptr,*alias=nullptr,*arena=nullptr;
    auto backing=lab_gtt_alloc(argv[1],2*stride,&host,&alias);
    if(!backing || hipMalloc(&arena,stride)!=hipSuccess) return 2;
    std::vector<unsigned char> expected(2*stride), actual(stride);
    for(size_t i=0;i<expected.size();i++) expected[i]=(i*37+i/stride*111+i/17)&255;
    std::copy(expected.begin(),expected.end(),static_cast<unsigned char*>(host));
    if(!lab_gtt_publish(backing)) return 3;
    unsigned previous=0;
    for(int expert : {0,1,0}) {
        void *dst[3]; const void *src[3]; size_t offset=0;
        for(int i=0;i<3;i++){dst[i]=static_cast<char*>(arena)+offset;src[i]=static_cast<char*>(alias)+expert*stride+offset;offset+=sizes[i];}
        unsigned ticket=0;
        if(!coli_flash_gtt_promote(dst,src,sizes,3,&ticket) || ticket<=previous) return 4;
        if(hipDeviceSynchronize()!=hipSuccess || !cc_host_up_done(ticket)) return 5;
        if(hipMemcpy(actual.data(),arena,stride,hipMemcpyDeviceToHost)!=hipSuccess ||
           !std::equal(actual.begin(),actual.end(),expected.begin()+expert*stride)) return 6;
        previous=ticket;
    }
    std::printf("GTT A/B/A verified, three original segments, reused bytes=%zu per promotion, last ticket=%u\n",stride,previous);
    if(hipFree(arena)!=hipSuccess) return 7;
    lab_gtt_release(backing);
    return 0;
}
