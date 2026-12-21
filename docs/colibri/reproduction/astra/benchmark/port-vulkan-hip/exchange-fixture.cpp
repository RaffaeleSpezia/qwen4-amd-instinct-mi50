#include <hip/hip_runtime_api.h>
#include "cuda_chain.h"
#include "hip_lab_gtt.h"
#include <algorithm>
#include <cstdio>
#include <vector>
extern "C" int coli_flash_gtt_promote(void *const *,const void *const *,const size_t *,int,unsigned *);
static bool equal_device(const char *p,const std::vector<unsigned char>& expected) {
    std::vector<unsigned char> got(expected.size());
    return hipMemcpy(got.data(),p,got.size(),hipMemcpyDeviceToHost)==hipSuccess && got==expected;
}
int main(int argc,char **argv) {
    if(argc!=2 || !cc_init(0)) return 1;
    const size_t widths[][2]={{921600,1228800},{921600,1740800},{1126400,1740800}};
    for(const auto &pair:widths) {
        size_t gb=pair[0],db=pair[1],size=2*gb+db;
        std::vector<unsigned char> a(size),b(size);
        for(size_t i=0;i<size;i++){a[i]=(i*37+i/17)&255;b[i]=a[i]^0xbd;}
        void *cpu=nullptr,*mapped=nullptr,*gpu=nullptr;
        auto backing=lab_gtt_alloc(argv[1],2*size,&cpu,&mapped);
        if(!backing || hipMalloc(&gpu,2*size)!=hipSuccess)return 2;
        std::copy(b.begin(),b.end(),static_cast<unsigned char*>(cpu));
        if(!lab_gtt_publish(backing) || hipMemcpy(gpu,a.data(),size,hipMemcpyHostToDevice)!=hipSuccess) return 3;
        char *g=static_cast<char*>(gpu),*h=static_cast<char*>(mapped),*g_free=g+size,*h_free=h+size;
        unsigned last=0;
        for(int iter=0;iter<3;iter++){
            const size_t offsets[3]={0,gb,2*gb};
            size_t bytes[6]={gb,gb,db,gb,gb,db}; void *to[6]; const void *from[6];
            for(int i=0;i<3;i++){from[i]=h+offsets[i];to[i]=g_free+offsets[i];from[i+3]=g+offsets[i];to[i+3]=h_free+offsets[i];}
            unsigned ticket=0;
            if(!coli_flash_gtt_promote(to,from,bytes,6,&ticket) || ticket<=last)return 4;
            if(!equal_device(g,a) || !equal_device(h,b))return 5;
            if(hipDeviceSynchronize()!=hipSuccess || !cc_host_up_done(ticket))return 6;
            if(!equal_device(g_free,b) || !equal_device(h_free,a))return 7;
            std::swap(g,g_free);std::swap(h,h_free);a.swap(b);last=ticket;
        }
        std::printf("exchange stride=%zu turns=3 full_source_and_destination_checks=12 copied_each_direction=%zu\n",size,3*size);
        if(hipFree(gpu)!=hipSuccess)return 8;
        lab_gtt_release(backing);
    }
    return 0;
}
