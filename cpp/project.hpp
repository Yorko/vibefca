#pragma once
#include "kernels.hpp"
#include <numeric>

// Group equal high-support prefixes in the same extent words. Rare attributes
// are searched first; translate the returned intents back to original IDs.
template<class M> std::vector<M> ranked_frontier(const Context<M,Blocks>& c) {
    std::vector<unsigned> order(c.m),counts(c.m);
    std::iota(order.begin(),order.end(),0);
    for (unsigned i:order) for (unsigned k=0;k<c.stride;++k)
        counts[i]+=std::popcount(c.cols[i*c.stride+k]);
    std::stable_sort(order.begin(),order.end(),[&](unsigned i,unsigned j){return counts[i]<counts[j];});
    std::array<M,128> ranked;
    for (unsigned i=0;i<c.m;++i) ranked[order[i]]=M(1)<<i;
    auto r=c.rows;
    for (M& row:r) {
        M b=0;
        for (M z=row;z;z&=z-1) b|=ranked[first(z)];
        row=b;
    }
    std::sort(r.begin(),r.end());
    r.erase(std::unique(r.begin(),r.end()),r.end());
    std::vector<M> out;
    if constexpr (std::is_same_v<M,Word>) {
        if (r.size()<=64) out=table_frontier<false>(Context<Word,Word>(c.m,r));
        else out=inherited_frontier(Context<M,Blocks>(c.m,r));
    } else out=inherited_frontier(Context<M,Blocks>(c.m,r));
    for (M& b:out) {
        M x=0;
        for (M z=b;z;z&=z-1) x|=M(1)<<order[first(z)];
        b=x;
    }
    return out;
}
