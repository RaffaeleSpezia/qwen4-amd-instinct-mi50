/* Qwen Flash indexer: identical feature and head accumulation order to cc_qsa_score_k. */
__global__ static void __launch_bounds__(64)
qsa_score_gfx906(const float *__restrict__ src, const float *__restrict__ pk,
                 float *__restrict__ sc, CcQsa p) {
    constexpr int dims = 128, heads = 4, keys = 16;
    const int row = blockIdx.y, lane = threadIdx.x;
    const int first = blockIdx.x * keys, blocks = (p.pos_base + row + 1) / p.R;
    if (p.budget / p.R >= blocks || first >= blocks) return;
    __shared__ float query[heads][dims], key[keys][dims + 1], partial[keys][heads];
    const int qoff = p.q_off + row * p.q_row;
    for (int i = lane; i < heads * dims; i += 64)
        query[i / dims][i % dims] = src[qoff + i];
    const int count = min(keys, blocks - first);
    for (int i = lane; i < count * dims; i += 64)
        key[i / dims][i % dims] = pk[p.pk_off + first * dims + i];
    __syncthreads();
    const int k = lane / heads, h = lane % heads;
    if (k < count) {
        float a = 0.f;
        for (int d = 0; d < dims; ++d)
            a += query[h][d] * key[k][d];
        partial[k][h] = a;
    }
    __syncthreads();
    if (lane < count) {
        float score = 0.f;
        for (int h = 0; h < heads; ++h) {
            const float dot = partial[lane][h];
            if (dot > 0.f) score += dot;
        }
        sc[row * 2 * p.nbmax + first + lane] = score / sqrtf((float)dims);
    }
}
