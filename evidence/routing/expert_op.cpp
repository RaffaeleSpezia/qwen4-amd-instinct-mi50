// Replay three actual projections for the same eight expert IDs and identical inputs.
#include "ggml.h"
#include "ggml-alloc.h"
#include "ggml-backend.h"
#include "gguf.h"
#include <filesystem>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

namespace fs = std::filesystem;

static void upload(std::ifstream & stream, ggml_tensor * t, uint64_t offset) {
    std::vector<char> chunk(std::min<size_t>(ggml_nbytes(t), 4U << 20));
    stream.seekg(offset);
    for (size_t i = 0; i < ggml_nbytes(t); i += chunk.size()) {
        size_t n = std::min(chunk.size(), ggml_nbytes(t) - i);
        stream.read(chunk.data(), n);
        if (!stream) throw std::runtime_error("Truncated tensor input");
        ggml_backend_tensor_set(t, chunk.data(), i, n);
    }
}

int main(int argc, char ** argv) {
    if (argc != 5) return 2;
    const fs::path inputs = argv[3], dest = argv[4];
    ggml_backend_load_all();
    auto * device = ggml_backend_dev_by_name(argv[1]);
    if (!device) return 3;
    auto * backend = ggml_backend_dev_init(device, nullptr);
    if (!backend) return 4;
    ggml_context * meta = nullptr;
    auto * file = gguf_init_from_file(argv[2], {true, &meta});
    if (!file) return 5;
    std::ifstream weights(argv[2], std::ios::binary);
    for (const std::string kind : {"gate","up","down"}) {
        auto * ctx = ggml_init({1U << 20, nullptr, true});
        const auto key = "blk.0.ffn_" + kind + "_exps.weight";
        const auto id = gguf_find_tensor(file, key.c_str());
        auto * source = ggml_get_tensor(meta, key.c_str());
        if (!source || id < 0) return 6;
        auto * w = ggml_dup_tensor(ctx, source);
        auto * x = ggml_new_tensor_3d(ctx, GGML_TYPE_F32, w->ne[0], kind == "down" ? 8 : 1, 1);
        auto * ids = ggml_new_tensor_2d(ctx, GGML_TYPE_I32, 8, 1);
        auto * out = ggml_mul_mat_id(ctx, w, x, ids);
        auto * graph = ggml_new_graph_custom(ctx, 32, false);
        ggml_build_forward_expand(graph, out);
        if (!ggml_backend_dev_supports_op(device, out)) return 7;
        auto * buffer = ggml_backend_alloc_ctx_tensors(ctx, backend);
        if (!buffer) return 8;
        upload(weights, w, gguf_get_data_offset(file) + gguf_get_tensor_offset(file, id));
        std::ifstream feed(inputs / (kind == "down" ? "activation.f32" : "input.f32"), std::ios::binary);
        std::ifstream selected(inputs / "ids.i32", std::ios::binary);
        upload(feed, x, 0);
        upload(selected, ids, 0);
        if (ggml_backend_graph_compute(backend, graph) != GGML_STATUS_SUCCESS) return 9;
        std::vector<float> result(ggml_nelements(out));
        ggml_backend_tensor_get(out, result.data(), 0, ggml_nbytes(out));
        std::ofstream output(dest / (kind + ".f32"), std::ios::binary);
        output.write(reinterpret_cast<const char *>(result.data()), ggml_nbytes(out));
        if (!output) return 10;
        std::cerr << ggml_backend_dev_name(device) << ' ' << kind << " " << ggml_type_name(w->type) << '\n';
        ggml_backend_buffer_free(buffer);
        ggml_free(ctx);
    }
    gguf_free(file);
    ggml_free(meta);
    ggml_backend_free(backend);
}
