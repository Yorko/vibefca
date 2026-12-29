// Experimental command-line adapter. See native.md for pinned upstream sources.
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
#include <memory>

#include "inclose.h"
#include "core/fca4j_common.h"
extern "C" {
#include "algo/addextent.h"
#include "algo/latticecbo.h"
}

using Counts = std::pair<int64_t, int64_t>;  // negative edges: enumeration only
using Rows = std::vector<std::string>;

// The suite's LF-only Burmeister CXT subset. Labels are irrelevant to the algorithms.
static Rows read_cxt() {
    auto line = [] {
        std::string s;
        if (!std::getline(std::cin, s)) throw std::runtime_error("truncated CXT");
        return s;
    };
    auto number = [&] {
        auto s = line();
        if (s.empty() || s.size() > 8 || s.find_first_not_of("0123456789") != std::string::npos)
            throw std::runtime_error("invalid numerical field");
        return std::stoi(s);
    };
    if (line() != "B" || !line().empty()) throw std::runtime_error("invalid CXT header");
    int n = number(), m = number();
    if (!n || !m || n > 50000 || m > 4096 || n * m > 16000000 || !line().empty())
        throw std::runtime_error("unsupported CXT dimensions");
    for (int i = 0; i < n + m; ++i) line();
    Rows rows(n);
    for (auto& row : rows) {
        row = line();
        if (row.size() != size_t(m) || row.find_first_not_of("X.") != std::string::npos)
            throw std::runtime_error("invalid incidence row");
    }
    if (std::cin.peek() != EOF) throw std::runtime_error("trailing data");
    return rows;
}

template<class Run>
static void measure(Run run) {
    using Clock = std::chrono::steady_clock;
    Counts expected = run();
    int batch = 1;
    auto time_batch = [&] {
        auto start = Clock::now();
        for (int i = 0; i < batch; ++i)
            if (run() != expected) throw std::runtime_error("nonrepeatable counts");
        return std::chrono::duration<double, std::milli>(Clock::now() - start).count();
    };
    while (time_batch() < 1.0 && batch < 65536) batch *= 2;
    std::array<double, 7> samples{};
    for (double& ms : samples) ms = time_batch() / batch;
    auto sorted = samples;
    std::sort(sorted.begin(), sorted.end());
    std::cout << std::setprecision(10) << expected.first << ',';
    if (expected.second >= 0) std::cout << expected.second;
    std::cout << ',' << batch << ',' << sorted[samples.size() / 2];
    for (double ms : samples) std::cout << ',' << ms;
    std::cout << '\n';
}

// Link instead of BicsUtils.cpp; no output file or formatting in timed trials.
void printBic(const pbic_t&, const col_t) { ++g_cont; }

static void inclose(const Rows& rows) {
    const row_t n = rows.size();
    const col_t m = rows.front().size();
    auto incidence = std::make_unique<data_t[]>(n * m);
    std::vector<data_t*> matrix(n);
    for (int i = 0; i < n; ++i) {
        matrix[i] = incidence.get() + i * m;
        for (int j = 0; j < m; ++j) matrix[i][j] = rows[i][j] == 'X';
    }
    measure([&]() -> Counts {
        g_cont = 0;
        runInClose(matrix.data(), n, m, 0, 0);
        delete[] g_RW;
        g_RW = nullptr;
        return {g_cont, -1};
    });
}

static void fca4j(const Rows& rows, bool csr) {
    int n = rows.size(), m = rows.front().size();
    std::unique_ptr<BinaryContext, decltype(&ctx_free)> ctx(ctx_create(n, m, ""), ctx_free);
    for (int i = 0; i < n; ++i)
        for (int j = 0; j < m; ++j)
            if (rows[i][j] == 'X') ctx_set(ctx.get(), i, j, true);
    auto build = csr ? run_latticecbo_csr_flat : run_addextent_flat;
    measure([&]() -> Counts {
        int len = 0;
        std::unique_ptr<int[], decltype(&std::free)> flat(build(ctx.get(), &len), std::free);
        // Reduced object and attribute labels partition the two input domains.
        if (!flat || len < 2 || flat[0] < 1 || flat[1] < 0 ||
            len != 2 + 2LL * flat[0] + 2LL * flat[1] + n + m)
            throw std::runtime_error("bad flat lattice length");
        return {flat[0], flat[1]};
    });
}

int main(int argc, char** argv) try {
    if (argc != 2) return 2;
    const std::string method = argv[1];
    if (method == "inclose5") inclose(read_cxt());
    else if (method == "latticecbo" || method == "addextent") {
        if (setenv("FCA4J_THREADS", "1", 1) || setenv("FCA4J_PROFILE", "0", 1)) return 2;
        fca4j(read_cxt(), method == "latticecbo");
    } else return 2;
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
