#define _GNU_SOURCE
#include <sys/mman.h>
#include <unistd.h>
/* One GPU queue and one in-flight copy. Measure host-to-local VRAM copies
 * including fence completion, and timestamp the transfer on the device. */
#include <vulkan/vulkan.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <time.h>
#define VK_OK(call) do { VkResult r=(call); if(r!=VK_SUCCESS){fprintf(stderr,"%s: %d\n",#call,r);exit(1);} }while(0)
static double ns(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return 1e9*t.tv_sec+t.tv_nsec;}
typedef struct {VkBuffer buf; VkDeviceMemory mem;} Buffer;
static Buffer buffer(VkPhysicalDevice ph, VkDevice dev, size_t n, VkMemoryPropertyFlags req, int host) {
    Buffer b={0}; VkBufferCreateInfo bi={.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=n,
        .usage=VK_BUFFER_USAGE_TRANSFER_SRC_BIT | VK_BUFFER_USAGE_TRANSFER_DST_BIT,.sharingMode=VK_SHARING_MODE_EXCLUSIVE};
    VK_OK(vkCreateBuffer(dev,&bi,NULL,&b.buf));
    VkMemoryRequirements mr; vkGetBufferMemoryRequirements(dev,b.buf,&mr);
    VkPhysicalDeviceMemoryProperties ds;vkGetPhysicalDeviceMemoryProperties(ph,&ds);
    uint32_t i=0;
    for (;i<ds.memoryTypeCount;i++){
        uint32_t flags=ds.memoryTypes[i].propertyFlags;
        if ((mr.memoryTypeBits&(1u<<i)) && (flags&req)==req && (!host || !(flags&VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT)))break;
    }
    if(i==ds.memoryTypeCount)exit(2);
    VkMemoryAllocateInfo ai={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,.allocationSize=mr.size,.memoryTypeIndex=i};
    VK_OK(vkAllocateMemory(dev,&ai,NULL,&b.mem));VK_OK(vkBindBufferMemory(dev,b.buf,b.mem,0));
    return b;
}
static Buffer imported_buffer(VkPhysicalDevice ph,VkDevice dev,size_t n,unsigned char **cpu) {
    VkPhysicalDeviceExternalMemoryHostPropertiesEXT hp={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_EXTERNAL_MEMORY_HOST_PROPERTIES_EXT};
    VkPhysicalDeviceProperties2 prop={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2,.pNext=&hp};
    vkGetPhysicalDeviceProperties2(ph,&prop);
    size_t alignment=hp.minImportedHostPointerAlignment;
    if (!alignment || n%alignment)exit(6);
    size_t page=(size_t)sysconf(_SC_PAGESIZE);
    void *space=mmap(NULL,n+alignment+2*page,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    if(space==MAP_FAILED)exit(6);
    uintptr_t aligned=((uintptr_t)space+page+alignment-1)/alignment*alignment;
    *cpu=mmap((void*)aligned,n,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);
    if(*cpu==MAP_FAILED)exit(6);
    memset(*cpu,0xd3,n);
    FILE *f=fopen("/proc/self/numa_maps","r");
    char line[2048];
    if(f){
        while(fgets(line,sizeof line,f))if(strtoull(line,NULL,16)==aligned){printf("source_pages %s",line);break;}
        fclose(f);
    }
    VkExternalMemoryBufferCreateInfo ext={.sType=VK_STRUCTURE_TYPE_EXTERNAL_MEMORY_BUFFER_CREATE_INFO,
        .handleTypes=VK_EXTERNAL_MEMORY_HANDLE_TYPE_HOST_ALLOCATION_BIT_EXT};
    VkBufferCreateInfo bi={.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.pNext=&ext,.size=n,
        .usage=VK_BUFFER_USAGE_TRANSFER_SRC_BIT,.sharingMode=VK_SHARING_MODE_EXCLUSIVE};
    Buffer b={0};VK_OK(vkCreateBuffer(dev,&bi,NULL,&b.buf));
    VkMemoryRequirements mr;vkGetBufferMemoryRequirements(dev,b.buf,&mr);
    PFN_vkGetMemoryHostPointerPropertiesEXT pf=(PFN_vkGetMemoryHostPointerPropertiesEXT)vkGetDeviceProcAddr(dev,"vkGetMemoryHostPointerPropertiesEXT");
    if(!pf)exit(7);
    VkMemoryHostPointerPropertiesEXT mp={.sType=VK_STRUCTURE_TYPE_MEMORY_HOST_POINTER_PROPERTIES_EXT};
    VK_OK(pf(dev,VK_EXTERNAL_MEMORY_HANDLE_TYPE_HOST_ALLOCATION_BIT_EXT,*cpu,&mp));
    VkPhysicalDeviceMemoryProperties ds;vkGetPhysicalDeviceMemoryProperties(ph,&ds);
    uint32_t i=0;
    for (;i<ds.memoryTypeCount;i++){
        uint32_t flags=ds.memoryTypes[i].propertyFlags;
        if ((mp.memoryTypeBits&mr.memoryTypeBits&(1u<<i)) && (flags&VK_MEMORY_PROPERTY_HOST_COHERENT_BIT))break;
    }
    if(i==ds.memoryTypeCount || mr.size>n)exit(8);
    VkImportMemoryHostPointerInfoEXT imp={.sType=VK_STRUCTURE_TYPE_IMPORT_MEMORY_HOST_POINTER_INFO_EXT,
        .handleType=VK_EXTERNAL_MEMORY_HANDLE_TYPE_HOST_ALLOCATION_BIT_EXT,.pHostPointer=*cpu};
    VkMemoryAllocateInfo ai={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,.pNext=&imp,.allocationSize=n,.memoryTypeIndex=i};
    VK_OK(vkAllocateMemory(dev,&ai,NULL,&b.mem));VK_OK(vkBindBufferMemory(dev,b.buf,b.mem,0));
    return b;
}
int main(void){
    const size_t n=64UL<<20;
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.apiVersion=VK_API_VERSION_1_1};
    VkInstanceCreateInfo ii={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&app};VkInstance in;
    VK_OK(vkCreateInstance(&ii,NULL,&in));uint32_t count=0;VK_OK(vkEnumeratePhysicalDevices(in,&count,NULL));
    VkPhysicalDevice *all=calloc(count,sizeof(*all)),ph=VK_NULL_HANDLE;VK_OK(vkEnumeratePhysicalDevices(in,&count,all));
    VkPhysicalDeviceProperties pp;
    for(uint32_t i=0;i<count;i++){vkGetPhysicalDeviceProperties(all[i],&pp);if(pp.vendorID==0x1002 && pp.deviceID==0x66a1){ph=all[i];break;}}
    if(!ph)return 3;
    vkGetPhysicalDeviceQueueFamilyProperties(ph,&count,NULL);VkQueueFamilyProperties *qs=calloc(count,sizeof(*qs));
    vkGetPhysicalDeviceQueueFamilyProperties(ph,&count,qs);uint32_t q=0;
    while(q<count && (!(qs[q].queueFlags&VK_QUEUE_COMPUTE_BIT)||!qs[q].timestampValidBits))q++;
    if(q==count)return 4;
    float priority=1;VkDeviceQueueCreateInfo qi={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=q,.queueCount=1,.pQueuePriorities=&priority};
    VkDeviceCreateInfo di={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qi};VkDevice dev;
    const int use_import=getenv("LAB_PROBE_IMPORTED")!=NULL;
    const char *extensions[]={VK_EXT_EXTERNAL_MEMORY_HOST_EXTENSION_NAME};
    if(use_import){di.enabledExtensionCount=1;di.ppEnabledExtensionNames=extensions;}
    VK_OK(vkCreateDevice(ph,&di,NULL,&dev));VkQueue queue;vkGetDeviceQueue(dev,q,0,&queue);
    unsigned char *src=NULL,*back=NULL;
    Buffer host=use_import?imported_buffer(ph,dev,n,&src):buffer(ph,dev,n,VK_MEMORY_PROPERTY_HOST_COHERENT_BIT|VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT,1);
    Buffer gpu=buffer(ph,dev,n,VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT,0);
    Buffer readback=buffer(ph,dev,n,VK_MEMORY_PROPERTY_HOST_COHERENT_BIT|VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT,1);
    if(!use_import)VK_OK(vkMapMemory(dev,host.mem,0,n,0,(void**)&src));
    VK_OK(vkMapMemory(dev,readback.mem,0,n,0,(void**)&back));
    for(size_t i=0;i<n;i++)src[i]=(unsigned char)((i*17u)^(i>>12));
    memset(back,0,n);
    VkCommandPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=q,.flags=VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT};
    VkCommandPool pool;VK_OK(vkCreateCommandPool(dev,&pi,NULL,&pool));
    VkCommandBufferAllocateInfo ci={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,.commandPool=pool,.commandBufferCount=1,.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY};VkCommandBuffer cmd;
    VK_OK(vkAllocateCommandBuffers(dev,&ci,&cmd));VkQueryPoolCreateInfo ti={.sType=VK_STRUCTURE_TYPE_QUERY_POOL_CREATE_INFO,.queryType=VK_QUERY_TYPE_TIMESTAMP,.queryCount=2};VkQueryPool timer;VK_OK(vkCreateQueryPool(dev,&ti,NULL,&timer));
    VkFenceCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};VkFence fence;VK_OK(vkCreateFence(dev,&fi,NULL,&fence));
    /* MI50-REV03: stessa sonda di esperimenti/localita/bus.c, con i tempi anche del ritorno VRAM -> RAM e una taglia da esperto (3 MiB) */
    VkCommandBufferBeginInfo begin={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
    VkSubmitInfo submit={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&cmd};
    size_t sizes[]={4096,3UL<<20,n};
    for(int d=0;d<2;d++)for(int s=0;s<3;s++){
        size_t bytes=sizes[s];
        VK_OK(vkResetCommandBuffer(cmd,0));VK_OK(vkBeginCommandBuffer(cmd,&begin));vkCmdResetQueryPool(cmd,timer,0,2);
        vkCmdWriteTimestamp(cmd,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,timer,0);
        VkBufferCopy region={.size=bytes};vkCmdCopyBuffer(cmd,d?gpu.buf:host.buf,d?readback.buf:gpu.buf,1,&region);
        VkMemoryBarrier barrier={.sType=VK_STRUCTURE_TYPE_MEMORY_BARRIER,.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT,
            .dstAccessMask=d?VK_ACCESS_HOST_READ_BIT:VK_ACCESS_TRANSFER_READ_BIT};
        vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,d?VK_PIPELINE_STAGE_HOST_BIT:VK_PIPELINE_STAGE_TRANSFER_BIT,0,1,&barrier,0,NULL,0,NULL);
        vkCmdWriteTimestamp(cmd,VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT,timer,1);VK_OK(vkEndCommandBuffer(cmd));
        for(int k=0;k<13;k++){
            VK_OK(vkResetFences(dev,1,&fence));double start=ns();VK_OK(vkQueueSubmit(queue,1,&submit,fence));
            double submitted=ns();
            VK_OK(vkWaitForFences(dev,1,&fence,VK_TRUE,UINT64_MAX));double elapsed=ns()-start;
            uint64_t ticks[2];VK_OK(vkGetQueryPoolResults(dev,timer,0,2,sizeof ticks,ticks,8,VK_QUERY_RESULT_64_BIT|VK_QUERY_RESULT_WAIT_BIT));
            if(k)printf("dir=%s bytes=%zu wall_us=%.3f submit_us=%.3f gpu_us=%.3f\n",d?"d2h":"h2d",bytes,elapsed/1e3,(submitted-start)/1e3,(ticks[1]-ticks[0])*pp.limits.timestampPeriod/1e3);
        }
    }
    {   /* lettura CPU del buffer di ritorno (memoria del driver visibile all'host): costo di usare i dati dopo la copia */
        static unsigned char sink[64UL<<20]; double t0=ns(); memcpy(sink,back,n); double t1=ns(); unsigned long sum=0; for(size_t i=0;i<n;i+=4096)sum+=sink[i]; printf("checksum=%lu ",sum);
        printf("cpu_read_readback bytes=%zu us=%.3f MiB_s=%.1f\n",n,(t1-t0)/1e3,n/1048576.0/((t1-t0)/1e9)); }
    if(memcmp(src,back,n))return 5;
    puts("readback_verified=1");
    VK_OK(vkDeviceWaitIdle(dev));
    if(!use_import)vkUnmapMemory(dev,host.mem);
    vkUnmapMemory(dev,readback.mem);
    vkDestroyFence(dev,fence,NULL);vkDestroyQueryPool(dev,timer,NULL);vkDestroyCommandPool(dev,pool,NULL);
    Buffer buffers[]={host,gpu,readback};
    for(size_t i=0;i<3;i++){vkDestroyBuffer(dev,buffers[i].buf,NULL);vkFreeMemory(dev,buffers[i].mem,NULL);}
    vkDestroyDevice(dev,NULL);vkDestroyInstance(in,NULL);free(all);free(qs);return 0;
}
