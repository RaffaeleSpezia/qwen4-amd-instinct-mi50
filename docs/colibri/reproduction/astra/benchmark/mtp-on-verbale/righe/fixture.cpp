#include <hip/hip_runtime_api.h>
#include "backend_cuda.h"
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>

extern "C" int coli_cuda_tensor_gemm_async(ColiCudaTensor*, float*, const float*, int, void*);
extern "C" int coli_cuda_tensor_gemv_rows_async(ColiCudaTensor*, const int*, float*, const float*, int, void*);
static void checked(hipError_t e) {
    if (e != hipSuccess) { std::fprintf(stderr, "%s\n", hipGetErrorString(e)); std::exit(2); }
}
int main() {
    // Synthetic Q8_0 LM projection, same width as the model, with the original 32-value block layout.
    constexpr int I=2560, O=79, B=32;
    std::vector<uint8_t> weights(O*(I/B)*34);
    std::vector<float> x(I), all(O);
    for (int i=0; i<I; ++i) x[i]=std::sin(float(i+1)*0.0731f)+0.1559f;
    std::vector<double> reference(O);
    for (int row=0;row<O;++row) for(int col=0;col<I;col+=B) {
        uint8_t* block=weights.data()+(row*(I/B)+col/B)*34;
        block[0]=0; block[1]=0x24; // IEEE FP16 scale 1/64.
        for(int k=0;k<B;++k) {
            int value=(row*37+(col+k)*11+(col/B)*row)%255-127;
            block[k+2]=static_cast<uint8_t>(value);
            reference[row]+=static_cast<double>(x[col+k])*value/64.;
        }
    }
    const std::vector<int> ids={78,0,45,2,45,-1,79,63,12,1,77};
    std::vector<float> selected(ids.size());
    const int device=0;
    if(!coli_cuda_init(&device,1)) return 3;
    ColiCudaTensor* matrix=nullptr;
    if(!coli_cuda_tensor_upload(&matrix,weights.data(),nullptr,108,I,O,0)) return 4;
    float *dx,*dfull,*dselected; int *dids;
    checked(hipMalloc((void**)&dx,I*4)); checked(hipMalloc((void**)&dfull,O*4));
    checked(hipMalloc((void**)&dselected,ids.size()*4)); checked(hipMalloc((void**)&dids,ids.size()*4));
    checked(hipMemcpy(dx,x.data(),I*4,hipMemcpyHostToDevice)); checked(hipMemcpy(dids,ids.data(),ids.size()*4,hipMemcpyHostToDevice));
    if(!coli_cuda_tensor_gemm_async(matrix,dfull,dx,1,nullptr)) return 5;
    if(!coli_cuda_tensor_gemv_rows_async(matrix,dids,dselected,dx,(int)ids.size(),nullptr)) return 6;
    checked(hipDeviceSynchronize()); checked(hipMemcpy(all.data(),dfull,O*4,hipMemcpyDeviceToHost));
    checked(hipMemcpy(selected.data(),dselected,ids.size()*4,hipMemcpyDeviceToHost));
    double error=0;
    for(int row=0;row<O;++row) {
        if(!std::isfinite(all[row])) return 7;
        error=std::max(error,std::abs(reference[row]-all[row]));
    }
    for(size_t j=0;j<ids.size();++j) {
        if(ids[j]<0 || ids[j]>=O) { if(selected[j]!=-INFINITY) return 8; }
        else if(std::memcmp(&selected[j],&all[ids[j]],4)) return 9;
    }
    std::printf("{\"valid_ids_bit_exact\":9,\"invalid_ids_negative_infinity\":2,\"fp64_reference_rows\":79,\"max_abs_vs_cpu\":%.9g}\n",error);
    return error < 1e-3 ? 0 : 10;
}
