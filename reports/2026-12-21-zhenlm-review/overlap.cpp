// Compare fixed, non-overlapping validation anchors to every position inside each
// train shard. The four-token key only filters candidates. A hit requires a full
// byte-for-byte match of all 64 uint16 tokens. No model output or text is stored.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <vector>

using Token = uint16_t;
using Tokens = std::vector<Token>;
constexpr size_t width = 64;
constexpr unsigned bits = 22;
struct Anchor { int split; size_t pos; };
const std::string dir[] = {"data/shards", "data/shards-zhenlm-140m-30b-v2"};
const std::string label[] = {"3B","30B"};

uint64_t key(const Token* p) {
    uint64_t k;
    std::memcpy(&k, p, sizeof(k));
    return k;
}
size_t slot(uint64_t k) {
    return (k * 0x9e3779b97f4a7c15ULL) >> (64 - bits);
}

int main(int argc, char** argv) {
    std::array<Tokens, 2> val;
    std::array<unsigned char, 1 << (bits-3)> filter{};
    std::unordered_multimap<uint64_t, Anchor> index;
    for (int j = 0; j < 2; ++j) {
        std::ifstream f(dir[j]+"/val.bin", std::ios::binary | std::ios::ate);
        if (!f || f.tellg() != 8000000) throw std::runtime_error("Unexpected val file");
        auto& v = val[j];
        v.resize(4000000);
        f.seekg(0);
        if (!f.read(reinterpret_cast<char*>(v.data()), v.size()*2)) throw std::runtime_error("Read failed");
        auto before = index.size();
        for (size_t p=0; p+width<=v.size(); p+=width) {
            if (std::find(v.begin()+p,v.begin()+p+width,0) != v.begin()+p+width) continue;
            auto k = key(&v[p]), s = slot(k);
            filter[s>>3] |= 1u<<(s&7);
            index.emplace(k, Anchor{j,p});
        }
        std::cerr << label[j] << " eligible " << index.size()-before << std::endl;
    }
    if (argc < 2) throw std::runtime_error("Pass train shard paths in order");
    std::cout << "train,val,val_offset,shard,first_offset\n";
    constexpr size_t chunk = 1<<22;
    Tokens data(chunk+width);
    for (int j=0; j<2; ++j) {
        auto pending = index;
        size_t scanned = 0;
        for (int a=1; a<argc; ++a) {
            std::string path = argv[a];
            if (path.rfind(dir[j]+"/",0)!=0) continue;
            std::ifstream f(path, std::ios::binary);
            if (!f) throw std::runtime_error("Cannot read "+path);
            size_t left=0, off=0;
            while (f.read(reinterpret_cast<char*>(&data[left]),2*chunk) || f.gcount()) {
                size_t n = left+f.gcount()/2;
                size_t count = n < width ? 0 : n-width+1;
                for (size_t i=0; i<count; ++i) {
                    auto k = key(&data[i]), s=slot(k);
                    if (!(filter[s>>3] & (1u<<(s&7)))) continue;
                    auto [it,last] = pending.equal_range(k);
                    while(it != last) {
                        auto [v,p] = it->second;
                        if (!std::memcmp(&val[v][p], &data[i], 2*width)) {
                            std::cout << label[j] << ',' << label[v] << ',' << p << ','
                                      << path.substr(dir[j].size()+1) << ',' << off+i << '\n';
                            it = pending.erase(it);
                        } else ++it;
                    }
                }
                off += count;
                left = n - count;
                std::memmove(data.data(), &data[count], 2*left);
            }
            if (!f.eof()) throw std::runtime_error("Read failed "+path);
            scanned += off+left;
        }
        std::cerr << label[j] << " train tokens " << scanned << " hits " << index.size()-pending.size() << std::endl;
        if (scanned != (j ? 30000000000ULL : 3000000000ULL)) throw std::runtime_error("Incomplete shard list");
    }
}
