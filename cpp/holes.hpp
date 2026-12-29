#pragma once
#include "reference.hpp"

// A closed intent's complement is a union of row holes. Pack assignments of
// six freely deletable attributes into the 64 lanes of one word. Each other
// hole is a union generator enabled only in lanes covering its free part.
inline std::vector<Word> hole_lanes(const Context<Word,Word>& c,Word singletons) {
    if (c.m>22 || (singletons & ~c.all) || std::popcount(singletons)<6)
        throw std::invalid_argument("expected six free coordinates and at most 22 columns");
    Word lane_bit[6],allow[6];
    Word p=0;
    for (unsigned i=0;i<6;++i) {
        lane_bit[i]=bit(singletons); p|=lane_bit[i]; singletons^=lane_bit[i];
        allow[i]=0;
        for (unsigned t=0;t<64;++t) if (t&(1u<<i)) allow[i]|=Word(1)<<t;
    }
    Word decode[64]{};
    for (unsigned t=1;t<64;++t) decode[t]=decode[t&(t-1)] | lane_bit[first(t)];
    unsigned rank[64]{}, d=0;
    for (Word r=c.all^p;r;r&=r-1) rank[first(r)]=1u<<d++;
    std::vector<Word> lanes(1u<<d);
    struct Cell { unsigned code; Word holes; };
    std::vector<Cell> active;
    active.reserve(lanes.size());
    active.push_back({0,0}); lanes[0]=~Word(0);
    auto add=[&](Word h, Word enabled) {
        unsigned code=0;
        for (Word r=h;r;r&=r-1) code|=rank[first(r)];
        size_t n=active.size();
        for (size_t i=0;i<n;++i) {
            auto a=active[i];
            unsigned dest=a.code|code;
            if (dest==a.code) continue;
            Word mask=lanes[a.code] & enabled;
            if (!mask) continue;
            if (!lanes[dest]) active.push_back({dest,a.holes|h});
            lanes[dest]|=mask;
        }
    };
    // Defer the remaining independent generators to keep the active list short.
    for (Word row:c.rows) {
        Word h=c.all^row;
        if (!(h&~p) || !(h&(h-1))) continue;
        Word enabled=~Word(0);
        for (unsigned i=0;i<6;++i) if (h&lane_bit[i]) enabled&=allow[i];
        add(h&~p,enabled);
    }
    for (;singletons;singletons&=singletons-1) add(bit(singletons),~Word(0));
    size_t n=0;
    for (auto a:active) n+=std::popcount(lanes[a.code]);
    std::vector<Word> out;
    out.reserve(n);
    for (auto a:active) for (Word w=lanes[a.code];w;w&=w-1)
        out.push_back(c.all^(a.holes|decode[first(w)]));
    return out;
}
