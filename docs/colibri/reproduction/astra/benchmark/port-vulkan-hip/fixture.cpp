#include <hip/hip_runtime_api.h>
#include "backend_cuda.h"
#define COLI_CUDA_CHAIN_NO_WRAPPERS
#include "cuda_chain.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <string>
#include <vector>

extern "C" int coli_cuda_tensor_dev(const ColiCudaTensor*,const void**,const float**,int*);
extern "C" int lab_mv(int,const unsigned char*,int,int,const float*,float*);
extern "C" int coli_cuda_moe_async(int,const CcExpert*,const float*,const int*,const float*,float*,float*,const float*,const CcMoe*,void*);
extern "C" int coli_cuda_moe_stage(int,void*,size_t,int);
#define OK(x) do {hipError_t err=(x);if(err!=hipSuccess){std::fprintf(stderr,"%s: %s\n",#x,hipGetErrorString(err));std::exit(2);}}while(0)
template<class T> T *device(size_t count,const T *src=nullptr) {
    T *dst=nullptr;OK(hipMalloc((void**)&dst,count*sizeof(T)));
    if(src)OK(hipMemcpy(dst,src,count*sizeof(T),hipMemcpyHostToDevice));return dst;
}
static std::vector<unsigned char> weights(const std::string &name) {
    std::ifstream in(name,std::ios::binary|std::ios::ate);if(!in)std::exit(2);
    size_t n=in.tellg();std::vector<unsigned char> v(n);in.seekg(0);
    if(!in.read((char*)v.data(),n))std::exit(2);return v;
}
int main(int argc,char **argv) {
    if(argc!=7)return 2;
    std::string dir=argv[1];const int tg=std::atoi(argv[2]),td=std::atoi(argv[3]),S=std::atoi(argv[4]),mixed=std::atoi(argv[5]);
    constexpr int E=10,K=10,D=2560,I=640;const int dev=0;
    if((S!=1 && S!=2 && S!=3 && S!=4 && S!=15) || !coli_cuda_init(&dev,1))return 3;
    auto G=weights(dir+"/gate"),U=weights(dir+"/up"),Dn=weights(dir+"/down");
    size_t gb=G.size()/E,db=Dn.size()/E;if(U.size()!=G.size() || G.size()!=gb*E || Dn.size()!=db*E)return 4;
    std::vector<CcExpert> tab(E);std::vector<void*> pinned;
    std::vector<ColiCudaTensor*> tensors;
    const char *layout=std::getenv("LAB_MOE_LAYOUT");
    const bool staged=layout && std::string(layout)=="staged";
    if(layout && ((!staged && std::string(layout)!="packed") || !mixed))return 2;
    const size_t slot=2*gb+db;
    if(layout && (gb%256 || db%256))return 2;
    for(int e=0;e<E;e++) {
        CcExpert &entry=tab[e];
        if(layout && e%3==0){
            void *host,*gpu;
            OK(hipHostMalloc(&host,slot,hipHostMallocMapped));
            OK(hipHostGetDevicePointer(&gpu,host,0));
            auto cpu=static_cast<unsigned char*>(host);
            auto mapped=static_cast<unsigned char*>(gpu);
            std::copy_n(G.data()+e*gb,gb,cpu);
            std::copy_n(U.data()+e*gb,gb,cpu+gb);
            std::copy_n(Dn.data()+e*db,db,cpu+2*gb);
            entry.g=mapped;entry.u=mapped+gb;entry.d=mapped+2*gb;entry.host=1;
            pinned.push_back(host);
            continue;
        }
        for(int p=0;p<3;p++){
            auto &v=p==0?G:p==1?U:Dn;
            size_t bytes=p==2?db:gb;const unsigned char *src=v.data()+e*bytes;
            const void **addr=p==0?&entry.g:p==1?&entry.u:&entry.d;
            if(mixed && e%3==0){
                void *host,*gpu;OK(hipHostMalloc(&host,bytes,hipHostMallocMapped));std::copy(src,src+bytes,(unsigned char*)host);
                OK(hipHostGetDevicePointer(&gpu,host,0));*addr=gpu;pinned.push_back(host);entry.host=1;
            }else{
                ColiCudaTensor *t=nullptr;const float *scale=nullptr;int group=0;
                if(!coli_cuda_tensor_upload(&t,src,nullptr,100+(p==2?td:tg),p==2?I:D,p==2?D:I,0) ||
                   !coli_cuda_tensor_dev(t,addr,&scale,&group))return 4;
                tensors.push_back(t);
            }
        }
    }
    std::vector<float>x(S*D),w(S*K),y(S*D),ref(S*D),g(I),u(I),down(D);
    std::vector<int>ids(S*K);
    for(int s=0;s<S;s++){
        for(int j=0;j<D;j++)x[s*D+j]=std::sin((j+7*s)*0.073f)*0.3f;
        for(int k=0;k<K;k++){
            int e=(k+3*s)%E;ids[s*K+k]=e;w[s*K+k]=(k+1)/55.f;
            if(!lab_mv(tg,G.data()+e*gb,D,I,&x[s*D],g.data()) || !lab_mv(tg,U.data()+e*gb,D,I,&x[s*D],u.data()))return 5;
            for(int j=0;j<I;j++)g[j]=(float)((double)g[j]/(1.+std::exp(-(double)g[j]))*u[j]);
            if(!lab_mv(td,Dn.data()+e*db,I,D,g.data(),down.data()))return 5;
            for(int j=0;j<D;j++)ref[s*D+j]+=w[s*K+k]*down[j];
        }
    }
    auto dt=device(tab.size(),tab.data());auto dx=device(x.size(),x.data());auto dw=device(w.size(),w.data());auto di=device(ids.size(),ids.data());
    auto dh=device<float>(cc_moe_hid_floats(S,K,D,I,E));auto dy=device<float>(y.size());
    CcMoe m{};m.S=S;m.K=K;m.D=D;m.I=I;m.E=E;m.fmt=100+tg;m.fmt_d=100+td;m.parts=3;m.x_row=D;m.i_row=K;m.w_row=K;m.y_row=D;m.h_off=-1;
    hipStream_t stream;OK(hipStreamCreateWithFlags(&stream,hipStreamNonBlocking));
    hipEvent_t start,stop;OK(hipEventCreate(&start));OK(hipEventCreate(&stop));
    unsigned char *stage=nullptr;
    if(staged){
        stage=device<unsigned char>(CC_MOE_STAGE_MAP+4*slot);
        OK(hipMemset(stage,0xa5,CC_MOE_STAGE_MAP+4*slot));
        if(!coli_cuda_moe_stage(dev,stage,slot,4))return 8;
    }
    auto issue=[&](){return coli_cuda_moe_async(0,dt,dx,di,dw,dh,dy,nullptr,&m,stream);};
    if(!issue())return 6;OK(hipStreamSynchronize(stream));OK(hipMemcpy(y.data(),dy,y.size()*4,hipMemcpyDeviceToHost));
    if(staged){
        std::vector<int> places(ids.size());
        OK(hipMemcpy(places.data(),stage,places.size()*sizeof(int),hipMemcpyDeviceToHost));
        for(size_t j=0;j<ids.size();++j){
            int expert=ids[j];
            if(places[j]!=(expert%3==0 ? expert/3 : -1))return 8;
        }
        const char *policy=std::getenv("COLI_HIP_FLASH_STAGE");
        const bool gu=policy && (std::string(policy)=="gate-up" || (std::string(policy)=="service" && td==7));
        const size_t copied=2*gb+(gu?0:db);
        std::vector<unsigned char> bytes(slot);
        for(int p=0;p<4;p++) {
            OK(hipMemcpy(bytes.data(),stage+CC_MOE_STAGE_MAP+(size_t)p*slot,slot,hipMemcpyDeviceToHost));
            if(!std::equal(bytes.begin(),bytes.begin()+gb,G.begin()+3*p*gb) ||
               !std::equal(bytes.begin()+gb,bytes.begin()+2*gb,U.begin()+3*p*gb)) return 9;
            if(gu ? !std::all_of(bytes.begin()+2*gb,bytes.end(),[](auto b){return b==0xa5;}) :
               !std::equal(bytes.begin()+2*gb,bytes.end(),Dn.begin()+3*p*db)) return 9;
        }
        std::printf("verified_distinct_staged=4 payload_bytes=%zu slots_checked=%zu\n",4*copied,ids.size());
    }
    double ss=0,nn=0,mx=0;
    for(size_t j=0;j<y.size();j++){if(!std::isfinite(y[j]))return 7;double d=(double)y[j]-ref[j];ss+=d*d;nn+=(double)ref[j]*ref[j];mx=std::max(mx,std::abs(d));}
    double rel=std::sqrt(ss/std::max(nn,1e-30));std::printf("S=%d mixed=%d relative_L2=%.9g max_abs=%.9g\n",S,mixed,rel,mx);
    std::ofstream out(argv[6],std::ios::binary);out.write((char*)y.data(),y.size()*4);out.close();if(!out || rel>2e-5 || !std::isfinite(rel))return 7;
    if(std::getenv("LAB_MOE_SOLO_ESITO")) return 0;
    if(std::getenv("LAB_MOE_DIAG")) {
        const size_t active=(size_t)S*K*(I+D);
        std::vector<float> state(active);
        for(int pass=0;pass<2;pass++){
            if(pass){if(!issue())return 6;OK(hipStreamSynchronize(stream));}
            OK(hipMemcpy(state.data(),dh,active*4,hipMemcpyDeviceToHost));
            OK(hipMemcpy(y.data(),dy,y.size()*4,hipMemcpyDeviceToHost));
            for(auto &item: {std::make_pair(std::string("hidden"),&state),std::make_pair(std::string("out"),&y)}) {
                std::ofstream file(std::string(argv[6])+"."+item.first+std::to_string(pass),std::ios::binary);
                file.write((char*)item.second->data(),item.second->size()*4);file.close();if(!file)return 4;
            }
        }
        return 0;
    }
    for(int r=0;r<5;r++){
        OK(hipEventRecord(start,stream));for(int i=0;i<8;i++)if(!issue())return 6;OK(hipEventRecord(stop,stream));OK(hipEventSynchronize(stop));
        float ms;OK(hipEventElapsedTime(&ms,start,stop));std::printf("round=%d GPU_us=%.4f\n",r,ms*125.);
    }
    OK(hipEventDestroy(start));OK(hipEventDestroy(stop));OK(hipStreamDestroy(stream));
    if(stage){
        if(!coli_cuda_moe_stage(dev,nullptr,0,0))return 8;
        OK(hipFree(stage));
    }
    for(auto t:tensors)coli_cuda_tensor_free(t);for(auto h:pinned)OK(hipHostFree(h));
    OK(hipFree(dt));OK(hipFree(dx));OK(hipFree(dw));OK(hipFree(di));OK(hipFree(dh));OK(hipFree(dy));coli_cuda_shutdown();
}
