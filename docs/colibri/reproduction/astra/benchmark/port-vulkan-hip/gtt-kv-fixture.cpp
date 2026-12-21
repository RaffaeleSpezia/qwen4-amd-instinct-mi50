#include <hip/hip_runtime_api.h>
#include "cuda_chain.h"
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <vector>

static long long counter(const std::filesystem::path &path) {
    long long value=-1;
    std::ifstream input(path);
    input >> value;
    return value;
}

int main(int argc,char **argv) {
    if(argc!=2 || setenv("COLI_LAB_POOL_GTT",argv[1],1)!=0 || !cc_init(0)) return 1;
    auto sys=std::filesystem::path("/sys/class/drm")/std::filesystem::path(argv[1]).filename()/"device";
    const size_t bytes=33554944;
    // Initialize HIP's copy and memset paths before sampling device-wide heap counters.
    void *warm=nullptr;
    unsigned word=7,back=0;
    if(hipMalloc(&warm,4096)!=hipSuccess || hipMemcpy(warm,&word,4,hipMemcpyHostToDevice)!=hipSuccess ||
       hipMemcpy(&back,warm,4,hipMemcpyDeviceToHost)!=hipSuccess || back!=word ||
       hipMemset(warm,0,4096)!=hipSuccess || hipDeviceSynchronize()!=hipSuccess || hipFree(warm)!=hipSuccess) return 9;
    const auto before_gtt=counter(sys/"mem_info_gtt_used"), before_hbm=counter(sys/"mem_info_vram_used");
    CcBuf *buffer=cc_buf(bytes,CC_LAB_HOST_KV_GTT);
    if(!buffer || !cc_dev_addr(buffer) || cc_ptr(buffer)) return 2;
    std::vector<uint32_t> actual(bytes/4), expected(bytes/4);
    if(!cc_read(buffer,0,actual.data(),bytes) || actual!=expected) return 3;
    for(size_t i=0;i<expected.size();i++) expected[i]=uint32_t(i)^0xcedebabeU;
    if(!cc_write(buffer,0,expected.data(),bytes) || !cc_finish()) return 4;
    if(!cc_read(buffer,0,actual.data(),bytes) || actual!=expected) return 5;
    const uint32_t zero=0;
    if(hipMemsetAsync(const_cast<uint32_t*>(static_cast<const uint32_t*>(cc_dev_addr(buffer)))+expected.size()-1,0,4)!=hipSuccess || hipDeviceSynchronize()!=hipSuccess) return 6;
    expected.back()=zero;
    if(!cc_read(buffer,0,actual.data(),bytes) || actual!=expected) return 7;
    const auto gtt=counter(sys/"mem_info_gtt_used")-before_gtt, hbm=counter(sys/"mem_info_vram_used")-before_hbm;
    std::fprintf(stderr,"Heap samples GTT before=%lld after=%lld, HBM before=%lld after=%lld\n",before_gtt,before_gtt+gtt,before_hbm,before_hbm+hbm);
    if(before_gtt<0 || before_hbm<0 || gtt<(long long)bytes || hbm>(long long)bytes/4) return 8;
    std::printf("Checked zero initialization, CPU/GPU alias IO, full span and final word: %zu bytes, delta GTT=%lld HBM=%lld\n",bytes,gtt,hbm);
    cc_free(buffer);cc_shutdown();
}

