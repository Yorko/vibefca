#pragma once
#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <utility>
#include <type_traits>
#include <vector>

using Word = uint64_t;
using Wide = __uint128_t;
using Edge = std::pair<unsigned, unsigned>; // smaller intent -> larger intent
struct Block { unsigned index; Word bits; };
using Blocks = std::vector<Block>;

template<class M> M low(unsigned n) { return n == 8*sizeof(M) ? ~M(0) : (M(1)<<n)-1; }
template<class M> M bit(M x) { return x & -x; }
template<class M> unsigned first(M x) {
    if constexpr (sizeof(M)>8) if (!Word(x)) return 64 + std::countr_zero(Word(x>>64));
    return std::countr_zero(Word(x));
}
template<class M> unsigned last(M x) {
    if constexpr (sizeof(M)>8) if (x>>64) return 127 - std::countl_zero(Word(x>>64));
    return 63 - std::countl_zero(Word(x));
}
inline bool empty_extent(Word x) { return !x; }
inline bool empty_extent(const Blocks& x) { return x.empty(); }

template<class M, class E> struct Context {
    unsigned m;
    M all;
    std::vector<M> rows;
    std::vector<Word> cols;
    E root{};
    unsigned stride;
    Context(unsigned width, const std::vector<M>& data): m(width), all(0), rows(data),
        stride((data.size()+63)/64) {
        if (m>8*sizeof(M) || data.size()>1000000 || (std::is_same_v<E,Word> && data.size()>64))
            throw std::length_error("unsupported context dimensions");
        all=low<M>(width);
        for (M r:data) if (r & ~all) throw std::invalid_argument("row outside attribute domain");
        cols.resize(m*stride);
        for (unsigned i=0; i<data.size(); ++i)
            for (M r=data[i];r;r&=r-1) cols[first(r)*stride+i/64] |= Word(1)<<(i%64);
        if constexpr (std::is_same_v<E,Word>) root=low<Word>(data.size());
        else for (unsigned k=0;k<stride;++k)
            root.push_back({k,low<Word>(std::min<size_t>(64,data.size()-64*k))});
    }
    void intersect(const E& e, unsigned j, E& f) const {
        if constexpr (std::is_same_v<E,Word>) f=e & cols[j];
        else {
            f.clear();
            if (e.empty()) return;
            auto c=cols.data()+j*stride;
            for (auto b:e) if (Word w=b.bits & c[b.index]) f.push_back({b.index,w});
        }
    }
    bool contained(const E& e, unsigned j) const {
        if constexpr (std::is_same_v<E,Word>) return !(e & ~cols[j]);
        else {
            if (e.empty()) return true;
            auto c=cols.data()+j*stride;
            for (auto b:e) if (b.bits & ~c[b.index]) return false;
            return true;
        }
    }
    E extent(M b) const {
        E e=root, f;
        for (;b && !empty_extent(e);b&=b-1) {
            intersect(e,first(b),f);
            std::swap(e,f);
        }
        return e;
    }
    // `known` is a lower bound, so the meet can stop as soon as it is attained.
    M intent(const E& e, M known=0) const {
        M x=all;
        if constexpr (std::is_same_v<E,Word>) {
            for (Word w=e;w && x!=known;w&=w-1) x &= rows[first(w)];
        } else for (auto b:e) {
            for (Word w=b.bits;w;w&=w-1) {
                x &= rows[b.index*64+first(w)];
                if (x==known) return x;
            }
        }
        return x;
    }
};

template<class M, class E> std::vector<M> next_closure(const Context<M,E>& c) {
    std::vector<M> out;
    out.reserve(64);
    M b=c.intent(c.root);
    for (;;) {
        out.push_back(b);
        if (b==c.all) return out;
        for (M rest=c.all^b;rest; ) {
            M j=M(1)<<last(rest), prefix=j-1;
            M seed=(b & prefix) | j;
            M a=c.intent(c.extent(seed),seed);
            if (!((a^b)&prefix)) { b=a; break; }
            rest^=j;
        }
    }
}

// FCbO, descending sibling order so all higher-index failure sets are
// available before descent. Restore the parent's table on return.
template<class M, class E> std::vector<M> fcbo(const Context<M,E>& c) {
    std::vector<M> out;
    out.reserve(64);
    std::array<M,128> dead{};
    auto visit=[&](auto&& self, const E& e, M b, M rest)->void {
        out.push_back(b);
        std::array<M,128> saved;
        M changed=0;
        E f;
        for (M r=rest & ~b;r;) {
            unsigned i=last(r);
            M j=M(1)<<i;
            r^=j;
            if (dead[i] & ~b) continue;
            c.intersect(e,i,f);
            M a=c.intent(f,b|j), fail=(a & ~b) & (j-1);
            if (fail) { changed|=j; saved[i]=dead[i]; dead[i]=fail; }
            else self(self,f,a,c.all & ~(j|(j-1)));
        }
        for (;changed;changed&=changed-1) dead[first(changed)]=saved[first(changed)];
    };
    visit(visit,c.root,c.intent(c.root),c.all);
    return out;
}

// Vertical In-Close style search with inherited failure and empty-column
// masks. Queue canonical projections until the parent's intent is complete.
template<class M, class E> std::vector<M> inclose(const Context<M,E>& c) {
    std::vector<M> out;
    out.reserve(64);
    bool bottom=false;
    auto visit=[&](auto&& self, const E& e, M b, M blocked, M prefix)->void {
        std::conditional_t<std::is_same_v<E,Word>,std::array<Word,128>,std::vector<Blocks>> children;
        M pending=0;
        unsigned count=0;
        E f;
        for (M r=c.all & ~(prefix|b|blocked);r;r&=r-1) {
            M j=bit(r);
            c.intersect(e,first(j),f);
            if (empty_extent(f)) { blocked|=j; bottom=true; continue; }
            if (c.contained(e,first(j))) { b|=j; continue; }
            M earlier=(j-1)&~(b|blocked);
            while (earlier && !c.contained(f,first(earlier))) earlier&=earlier-1;
            if (!earlier) {
                pending|=j;
                if constexpr (std::is_same_v<E,Word>) children[count++]=f;
                else children.push_back(std::move(f));
            }
            else if (earlier & prefix) blocked|=j;
        }
        out.push_back(b);
        for (unsigned i=0;pending;pending&=pending-1,++i) {
            M j=bit(pending);
            self(self,children[i],b|j,blocked,j|(j-1));
        }
    };
    if (empty_extent(c.root)) return {c.all};
    visit(visit,c.root,0,0,0);
    if (bottom) out.push_back(c.all);
    return out;
}

// Collision-resolving table shared by both order builders. No sentinel intent.
template<class M> struct Index {
    const std::vector<M>& nodes;
    std::vector<unsigned> slots;
    size_t start(M b) const {
        Word z=Word(b);
        if constexpr (sizeof(M)>8) z ^= std::rotl(Word(b>>64),27);
        z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
        z=(z^(z>>27))*0x94d049bb133111ebULL;
        return (z^(z>>31)) & (slots.size()-1);
    }
    explicit Index(const std::vector<M>& v):nodes(v) {
        if (v.size()>=~0u) throw std::length_error("too many concepts for 32-bit IDs");
        slots.resize(std::bit_ceil(v.size()*2));
        for (unsigned i=0;i<v.size();++i) {
            size_t t=start(v[i]);
            while (slots[t]) t=(t+1)&(slots.size()-1);
            slots[t]=i+1;
        }
    }
    unsigned find(M b) const {
        size_t t=start(b);
        for (;slots[t];t=(t+1)&(slots.size()-1)) if (nodes[slots[t]-1]==b) return slots[t]-1;
        return ~0u;
    }
    unsigned at(M b) const {
        unsigned id=find(b);
        if (id==~0u) throw std::logic_error("closure missing from enumeration");
        return id;
    }
};

// Lindig's minimal-generator test on the attribute side (dual order).
template<class M,class E> std::vector<Edge> lindig(const Context<M,E>& c, const std::vector<M>& v) {
    Index<M> index(v);
    std::vector<Edge> edges;
    edges.reserve(3*v.size());
    E f;
    for (unsigned i=0;i<v.size();++i) {
        M b=v[i], candidates=c.all^b;
        auto e=c.extent(b);
        for (M r=candidates;r;r&=r-1) {
            M j=bit(r);
            c.intersect(e,first(j),f);
            M a=c.intent(f,b|j);
            if (a & (candidates^j)) candidates^=j;
            else edges.emplace_back(i,index.at(a));
        }
    }
    return edges;
}

// Direct maximal intersections (Bordat). At a node e, retain a representative
// column for each maximal proper projection. f subset (e & col[k]) iff f
// subset col[k], since f itself is contained in e. Empty projections are legal.
template<class M,class E> std::vector<Edge> bordat(const Context<M,E>& c,const std::vector<M>& v) {
    Index<M> index(v);
    std::vector<Edge> edges;
    edges.reserve(3*v.size());
    std::array<E,128> keep;
    std::array<unsigned,128> label;
    E f;
    for (unsigned i=0;i<v.size();++i) {
        auto e=c.extent(v[i]);
        unsigned count=0;
        for (M r=c.all^v[i];r;r&=r-1) {
            unsigned j=first(r);
            c.intersect(e,j,f);
            unsigned k=0;
            while (k<count && !c.contained(f,label[k])) ++k;
            if (k<count) continue;
            for (k=0;k<count;) {
                if (c.contained(keep[k],j)) {
                    --count;
                    std::swap(keep[k],keep[count]);
                    label[k]=label[count];
                } else ++k;
            }
            label[count]=j;
            if constexpr (std::is_same_v<E,Word>) keep[count]=f;
            else keep[count].swap(f);
            ++count;
        }
        for (unsigned k=0;k<count;++k) {
            M closure=c.intent(keep[k],v[i]|(M(1)<<label[k]));
            edges.emplace_back(i,index.at(closure));
        }
    }
    return edges;
}
