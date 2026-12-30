"""MI50-REV03 · riporta il riuso dei tre buffer (C02, esperimenti/riciclo/prepara.py del 20/12) su JustVugg/colibri main/dev.
Uso: python3 porta-riuso.py <cartella c/>. Differenze dall'originale: niente flow_emit/flow_copy_id (strumentazione locale)."""
import sys
from pathlib import Path
src=Path(sys.argv[1])
def edit(file,old,new):
    p=src/file; s=p.read_text(); assert s.count(old)==1,(file,old,s.count(old)); p.write_text(s.replace(old,new))
edit("backend_vulkan.h","void coli_vk_xb_expert_free(ColiVkExpert *e);","""void coli_vk_xb_expert_free(ColiVkExpert *e);
/* Its three tensors handed to the caller, its sets released. Not while a batch is in flight. */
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
edit("vk_tier.c","static void promote_copy(const VQ *e) {","""static unsigned long long reuse_submitted, reuse_ok, reuse_err;
static void promote_copy(const VQ *e) {""")
edit("vk_tier.c","""    coli_vk_xb_expert_tensors(e->src, &src[0], &src[1], &src[2]);
    int ok = 0, copy_failed = 0;
    for (int frees = 0, waited = 0; ; ) {
        int k = 0;""","""    coli_vk_xb_expert_tensors(e->src, &src[0], &src[1], &src[2]);
    if (e->reuse[0]) {   /* the victim's three allocations, taken by promote: no room to wait for */
        memcpy(t, e->reuse, sizeof t);
        int copied = coli_vk_tensor_copy_as(t, src, 3);
        if (!copied) {
            for (int k = 0; k < 3; k++) { coli_vk_tensor_free(t[k]); t[k] = NULL; }
            __atomic_fetch_add(&reuse_err, 1, __ATOMIC_RELAXED);
        } else __atomic_fetch_add(&reuse_ok, 1, __ATOMIC_RELAXED);
        push_done_v(e->layer, e->eid, copied, !copied, t, NULL, e->victim1);
        return;
    }
    int ok = 0, copy_failed = 0;
    for (int frees = 0, waited = 0; ; ) {
        int k = 0;""")
edit("vk_tier.c","    if (qfull) { T.qfull++; return; }\n    if (victim >= 0) {\n        VSlot *w = &T.s[victim];\n        if (T.ndfree == T.cdfree) {\n            int nc = T.cdfree ? 2 * T.cdfree : 64;\n            ColiVkExpert **n = realloc(T.dfree, (size_t)nc * sizeof(*n));\n            if (!n) return;\n            T.dfree = n; T.cdfree = nc;\n        }\n        drop_victim(from);\n        T.dfree[T.ndfree++] = w->ex;",
"    if (qfull) { T.qfull++; return; }\n    ColiVkTensor *reuse[3] = {0};\n    if (victim >= 0) {\n        VSlot *w = &T.s[victim];\n        if (T.ndfree == T.cdfree) {\n            int nc = T.cdfree ? 2 * T.cdfree : 64;\n            ColiVkExpert **n = realloc(T.dfree, (size_t)nc * sizeof(*n));\n            if (!n) return;\n            T.dfree = n; T.cdfree = nc;\n        }\n        drop_victim(from);\n        /* nothing in flight reads the victim and its allocations fit the newcomer: they go to the uploader */\n        if (!T.inflight && (!T.per_layer || rooms_hold(T.lcls[victim / T.c.experts], T.lcls[layer]))) {\n            coli_vk_xb_expert_take_tensors(w->ex, reuse);\n            reuse_submitted++;\n        } else\n        T.dfree[T.ndfree++] = w->ex;")
edit("vk_tier.c","    T.q[(T.qh + T.qn) % VKT_QCAP] = (VQ){layer, e, 0, NULL, v->hex, NULL, 0, {0}, NULL, NULL}; T.qn++;\n    pthread_cond_signal(&T.cv);\n    pthread_mutex_unlock(&T.mx);\n}\n\n/* T.ppart: the device resident of layer's size",
"    T.q[(T.qh + T.qn) % VKT_QCAP] = (VQ){.layer = layer, .eid = e, .src = v->hex, .reuse = {reuse[0], reuse[1], reuse[2]}}; T.qn++;\n    pthread_cond_signal(&T.cv);\n    pthread_mutex_unlock(&T.mx);\n}\n\n/* T.ppart: the device resident of layer's size")
edit("vk_tier.c","        if (q->rel) q->rel(q->relc);\n        free(q->buf);","        if (q->rel) q->rel(q->relc);\n        for (int k = 0; k < 3; k++) if (q->reuse[k]) coli_vk_tensor_free(q->reuse[k]);\n        free(q->buf);")
edit("vk_tier.c","        ColiVkPoolStats ph; coli_vk_pool_stats(5, &ph);\n        char hh[32]","        fprintf(stderr, \" | allocation reuse requested %llu, copied %llu, failed %llu\",\n                reuse_submitted, __atomic_load_n(&reuse_ok, __ATOMIC_RELAXED), __atomic_load_n(&reuse_err, __ATOMIC_RELAXED));\n        ColiVkPoolStats ph; coli_vk_pool_stats(5, &ph);\n        char hh[32]")
