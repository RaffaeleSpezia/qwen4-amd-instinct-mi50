#include <hip/hip_runtime.h>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <vector>
struct CcBuf {size_t bytes; void* h; float* d; void* lab_base; size_t lab_length;};
#include "hip_lab_pool.h"

int main() {
    CcBuf buffer{};
    buffer.bytes=8u*1024u*1024u;
    if (!lab_pool_pages(&buffer,true)) return 1;
    auto host=static_cast<uint32_t*>(buffer.h);
    const size_t count=buffer.bytes/sizeof(uint32_t);
    for(size_t i=0;i<count;i++) host[i]=0x1234abcdU^uint32_t(i);
    std::vector<uint32_t> result(count);
    if(hipMemcpy(result.data(),buffer.d,buffer.bytes,hipMemcpyDeviceToHost)!=hipSuccess) return 2;
    for(size_t i=0;i<count;i++) if(result[i]!=(0x1234abcdU^uint32_t(i))) return 3;
    if(hipMemset(buffer.d,0xa5,buffer.bytes)!=hipSuccess || hipDeviceSynchronize()!=hipSuccess) return 4;
    for(size_t i=0;i<count;i++) if(host[i]!=0xa5a5a5a5U) return 5;
    if(hipHostUnregister(buffer.h)!=hipSuccess || munmap(buffer.lab_base,buffer.lab_length)) return 6;
    std::printf("kv host-to-device and device-to-host visibility checked: %zu bytes each direction\n",buffer.bytes);
}
