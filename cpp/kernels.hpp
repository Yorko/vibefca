#pragma once
#include "reference.hpp"

// One entry encodes the attributes common to the selected rows. For a
// <=32-column mixed-density context, it also encodes common *absences*.
// One reduction computes both a closure and a live-suffix filter. Larger
// groups cost exponentially more table preparation but use fewer reads.
template<bool Paired,unsigned Bits=8,unsigned Groups=8> std::vector<Word> table_frontier(const Context<Word,Word>& c) {
    if (Paired && c.m>32) throw std::invalid_argument("paired meet supports at most 32 attributes");
    if (c.rows.size()>Bits*Groups) throw std::invalid_argument("insufficient meet table");
    Word table[Groups][1u<<Bits];
    for (unsigned k=0;k<Groups;++k) {
        table[k][0]=Paired ? c.all|(c.all<<32) : c.all;
        for (unsigned i=0;i<Bits;++i) {
            unsigned g=Bits*k+i;
            Word row=g<c.rows.size()?c.rows[g]:c.all;
            if (Paired) row|=(c.all^row)<<32;
            for (unsigned x=0;x<(1u<<i);++x) table[k][x+(1u<<i)]=table[k][x]&row;
        }
    }
    auto meet=[&](Word f) {
        Word v=~Word(0);
        for (unsigned k=0;k<Groups;++k) { v&=table[k][f&((1u<<Bits)-1)]; f>>=Bits; }
        return v;
    };
    std::vector<Word> out;
    out.reserve(64);
    struct State { Word e,b,s; };
    // Each descent leaves at most m-1, m-2, ... unvisited siblings.
    State todo[2+64*63/2];
    Word start=meet(c.root)&c.all;
    todo[0]={c.root,start,c.all^start};
    unsigned size=1;
    while (size) {
        auto [e,b,s]=todo[--size];
        out.push_back(b);
        while (s) {
            Word j=bit(s); s^=j;
            Word f=e & c.cols[first(j)];
            Word pair=meet(f), a=pair & c.all;
            Word next=s & ~a;
            if (Paired) next&=~(pair>>32);
            // Compact siblings in place: an inadmissible trial never advances
            // the write head. It is safe to overwrite the unused last slot.
            todo[size]={f,a,next};
            bool canonical=!((a^b)&(j-1));
            size+=canonical && (!Paired || f!=0);
        }
    }
    if (Paired && c.root && std::find(c.rows.begin(),c.rows.end(),c.all)==c.rows.end()) out.push_back(c.all);
    return out;
}

// Descending siblings inherit conditional rejection reasons. A witness k
// means j implies k below the scope in which it was discovered.
template<class M> std::vector<M> inherited_frontier(const Context<M,Blocks>& c) {
    std::vector<M> out;
    out.reserve(64);
    std::array<Blocks,128> work;
    std::array<M,128> reason{};
    auto go=[&](auto&& self,const Blocks& e,M b,M s,unsigned depth)->void {
        out.push_back(b);
        M suffix=0,dirty=0;
        while (s) {
            unsigned i=last(s);
            M j=M(1)<<i;
            s^=j;
            if (reason[i] & ~b) { suffix|=j; continue; }
            auto& f=work[depth];
            c.intersect(e,i,f);
            if (f.empty()) continue;
            M a,live=c.all;
            if (f.size()==1 && std::popcount(f.front().bits)<=6) {
                a=c.all; live=0;
                const auto row=c.rows.data()+f.front().index*64;
                for (Word z=f.front().bits;z;z&=z-1) {
                    M r=row[first(z)]; a&=r; live|=r;
                }
            } else a=c.intent(f,b|j);
            M failed=(a^b)&(j-1);
            if (failed) {
                // Never overwrite inherited reasons. A satisfied one may lose
                // pruning opportunities, but the ordinary test still applies.
                if (!reason[i]) { reason[i]=bit(failed); dirty|=j; }
            } else {
                M next=suffix & live & ~a;
                if (next) self(self,f,a,next,depth+1);
                else out.push_back(a);
            }
            suffix|=j;
        }
        for (;dirty;dirty&=dirty-1) reason[first(dirty)]=0;
    };
    M b=c.intent(c.root);
    go(go,c.root,b,c.all^b,0);
    if (std::find(c.rows.begin(),c.rows.end(),c.all)==c.rows.end() && !c.rows.empty()) out.push_back(c.all);
    return out;
}
