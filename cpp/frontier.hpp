#pragma once
#include "project.hpp"
#include "holes.hpp"

// Lazy sparse traversal. X holds excluded earlier attributes, S the live
// suffix, B the known part of the intent. A failed j implies an older
// blocker throughout this subtree and is redundant for all later siblings.
template<class M> std::vector<M> sparse_frontier(const Context<M,Word>& c) {
    std::vector<M> out;
    out.reserve(64);
    if (!c.root) return {c.all};
    if (std::find(c.rows.begin(),c.rows.end(),c.all)==c.rows.end()) out.push_back(c.all);
    Word singles=0, pairs[64]{};
    // Work in the projected context: only an extent of three or more
    // objects can require recursion. Pairs and singletons are pooled globally.
    auto visit=[&](auto&& self,Word e,M b,M s,M x)->void {
        while (s) {
            M j=bit(s); s^=j;
            Word f=e & c.cols[first(j)];
            if (!f) continue;
            if (f==e) { b|=j; continue; }
            Word z=f&(f-1);
            // A size-one extent cannot block any larger projection. Collect it
            // by object ID, regardless of which sibling reached it first.
            if (!z) { singles|=f; continue; }
            if (!(z&(z-1))) { pairs[first(f)]|=z; continue; }
            M a=c.rows[first(f)];
            Word tail=z&(z-1);
            if (!(tail&(tail-1))) {
                // The three pair meets determine the triple meet and every
                // possible proper closed subextent. Noncanonical triples are
                // already handled elsewhere; proper pairs are deduplicated.
                unsigned p=first(f),q=first(z),r=first(tail);
                M u=a,v=c.rows[q],w=c.rows[r];
                M uv=u&v, uw=u&w, vw=v&w;
                a=uv&w;
                if (a&x) continue;
                out.push_back(a);
                if (uv!=a) pairs[p]|=bit(z);
                if (uw!=a) pairs[p]|=tail;
                if (vw!=a) pairs[q]|=tail;
                if (u!=a && uv==a && uw==a) singles|=bit(f);
                if (v!=a && uv==a && vw==a) singles|=bit(z);
                if (w!=a && uw==a && vw==a) singles|=tail;
            } else if (std::popcount(f)<=10) {
                M live=a;
                for (;z;z&=z-1) { M r=c.rows[first(z)]; a&=r; live|=r; }
                if (a & x) continue;
                M next=s & live & ~a;
                if (!next) out.push_back(a);
                else self(self,f,a,next,x&live);
            } else {
                M q=x & a;
                while (q && !c.contained(f,first(q))) q&=q-1;
                if (q) continue;
                if (!s) out.push_back(b|j);
                else self(self,f,b|j,s,x);
            }
            x|=j;
        }
        out.push_back(b);
    };
    visit(visit,c.root,0,c.all,0);
    for (unsigned i=0;i<c.rows.size();++i) for (Word w=pairs[i];w;w&=w-1) {
        M u=c.rows[i], v=c.rows[first(w)], a=u&v;
        out.push_back(a);
        if (a!=u) singles|=Word(1)<<i;
        if (a!=v) singles|=bit(w);
    }
    for (;singles;singles&=singles-1) out.push_back(c.rows[first(singles)]);
    return out;
}

template<class M,class E> std::vector<M> frontier(const Context<M,E>& c) {
    if constexpr (std::is_same_v<E,Blocks>) {
        if (c.m>=40 && c.stride>=2) return ranked_frontier(c);
        return inherited_frontier(c);
    } else {
        if constexpr (std::is_same_v<M,Word>) {
            if (c.m>=15 && c.rows.size()>=20) {
                unsigned ones=0;
                for (Word w:c.cols) ones+=std::popcount(w);
                auto cells=c.m*c.rows.size();
                if (ones*100>=80*cells && c.m<=22) {
                    Word free=0;
                    for (Word r:c.rows) if (std::has_single_bit(c.all^r)) free|=c.all^r;
                    if (std::popcount(free)>=6) return hole_lanes(c,free);
                }
                if (ones*100>=54*cells && c.m<=32 && c.rows.size()<=50 && ones*10<7*cells)
                    return table_frontier<true,10,5>(c);
                if (ones*100>=56*cells || (c.m>32 && ones*10>=4*cells)) {
                    if (c.m<=32 && ones*10<7*cells) return table_frontier<true>(c);
                    return table_frontier<false>(c);
                }
            }
        }
        return sparse_frontier(c);
    }
}

// A whole adjacency row fits in a register. Remove the proper supersets of
// every proper superset: exactly the non-cover comparable pairs disappear.
template<class M> std::vector<Edge> tiny_order(unsigned m,const std::vector<M>& v) {
    Word containing[128],above[64];
    std::fill_n(containing,m,0);
    for (unsigned i=0;i<v.size();++i)
        for (M r=v[i];r;r&=r-1) containing[first(r)]|=Word(1)<<i;
    for (unsigned i=0;i<v.size();++i) {
        Word s=low<Word>(v.size());
        for (M r=v[i];r;r&=r-1) s&=containing[first(r)];
        above[i]=s^(Word(1)<<i);
    }
    std::vector<Edge> edges;
    edges.reserve(3*v.size());
    for (unsigned i=0;i<v.size();++i) {
        Word neighbors=above[i];
        for (Word w=neighbors;w;w&=w-1) neighbors&=~above[first(w)];
        for (;neighbors;neighbors&=neighbors-1) edges.emplace_back(i,first(neighbors));
    }
    return edges;
}

// The upper neighbors of B are B minus the minimal nonempty gaps B\row.
// Singleton gaps dominate every larger gap meeting them, so all remaining
// witnesses must contain every singleton bit, here called 'fixed'.
template<class M,class E> std::vector<Edge> covers(const Context<M,E>& c,const std::vector<M>& v) {
    if (v.size()<=64) return tiny_order(c.m,v);
    Index<M> index(v);
    std::vector<Edge> edges;
    edges.reserve(3*v.size());
    std::vector<M> gaps;
    for (unsigned i=0;i<v.size();++i) {
        M b=v[i],fixed=0;
        for (M r=b;r;r&=r-1) {
            M j=bit(r);
            unsigned id=index.find(b^j);
            if (id!=~0u) { edges.emplace_back(id,i); fixed|=j; }
        }
        M rest=b^fixed;
        M t=rest&(rest-1);
        if (!t) continue;
        if (!(t & (t-1))) {
            unsigned id=index.find(fixed);
            if (id!=~0u) edges.emplace_back(id,i);
            continue;
        }
        if constexpr (std::is_same_v<E,Word>) {
            // Retain one witness per maximal projection (dual Lindig test).
            Word possible=c.extent(fixed) & ~c.extent(b);
            for (Word w=possible;w;w&=w-1) {
                M y=b & c.rows[first(w)];
                if (c.extent(y) & (possible ^ bit(w))) possible^=bit(w);
                else edges.emplace_back(index.at(y),i);
            }
        } else {
            // On tall contexts maintain the inclusion-minimal gaps directly.
            gaps.clear();
            auto insert=[&](M d) {
                if (!d) return;
                for (auto g:gaps) if ((g&d)==g) return;
                size_t keep=0;
                for (auto g:gaps) if ((g&d)!=d) gaps[keep++]=g;
                gaps.resize(keep);
                gaps.push_back(d);
            };
            for (auto block:c.extent(fixed)) for (Word w=block.bits;w;w&=w-1)
                insert(rest & ~c.rows[block.index*64+first(w)]);
            for (M d:gaps) edges.emplace_back(index.at(b^d),i);
        }
    }
    return edges;
}
