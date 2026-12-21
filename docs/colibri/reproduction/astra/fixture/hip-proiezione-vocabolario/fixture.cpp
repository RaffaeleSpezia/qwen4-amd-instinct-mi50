#include "backend_cuda.h"
#include "draft_vocab.h"
#include <hip/hip_runtime_api.h>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <stdexcept>
#include <string>
#include <vector>

extern "C" int coli_cuda_tensor_gemm_async(ColiCudaTensor*,float*,const float*,int,void*);
extern "C" int coli_cuda_tensor_gemv_rows_async(ColiCudaTensor*,const int*,float*,const float*,int,void*);
static void check(hipError_t e) {
    if (e!=hipSuccess) throw std::runtime_error(hipGetErrorString(e));
}
static void read_exact(const char *file, size_t offset, void *target, size_t bytes) {
    std::ifstream in(file,std::ios::binary);
    if (!in.seekg(offset) || !in.read(static_cast<char*>(target),bytes))
        throw std::runtime_error(std::string("input read: ")+file);
}
template <typename T> static T* on_device(const std::vector<T>& src) {
    void *d=nullptr;
    check(hipMalloc(&d,src.size()*sizeof(T)));
    check(hipMemcpy(d,src.data(),src.size()*sizeof(T),hipMemcpyHostToDevice));
    return static_cast<T*>(d);
}
int main(int argc,char **argv) {
    if(argc!=5) return 2;
    constexpr int width=2560,rows=248320;
    const int device=0;
    if(!coli_cuda_init(&device,1)) return 3;
    std::vector<unsigned char> packed(static_cast<size_t>(rows)*(width/32)*34);
    read_exact(argv[1],std::stoull(argv[2]),packed.data(),packed.size());
    ColiCudaTensor *head=nullptr;
    if(!coli_cuda_tensor_upload(&head,packed.data(),nullptr,108,width,rows,0)) return 4;
    std::vector<float> x(width), full(rows);
    std::vector<int> request(16);
    read_exact(argv[3],0,x.data(),x.size()*sizeof(float));
    read_exact(argv[4],0,request.data(),request.size()*sizeof(int));
    DraftVocab *dv=draft_vocab_new(rows,DRAFT_VOCAB_CARD_TOP);
    if(!dv) return 5;
    draft_vocab_begin(dv,request.data(),15,0);
    draft_vocab_count_token(dv,request.back());
    std::vector<int> ids(dv->list,dv->list+dv->list_n);
    draft_vocab_free(dv);
    std::vector<float> selected(ids.size());
    float *dx=on_device(x),*df=on_device(full),*ds=on_device(selected);
    int *di=on_device(ids);
    hipEvent_t begin,end;
    check(hipEventCreate(&begin));check(hipEventCreate(&end));
    auto execute=[&](bool subset) {
        check(hipEventRecord(begin,nullptr));
        int ok=subset ? coli_cuda_tensor_gemv_rows_async(head,di,ds,dx,ids.size(),nullptr)
                      : coli_cuda_tensor_gemm_async(head,df,dx,1,nullptr);
        if(!ok) throw std::runtime_error("projection refused");
        check(hipEventRecord(end,nullptr));
        check(hipEventSynchronize(end));
        float ms=0; check(hipEventElapsedTime(&ms,begin,end));
        return ms;
    };
    for(int warm=0;warm<4;++warm){execute(false);execute(true);}
    for(int pair=0;pair<6;++pair) {
        const bool first_subset=pair%2!=0;
        const float first=execute(first_subset),second=execute(!first_subset);
        std::printf("{\"pair\":%d,\"first\":\"%s\",\"full_ms\":%.8g,\"indexed_ms\":%.8g}\n",
                    pair,first_subset?"indexed":"full",first_subset?second:first,first_subset?first:second);
    }
    check(hipMemcpy(full.data(),df,rows*sizeof(float),hipMemcpyDeviceToHost));
    check(hipMemcpy(selected.data(),ds,ids.size()*sizeof(float),hipMemcpyDeviceToHost));
    size_t mismatch=0;
    for(size_t j=0;j<ids.size();++j) {
        const float *ref=&full.at(ids[j]);
        if(!std::isfinite(*ref) || std::memcmp(&selected[j],ref,sizeof(float))) ++mismatch;
    }
    std::printf("{\"vocab\":%d,\"candidates\":%zu,\"mismatches\":%zu,\"top_full\":%td,\"top_indexed\":%d}\n",
                rows,ids.size(),mismatch,std::max_element(full.begin(),full.end())-full.begin(),
                ids[std::max_element(selected.begin(),selected.end())-selected.begin()]);
    return mismatch?6:0;
}
