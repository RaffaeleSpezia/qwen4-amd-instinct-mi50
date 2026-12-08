// Fixed-token diagnostic for the installed llama.cpp builds. Never samples text.
#include "llama.h"
#include "ggml-backend.h"
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

namespace fs = std::filesystem;

struct Recorder {
    std::ofstream data, index;
    std::string lang;
    int pos = -1;
    explicit Recorder(const fs::path & dir)
        : data(dir / "trace.bin", std::ios::binary), index(dir / "index.tsv") {
        data.exceptions(std::ios::badbit | std::ios::failbit);
        index.exceptions(std::ios::badbit | std::ios::failbit);
    }
    void tensor(const std::string & name, const ggml_tensor * t) {
        if (t->type != GGML_TYPE_F32 && t->type != GGML_TYPE_I32 && t->type != GGML_TYPE_F16)
            throw std::runtime_error("Unhandled tensor type: " + name);
        size_t width = ggml_element_size(t);
        std::vector<char> raw(ggml_nbytes(t));
        ggml_backend_tensor_get(t, raw.data(), 0, raw.size());
        index << lang << '\t' << pos << '\t' << name << '\t' << ggml_type_name(t->type)
              << '\t' << data.tellp() << '\t' << ggml_nelements(t) << '\n';
        if (ggml_is_contiguous(t)) {
            data.write(raw.data(), width * ggml_nelements(t));
            return;
        }
        for (int64_t w = 0; w < t->ne[3]; ++w)
            for (int64_t z = 0; z < t->ne[2]; ++z)
                for (int64_t y = 0; y < t->ne[1]; ++y)
                    for (int64_t x = 0; x < t->ne[0]; ++x)
                        data.write(raw.data() + w*t->nb[3] + z*t->nb[2] + y*t->nb[1] + x*t->nb[0], width);
    }
};

static bool trace(ggml_tensor * t, bool ask, void * user) {
    auto & r = *static_cast<Recorder *>(user);
    if (r.pos < 0) return false;
    std::string name = ggml_get_name(t);
    auto numbered = [&](const std::string & prefix) {
        return name.rfind(prefix, 0) == 0 && name.size() > prefix.size() &&
               name.find_first_not_of("0123456789", prefix.size()) == std::string::npos;
    };
    bool logits = numbered("ffn_moe_logits-") && t->op == GGML_OP_MUL_MAT;
    bool weights = numbered("ffn_moe_weights-") && t->op == GGML_OP_GET_ROWS;
    bool selected = numbered("ffn_moe_topk-") && t->type == GGML_TYPE_I32;
    if (ask && r.pos == 0 && r.lang == "it" && name.find("ffn_moe") != std::string::npos &&
        name.find("-0") != std::string::npos)
        std::cerr << "ROUTER_NODE " << name << ' ' << ggml_op_name(t->op) << '\n';
    bool early = name == "hc_init" || name == "model.input_embed" || name == "linear_attn_out-0" ||
                 name == "ffn_out-0" || name == "ple_gated_value-2" || name == "ple_conv_out-2";
    if (ask) return logits || weights || selected || early;
    if (logits) {
        r.tensor("router_input-" + name.substr(name.rfind('-') + 1), t->src[1]);
        r.tensor(name, t);
    } else if (weights) {
        // GET_ROWS uses the actual selected expert IDs as its second input.
        r.tensor("selected-" + name.substr(name.rfind('-') + 1), t->src[1]);
        r.tensor(name, t);
    } else if (selected || early) r.tensor(name, t);
    return true;
}

int main(int argc, char ** argv) {
    if (argc != 5) return 2;
    const std::string backend = argv[1];
    const fs::path inputs = argv[3], output = argv[4];
    const bool cpu = backend == "cpu";
    ggml_backend_load_all();
    llama_backend_init();
    ggml_backend_dev_t device = ggml_backend_dev_by_type(GGML_BACKEND_DEVICE_TYPE_GPU);
    if (!cpu && !device) throw std::runtime_error("Requested GPU backend absent");
    ggml_backend_dev_t devices[] = { cpu ? nullptr : device, nullptr };
    std::cerr << "MEASURED_DEVICE " << (cpu ? "CPU" : ggml_backend_dev_name(device)) << '\n';
    llama_model_tensor_buft_override overrides[] = {
        {"per_layer_token_embd", ggml_backend_cpu_buffer_type()}, {nullptr, nullptr}};
    auto mp = llama_model_default_params();
    mp.devices = devices;
    mp.tensor_buft_overrides = overrides;
    mp.n_gpu_layers = cpu ? 0 : -1;
    mp.load_mode = cpu ? LLAMA_LOAD_MODE_MMAP : LLAMA_LOAD_MODE_NONE;
    mp.lazy_mode = LLAMA_LAZY_MODE_OFF;
    auto * model = llama_model_load_from_file(argv[2], mp);
    if (!model) return 3;
    Recorder recorder(output);
    auto cp = llama_context_default_params();
    cp.n_ctx = 0;
    cp.n_ubatch = 1;
    cp.n_threads = 6;
    cp.n_threads_batch = 6;
    cp.n_seq_max = 1;
    cp.kv_unified = true;
    cp.flash_attn_type = LLAMA_FLASH_ATTN_TYPE_ENABLED;
    cp.type_k = cp.type_v = GGML_TYPE_F16;
    cp.offload_kqv = false;
    cp.op_offload = !cpu;
    cp.cb_eval = trace;
    cp.cb_eval_user_data = &recorder;
    auto * ctx = llama_init_from_model(model, cp);
    if (!ctx || llama_n_ctx(ctx) != 1048576) return 4;
    const auto vocab = llama_vocab_n_tokens(llama_model_get_vocab(model));
    for (const std::string lang : {"it", "en"}) {
        std::ifstream tokens(inputs / (lang + ".ids"));
        std::ofstream out(output / (lang + ".logits.f32"), std::ios::binary);
        out.exceptions(std::ios::badbit | std::ios::failbit);
        llama_memory_clear(llama_get_memory(ctx), true);
        recorder.lang = lang;
        recorder.pos = 0;
        llama_token id;
        while (tokens >> id) {
            auto batch = llama_batch_get_one(&id, 1);
            if (llama_decode(ctx, batch) != 0) return 5;
            auto * scores = llama_get_logits_ith(ctx, -1);
            if (!scores) return 6;
            out.write(reinterpret_cast<const char *>(scores), vocab * sizeof(float));
            ++recorder.pos;
        }
        if (!recorder.pos || !tokens.eof()) return 7;
        recorder.index.flush();
        recorder.data.flush();
        std::cerr << "TRACED " << lang << " tokens=" << recorder.pos << " vocab=" << vocab << '\n';
    }
    llama_free(ctx);
    llama_model_free(model);
    llama_backend_free();
}
