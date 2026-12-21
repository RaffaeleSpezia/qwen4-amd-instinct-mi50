__global__ static void __launch_bounds__(128) cc_qsa_score_k(const float *__restrict__ src, const float *__restrict__ pk,
                                                             float *__restrict__ sc, CcQsa p) {
    COLI_PDL_WAIT();
    const int s = blockIdx.y, b = blockIdx.x * 128 + threadIdx.x;
    const int visible = p.pos_base + s + 1, blocks = visible / p.R, take = min(blocks, p.budget / p.R);
    if (take >= blocks || b >= blocks) return;
    const int qb = p.q_off + s * p.q_row;
    float score = 0.f;
    for (int h = 0; h < p.IQ; h++) {
        float a = 0.f;
        for (int d = 0; d < p.ID; d++) a += src[qb + h * p.ID + d] * pk[p.pk_off + b * p.ID + d];
        if (a > 0.f) score += a;
    }
    sc[s * 2 * p.nbmax + b] = score / sqrtf((float)p.ID);
}
