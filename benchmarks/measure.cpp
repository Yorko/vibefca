#include "reference.hpp"
#include "frontier.hpp"
#include <charconv>
#include <chrono>
#include <fstream>
#include <functional>
#include <numeric>
#include <random>
#include <string>

using Clock = std::chrono::steady_clock;
using namespace std;

struct Matrix { unsigned m; vector<Wide> rows; };

Matrix read_cxt(const string& path) {
    ifstream stream(path);
    auto line=[&]() {
        string s;
        if(!getline(stream,s)) throw runtime_error("truncated CXT");
        if(!s.empty() && s.back()=='\r') s.pop_back();
        return s;
    };
    auto number=[&](unsigned bound) {
        auto s=line(); unsigned v=0;
        auto [p,ec]=from_chars(s.data(),s.data()+s.size(),v);
        if(ec!=errc{} || p!=s.data()+s.size() || v>bound) throw runtime_error("invalid or unsupported CXT size");
        return v;
    };
    if(line()!="B") throw runtime_error("not a Burmeister CXT");
    line();
    unsigned n=number(1000000), m=number(128);
    if(!line().empty()) throw runtime_error("expected blank line");
    for(unsigned i=0;i<n+m;++i) line();
    Matrix a{m,vector<Wide>(n)};
    for(auto& row:a.rows) {
        auto s=line();
        if(s.size()!=m || s.find_first_not_of("Xx.")!=string::npos) throw runtime_error("invalid row");
        for(unsigned j=0;j<m;++j) if(s[j]!='.') row |= Wide(1)<<j;
    }
    string trailing;
    while(getline(stream,trailing)) if(trailing.find_first_not_of("\r\n")!=string::npos) throw runtime_error("extra records");
    return a;
}

template<class M> struct Graph {
    vector<M> nodes;
    vector<Edge> edges;
    void canonicalize() {
        if (nodes.size()>=~0u) throw length_error("too many concepts for 32-bit IDs");
        vector<unsigned> order(nodes.size()), ids(nodes.size());
        iota(order.begin(),order.end(),0u);
        sort(order.begin(),order.end(),[&](auto i,auto j){return nodes[i]<nodes[j];});
        vector<M> sorted;
        for (auto i:order) { ids[i]=sorted.size(); sorted.push_back(nodes[i]); }
        nodes.swap(sorted);
        for (auto& [a,b]:edges) { a=ids.at(a); b=ids.at(b); }
        sort(edges.begin(),edges.end());
        if (adjacent_find(nodes.begin(),nodes.end())!=nodes.end() || adjacent_find(edges.begin(),edges.end())!=edges.end())
            throw logic_error("duplicate node/edge");
    }
};

// Compiler barrier on both complete buffers, even for tiny contexts. Include destruction.
template<class M> void consume(const Graph<M>& g) {
    asm volatile("" : : "g"(g.nodes.data()),"g"(g.nodes.size()),"g"(g.edges.data()),"g"(g.edges.size()) : "memory");
}

template<class M,class E> void run(const Context<M,E>& c,const string& mode,const string& path) {
    using G=Graph<M>;
    if(mode=="dump") {
        auto v=frontier(c);
        auto edges=covers(c,v);
        for(unsigned i=0;i<v.size();++i) {
            cout<<"intent "<<i;
            for(M b=v[i];b;b&=b-1) cout<<' '<<first(b);
            cout<<'\n';
        }
        for(auto [a,b]:edges) cout<<"edge "<<a<<' '<<b<<'\n';
        return;
    }
    vector<pair<string,function<G()>>> jobs;
    jobs.emplace_back("inclose",[&](){return G{inclose(c),{}};});
    jobs.emplace_back("fcbo",[&](){return G{fcbo(c),{}};});
    jobs.emplace_back("next",[&](){return G{next_closure(c),{}};});
    jobs.emplace_back("frontier",[&](){return G{frontier(c),{}};});
    // Charge enumeration, indexing and edges to every lattice pipeline.
    const auto enum_count=jobs.size();
    for(unsigned i=0;i<3;++i) {
        for(bool direct:{false,true}) {
            jobs.emplace_back(jobs[i].first+(direct?"_bordat":"_lindig"),[&,i,direct](){
                G g=jobs[i].second();
                g.edges=direct?bordat(c,g.nodes):lindig(c,g.nodes);
                return g;
            });
        }
    }
    jobs.emplace_back("sieve",[&](){G g=jobs[3].second(); g.edges=covers(c,g.nodes); return g;});
    if (mode=="enum") jobs.resize(enum_count);
    G oracle;
    vector<size_t> batch(jobs.size(),1);
    auto sample=[&](size_t i) {
        auto start=Clock::now();
        for(size_t q=0;q<batch[i];++q) consume(jobs[i].second());
        return chrono::duration<double,nano>(Clock::now()-start).count()/batch[i];
    };
    for(unsigned i=0;i<jobs.size();++i) {
        auto& [name,call]=jobs[i];
        if (mode=="pilot" && i>enum_count && name!="sieve") continue;
        G g=call();
        g.canonicalize();
        if(!i) oracle.nodes=g.nodes;
        if(i==enum_count) oracle.edges=g.edges;
        if(g.nodes!=oracle.nodes || (i>=enum_count && g.edges!=oracle.edges))
            throw logic_error(name+" exact output mismatch");
        double t=sample(i);
        while(t*batch[i]<250000 && batch[i]<65536) { batch[i]*=2; t=sample(i); }
        if(mode=="pilot") cout<<path<<','<<name<<','<<g.nodes.size()<<','<<g.edges.size()<<','<<t<<endl;
    }
    if(mode=="pilot") return;
    vector<unsigned> order(jobs.size());
    iota(order.begin(),order.end(),0u);
    uint32_t seed=mode=="confirm"?9319:843;
    for(unsigned char ch:path) seed=seed*16777619u ^ ch;
    mt19937 rng(seed);
    unsigned repetitions=mode=="confirm"?11:3;
    for(unsigned round=0;round<repetitions;++round) {
        shuffle(order.begin(),order.end(),rng);
        for(auto i:order) {
            double ns=sample(i);
            cout<<path<<','<<jobs[i].first<<','<<oracle.nodes.size()<<','<<oracle.edges.size()<<','
                <<round<<','<<batch[i]<<','<<ns<<'\n';
        }
    }
    cout.flush();
}

int main(int argc,char** argv) {
    if(argc<3 || (string(argv[1])!="enum" && string(argv[1])!="dump" && string(argv[1])!="pilot" && string(argv[1])!="tune" && string(argv[1])!="confirm")) {
        cerr<<"usage: fca dump|pilot|enum|tune|confirm FILE.cxt ...\n"; return 2;
    }
    cout.precision(12);
    for(int i=2;i<argc;++i) try {
        auto a=read_cxt(argv[i]);
        auto dispatch=[&](auto mask,auto extent) {
            using M=decltype(mask);
            vector<M> rows(a.rows.begin(),a.rows.end());
            Context<M,decltype(extent)> c(a.m,rows);
            run(c,argv[1],argv[i]);
        };
        if(a.m<=64 && a.rows.size()<=64) dispatch(Word{},Word{});
        else if(a.m<=64) dispatch(Word{},Blocks{});
        else if(a.rows.size()<=64) dispatch(Wide{},Word{});
        else dispatch(Wide{},Blocks{});
    } catch(const exception& e) { cerr<<argv[i]<<": "<<e.what()<<'\n'; return 1; }
}
