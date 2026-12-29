#include "reference.hpp"
#include "frontier.hpp"
#include <random>

// Independent oracle: close by all intersections of input rows; transitive reduction
// by definition, without using any tested search tree or neighbor procedure.
template<class M> void check(int m, const std::vector<M>& rows) {
    std::vector<M> expected{low<M>(m)};
    for (M r : rows) {
        auto n = expected.size();
        for (size_t i = 0; i < n; ++i) expected.push_back(expected[i] & r);
        std::sort(expected.begin(), expected.end());
        expected.erase(std::unique(expected.begin(), expected.end()), expected.end());
    }
    std::vector<Edge> links;
    for (unsigned i = 0; i < expected.size(); ++i) for (unsigned j = i+1; j < expected.size(); ++j) {
        M a = expected[i], b = expected[j];
        if ((a & b) != a) continue;
        bool cover = true;
        for (unsigned k = i+1; k < j; ++k)
            if ((a & expected[k]) == a && (b & expected[k]) == expected[k]) cover = false;
        if (cover) links.emplace_back(i,j);
    }
    auto test = [&](auto tag) {
        Context<M, decltype(tag)> c(m, rows);
        auto equal = [&](auto actual, const char* method, auto& wanted) {
            std::sort(actual.begin(), actual.end());
            if (actual != wanted) throw std::runtime_error(std::string(method) + " failed on " +
                std::to_string(rows.size()) + "x" + std::to_string(m));
        };
        equal(next_closure(c), "NextClosure", expected);
        equal(fcbo(c), "FCbO", expected);
        equal(inclose(c), "InClose", expected);
        equal(lindig(c, expected), "Lindig", links);
        equal(bordat(c, expected), "Bordat", links);
        equal(frontier(c), "Frontier", expected);
        if constexpr (std::is_same_v<M,Word> && std::is_same_v<decltype(tag),Word>) {
            equal(sparse_frontier(c), "Terminal projection", expected);
            if (m>=6 && m<=22) {
                Word free=0;
                for (auto r:rows) if (std::has_single_bit(c.all^r)) free|=c.all^r;
                if (std::popcount(free)>=6) equal(hole_lanes(c,free), "Hole lanes", expected);
            }
            equal(table_frontier<false>(c), "Packed meet", expected);
            if (m<=32) equal(table_frontier<true>(c), "Paired meet", expected);
            if (m<=32 && rows.size()<=50) equal(table_frontier<true,10,5>(c), "Wide meet", expected);
        }
        equal(covers(c, expected), "Covers", links);
    };
    if (rows.size() <= 64) test(Word{});
    test(Blocks{});
}

int main() {
    unsigned cases = 0;
    for (int n = 0; n <= 4; ++n) for (int m = 0; m <= 4; ++m) {
        for (unsigned x = 0; x < (1u << (n*m)); ++x) {
            std::vector<Word> rows(n);
            for (int i = 0; i < n; ++i) rows[i] = (x >> (i*m)) & low<Word>(m);
            check(m, rows);
            ++cases;
        }
    }
    std::mt19937_64 rng(20251219);
    for (int m : {1, 8, 63, 64, 65, 95, 127, 128}) for (int n : {1, 8, 64, 65, 130, 321, 577}) {
        for (int t=0; t<8; ++t) {
            std::vector<Wide> rows(n);
            for (int i=0; i<n; ++i) rows[i] = i < 7 ? ((Wide(rng()) << 64) | rng()) & low<Wide>(m) : rows[rng()%7];
            check(m, rows);
            ++cases;
        }
    }
    for (unsigned m : {15,20,32,40,64}) {
        // Dense suffix kernels, including all-present rows and duplicate columns.
        for (unsigned t=0;t<20;++t) {
            std::vector<Word> rows(50);
            for (int i=0;i<50;++i) rows[i]=i<7? (rng()|rng())&low<Word>(m) : rows[i%7];
            check(m,rows); ++cases;
        }
    }
    // Exceed the register-sized order solver, with and without duplicate rows.
    for (int repeat : {1,12,90}) {
        std::vector<Word> v;
        for (int i=0;i<7;++i) for (int j=0;j<repeat;++j) v.push_back(127^(1u<<i));
        check(7,v); ++cases;
    }
    check<Word>(6,{62,61,59,55,47,31}); ++cases;
    check<Word>(7,{62,61,59,55,47,31,63}); ++cases;
    // Six singleton holes plus multi-hole generators enabled on different lanes.
    for (int t=0;t<16;++t) {
        std::vector<Word> rows{254,253,251,247,239,223};
        for (int i=0;i<10;++i) rows.push_back(rng()&255);
        check(8, rows); ++cases;
    }
    std::cout << cases << " exact concept and Hasse tests passed\n";
}
