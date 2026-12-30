from pathlib import Path
src=Path("esperimenti/riciclo/src/c")
def edit(file,old,new):
    p=src/file
    s=p.read_text()
    assert s.count(old)==1,(file,old)
    p.write_text(s.replace(old,new))
edit("backend_vulkan.h","void coli_vk_xb_expert_free(ColiVkExpert *e);","""void coli_vk_xb_expert_free(ColiVkExpert *e);
void coli_vk_xb_expert_take_tensors(ColiVkExpert *e, ColiVkTensor *out[3]);""")
edit("backend_vulkan.c","void coli_vk_xb_expert_free(ColiVkExpert *e) {","""/* Main engine thread, after the last batch that could read this expert. Transfer
 * ownership of all three allocations to the uploader and release its old sets. */
void coli_vk_xb_expert_take_tensors(ColiVkExpert *e, ColiVkTensor *out[3]) {
    out[0]=e->g; out[1]=e->u; out[2]=e->d;
    xb_expert_unlink(e);
    free(e);
}
void coli_vk_xb_expert_free(ColiVkExpert *e) {""")
edit("vk_tier.c","void (*rel)(void *); void *relc; } VQ;","void (*rel)(void *); void *relc; ColiVkTensor *reuse[3]; } VQ;")
edit("vk_tier.c","static void promote_copy(const VQ *e) {","""static unsigned long long lab_reuse_submitted, lab_reuse_ok, lab_reuse_err;
static void promote_copy(const VQ *e) {""")
edit("vk_tier.c","    int ok = 0, copy_failed = 0;\n    for (int frees = 0, waited = 0; ; ) {\n        int k = 0;", """    if(e->reuse[0]) {
        memcpy(t,e->reuse,sizeof t);
        int copied=coli_vk_tensor_copy_as(t,src,3);
        if(!copied){
            for(int k=0;k<3;k++){coli_vk_tensor_free(t[k]);t[k]=NULL;}
            __atomic_fetch_add(&lab_reuse_err,1,__ATOMIC_RELAXED);
        } else __atomic_fetch_add(&lab_reuse_ok,1,__ATOMIC_RELAXED);
        if(flow_begin_copy)flow_emit("copy_host",flow_begin_copy,flow_ns(),flow_copy_id,copied);
        flow_copy_id=0;
        push_done_v(e->layer,e->eid,copied,!copied,t,NULL,e->victim1);
        return;
    }
    int ok = 0, copy_failed = 0;
    for (int frees = 0, waited = 0; ; ) {
        int k = 0;""")
edit("vk_tier.c","    if (qfull) { T.qfull++; return; }\n    if (victim >= 0) {","""    if (qfull) { T.qfull++; return; }
    ColiVkTensor *reuse[3]={0};
    if (victim >= 0) {""")
edit("vk_tier.c","        T.dfree[T.ndfree++] = w->ex;\n        w->ex = w->hex;", """        if(!T.inflight && (!T.per_layer || rooms_hold(T.lcls[victim/T.c.experts],T.lcls[layer]))) {
            coli_vk_xb_expert_take_tensors(w->ex,reuse);
            lab_reuse_submitted++;
        } else {
            T.dfree[T.ndfree++] = w->ex;
        }
        w->ex = w->hex;""")
edit("vk_tier.c","    T.q[(T.qh + T.qn) % VKT_QCAP] = (VQ){layer, e, 0, NULL, v->hex, NULL, 0, {0}, NULL, NULL}; T.qn++;","""    VQ *entry=&T.q[(T.qh+T.qn)%VKT_QCAP];
    *entry=(VQ){.layer=layer,.eid=e,.src=v->hex,.reuse={reuse[0],reuse[1],reuse[2]}};
    T.qn++;""")
edit("vk_tier.c","        if (q->rel) q->rel(q->relc);\n        free(q->buf);","""        if (q->rel) q->rel(q->relc);
        for(int k=0;k<3;k++)if(q->reuse[k])coli_vk_tensor_free(q->reuse[k]);
        free(q->buf);""")
edit("vk_tier.c","        ColiVkPoolStats ph; coli_vk_pool_stats(5, &ph);\n        char hh[32]", """        fprintf(stderr," | allocation reuse requested %llu, copied %llu, failed %llu",
                lab_reuse_submitted,__atomic_load_n(&lab_reuse_ok,__ATOMIC_RELAXED),__atomic_load_n(&lab_reuse_err,__ATOMIC_RELAXED));
        ColiVkPoolStats ph; coli_vk_pool_stats(5, &ph);
        char hh[32]""")
