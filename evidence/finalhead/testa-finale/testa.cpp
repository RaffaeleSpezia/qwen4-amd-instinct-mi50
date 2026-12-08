#include "llama.h"
#include "ggml-backend.h"
#include "gguf.h"

#include <algorithm>
#include <cmath>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <stdexcept>
#include <string>
#include <vector>

namespace fs = std::filesystem;
using Tokens = std::vector<llama_token>;

static void check(bool valid, const char * message) {
    if (!valid) throw std::runtime_error(message);
}

static std::string piece(const llama_vocab * vocab, llama_token id) {
    char small[256];
    const int n = llama_token_to_piece(vocab, id, small, sizeof(small), 0, true);
    if (n >= 0) return {small, size_t(n)};
    std::string large(-n, '\0');
    check(llama_token_to_piece(vocab, id, large.data(), large.size(), 0, true) == -n,
          "Cannot unpack token bytes");
    return large;
}

static Tokens tokenize(const llama_vocab * vocab, const std::string & input, bool add_special) {
    const int n = llama_tokenize(vocab, input.data(), input.size(), nullptr, 0, add_special, true);
    check(n <= 0, "Invalid vocabulary query");
    Tokens ids(-n);
    check(llama_tokenize(vocab, input.data(), input.size(), ids.data(), ids.size(), add_special, true) == -n,
          "Cannot tokenize text");
    return ids;
}

static std::string hex(const std::string & bytes) {
    static constexpr char digits[] = "0123456789abcdef";
    std::string out;
    for (unsigned char ch : bytes) {
        out += digits[ch >> 4];
        out += digits[ch & 15];
    }
    return out;
}

static void write_f32(const fs::path & path, const std::vector<float> & values) {
    std::ofstream out(path, std::ios::binary);
    out.write(reinterpret_cast<const char *>(values.data()), values.size() * sizeof(float));
    check(bool(out), "Cannot write trace");
}

struct Capture {
    bool active = false;
    std::vector<float> hidden, logits;
    std::string head, buffer;
    ggml_type weight_type = GGML_TYPE_COUNT;
};

static std::vector<float> get_f32(const ggml_tensor * tensor) {
    check(tensor && tensor->type == GGML_TYPE_F32 && ggml_is_contiguous(tensor),
          "Unexpected head tensor layout");
    std::vector<float> values(ggml_nelements(tensor));
    ggml_backend_tensor_get(tensor, values.data(), 0, ggml_nbytes(tensor));
    return values;
}

static bool capture_head(ggml_tensor * t, bool ask, void * data) {
    auto & capture = *static_cast<Capture *>(data);
    const bool output = capture.active && std::string(ggml_get_name(t)) == "result_output";
    if (ask || !output) return output;
    check(capture.logits.empty() && t->op == GGML_OP_MUL_MAT && t->src[0] && t->src[1] &&
          t->src[0]->ne[1] == t->ne[0] && t->ne[1] == 1, "Unexpected output graph");
    capture.head = ggml_get_name(t->src[0]);
    check(capture.head == "output.weight", "Unexpected final projection");
    capture.weight_type = t->src[0]->type;
    check(t->buffer && t->src[0]->buffer, "Output buffer unavailable");
    capture.buffer = ggml_backend_buffer_name(t->buffer);
    std::cerr << "head=" << capture.head << " weights=" << ggml_backend_buffer_name(t->src[0]->buffer)
              << " logits=" << capture.buffer << '\n';
    capture.hidden = get_f32(t->src[1]);
    capture.logits = get_f32(t);
    return true;
}

static Tokens read_ids(const fs::path & path, int n_vocab) {
    std::ifstream input(path);
    Tokens ids;
    llama_token id;
    while (input >> id) {
        check(id >= 0 && id < n_vocab, "Token outside vocabulary");
        ids.push_back(id);
    }
    check(!ids.empty() && input.eof(), "Cannot read token file");
    return ids;
}

static void project(const fs::path & shard, const fs::path & dest, const Capture & capture,
                    const llama_vocab * vocab, const Tokens & selected, const Tokens & order) {
    ggml_context * meta = nullptr;
    auto * file = gguf_init_from_file(shard.c_str(), {true, &meta});
    check(file, "Cannot read GGUF metadata");
    const auto index = gguf_find_tensor(file, capture.head.c_str());
    const ggml_tensor * weights = ggml_get_tensor(meta, capture.head.c_str());
    check(index >= 0 && weights && capture.weight_type == weights->type &&
          weights->ne[0] == int64_t(capture.hidden.size()) &&
          weights->ne[1] == int64_t(capture.logits.size()) &&
          weights->ne[2] == 1 && weights->ne[3] == 1, "Unexpected GGUF output weight");
    const auto * info = ggml_get_type_traits(weights->type);
    check(info->to_float || weights->type == GGML_TYPE_F32, "No GGML dequantization for output weight");
    const auto offset = gguf_get_data_offset(file) + gguf_get_tensor_offset(file, index);
    const auto stride = ggml_row_size(weights->type, weights->ne[0]);
    std::vector<uint8_t> row(stride);
    std::vector<float> values(capture.hidden.size());
    std::ifstream raw(shard, std::ios::binary);
    std::ofstream out(dest / "punteggi.tsv");
    out << "id\tbytes_hex\trank_vulkan\tvulkan_f32\tcpu_dot_f64\tdiff_vulkan_cpu\n"
        << std::setprecision(17);
    std::vector<int> ranks(order.size());
    for (size_t i = 0; i < order.size(); ++i) ranks[order[i]] = i + 1;
    for (auto id : selected) {
        raw.seekg(offset + id * stride);
        raw.read(reinterpret_cast<char *>(row.data()), stride);
        check(bool(raw), "Cannot read GGUF weight row");
        if (info->to_float) info->to_float(row.data(), values.data(), values.size());
        else std::memcpy(values.data(), row.data(), stride);
        double ref = 0;
        for (size_t i = 0; i < values.size(); ++i) ref += double(values[i]) * double(capture.hidden[i]);
        out << id << '\t' << hex(piece(vocab, id)) << '\t' << ranks[id] << '\t'
            << capture.logits[id] << '\t' << ref << '\t' << double(capture.logits[id]) - ref << '\n';
    }
    check(bool(out), "Cannot write projection comparison");
    gguf_free(file);
    ggml_free(meta);
}

int main(int argc, char ** argv) try {
    check(argc == 4 || argc == 6, "Usage: testa tokenize MODEL INPUT | testa measure MODEL INPUT OUTPUT N_THREADS");
    const bool vocab_only = std::string(argv[1]) == "tokenize";
    check(vocab_only ? argc == 4 : argc == 6 && std::string(argv[1]) == "measure", "Invalid mode");
    const fs::path model_path = argv[2], input = argv[3];
    llama_backend_init();

    auto mp = llama_model_default_params();
    ggml_backend_dev_t devices[] = {vocab_only ? nullptr : ggml_backend_dev_by_name("Vulkan0"), nullptr};
    check(vocab_only || devices[0], "Vulkan0 unavailable");
    mp.devices = devices;
    mp.vocab_only = vocab_only;
    mp.n_gpu_layers = vocab_only ? 0 : -1;
    mp.load_mode = vocab_only ? LLAMA_LOAD_MODE_MMAP : LLAMA_LOAD_MODE_NONE;
    mp.lazy_mode = LLAMA_LAZY_MODE_OFF;
    llama_model_tensor_buft_override overrides[] = {
        {"per_layer_token_embd", ggml_backend_cpu_buffer_type()}, {nullptr, nullptr}};
    mp.tensor_buft_overrides = overrides;
    auto * model = llama_model_load_from_file(model_path.c_str(), mp);
    check(model, "Cannot load model");
    const auto * vocab = llama_model_get_vocab(model);
    const auto n_vocab = llama_vocab_n_tokens(vocab);
    if (vocab_only) {
        auto * file = gguf_init_from_file(model_path.c_str(), {true, nullptr});
        check(file, "Cannot read GGUF metadata");
        const auto output_id = gguf_find_tensor(file, "output.weight");
        check(output_id >= 0, "output.weight must be in the first shard");
        std::cerr << "output.weight GGUF type: " << ggml_type_name(gguf_get_tensor_type(file, output_id)) << '\n';
        gguf_free(file);
        std::ifstream in(input, std::ios::binary);
        check(bool(in), "Cannot open tokenization input");
        std::string value;
        while (std::getline(in, value, '\0')) {
            check(!value.empty() && (value[0] == '0' || value[0] == '1'), "Input requires a special-token flag");
            for (auto id : tokenize(vocab, value.substr(1), value[0] == '1')) {
                std::cout << id << ':' << hex(piece(vocab, id)) << ' ';
            }
            std::cout << '\n';
        }
    } else {
        const fs::path dest = argv[4];
        auto prompt = read_ids(input / "prompt.ids", n_vocab);
        auto replay = read_ids(input / "replay.ids", n_vocab);
        const auto alternatives = read_ids(input / "alternatives.ids", n_vocab);
        Capture capture;
        auto cp = llama_context_default_params();
        cp.n_ctx = 0;
        cp.n_batch = 2048;
        cp.n_ubatch = 32;
        cp.n_threads = cp.n_threads_batch = std::stoi(argv[5]);
        cp.n_seq_max = 4;
        cp.kv_unified = true;
        cp.flash_attn_type = LLAMA_FLASH_ATTN_TYPE_ENABLED;
        cp.type_k = cp.type_v = GGML_TYPE_F16;
        cp.offload_kqv = true;
        cp.cb_eval = capture_head;
        cp.cb_eval_user_data = &capture;
        auto * ctx = llama_init_from_model(model, cp);
        check(ctx && llama_n_ctx(ctx) == 1048576 && llama_n_ubatch(ctx) == 32, "Unexpected context or ubatch");
        auto * batch = llama_batch_ext_init(ctx);
        check(batch, "Cannot create input batch");
        auto put = [&](llama_token id, llama_pos pos, bool logits) {
            const int index = llama_batch_ext_add_token(batch, 0, id);
            check(index >= 0 && llama_batch_ext_set_pos(batch, index, &pos) &&
                  llama_batch_ext_set_output_logits(batch, index, logits), "Cannot add input token");
        };
        llama_pos pos = 0;
        for (size_t i = 0; i < prompt.size(); ++i) put(prompt[i], pos++, i + 1 == prompt.size());
        check(llama_process(ctx, LLAMA_PROCESS_TYPE_DECODE, batch) == 0, "Prefill failed");
        check(llama_get_logits_ith(ctx, -1), "Prefill logits unavailable");
        for (size_t i = 0; i < replay.size(); ++i) {
            capture.active = i + 1 == replay.size();
            llama_batch_ext_clear(batch);
            put(replay[i], pos++, true);
            check(llama_process(ctx, LLAMA_PROCESS_TYPE_DECODE, batch) == 0, "Replay failed");
            check(llama_get_logits_ith(ctx, -1), "Replay logits unavailable");
        }
        llama_batch_ext_free(batch);
        check(capture.buffer.find("Vulkan") != std::string::npos && capture.logits.size() == size_t(n_vocab) &&
              !capture.hidden.empty(), "Final head capture unavailable or offloaded from Vulkan");
        const auto * api_logits = llama_get_logits_ith(ctx, -1);
        check(api_logits && std::equal(capture.logits.begin(), capture.logits.end(), api_logits),
              "Captured output differs from API logits");
        check(std::all_of(capture.logits.begin(), capture.logits.end(), [](float x) { return std::isfinite(x); }),
              "Non-finite logits");
        write_f32(dest / "hidden.f32", capture.hidden);
        write_f32(dest / "logits.f32", capture.logits);
        Tokens order(n_vocab);
        std::iota(order.begin(), order.end(), 0);
        std::sort(order.begin(), order.end(), [&](llama_token a, llama_token b) {
            if (capture.logits[a] == capture.logits[b]) return a < b;
            return capture.logits[a] > capture.logits[b];
        });
        Tokens selected(order.begin(), order.begin() + 20);
        for (auto id : alternatives) {
            if (std::find(selected.begin(), selected.end(), id) == selected.end()) selected.push_back(id);
        }
        llama_free(ctx);
        project(model_path, dest, capture, vocab, selected, order);
    }
    if (model) llama_model_free(model);
    llama_backend_free();
    return 0;
} catch (const std::exception & exc) {
    std::cerr << exc.what() << '\n';
    return 1;
}
