// Match complete token sequences by indexing a two-token anchor per pattern.
#include <algorithm>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <unordered_map>
#include <vector>

using Word = uint32_t;
using Offset = uint64_t;
struct Pattern { std::vector<Word> words; size_t anchor; };
static Offset key(Word a, Word b) { return (Offset(a) << 32) | b; }
static size_t bucket(Word a, Word b) { return ((a * 1000003u) ^ b) & ((1u << 20) - 1); }

int main(int argc, char **argv) {
    if (argc != 6) return 1;
    std::ifstream dictionary(argv[1]), data(argv[2], std::ios::binary);
    if (!dictionary || !data) return 2;
    std::vector<Pattern> patterns;
    std::unordered_multimap<Offset, size_t> candidates;
    std::vector<char> buckets(1u << 20);
    size_t longest = 0;
    for (std::string line; std::getline(dictionary, line);) {
        Pattern p{};
        std::istringstream input(line);
        for (Word w; input >> w;) p.words.push_back(w);
        if (p.words.size() < 2) return 3;
        p.anchor = std::max_element(p.words.begin(), p.words.end()-1) - p.words.begin();
        Word a = p.words[p.anchor], b = p.words[p.anchor+1];
        buckets[bucket(a,b)] = 1;
        candidates.emplace(key(a,b),patterns.size());
        longest = std::max(longest,p.words.size());
        patterns.push_back(std::move(p));
    }
    Offset header = std::stoull(argv[3]), begin = std::stoull(argv[4]), end = std::stoull(argv[5]);
    const size_t block = 4u << 20;
    std::vector<Word> buffer(block + longest);
    for (Offset start = begin; start < end; start += block) {
        size_t length = std::min<Offset>(block,end-start);
        data.clear();
        data.seekg(header + start*4);
        data.read(reinterpret_cast<char*>(buffer.data()), (length+longest)*4);
        size_t n = data.gcount()/4;
        if (n < length || data.bad()) return 4;
        for (size_t j=0; j+1<n; ++j) {
            Word a=buffer[j], b=buffer[j+1];
            if (!buckets[bucket(a,b)]) continue;
            auto range=candidates.equal_range(key(a,b));
            for (auto it=range.first; it!=range.second; ++it) {
                auto &p=patterns[it->second];
                if (j<p.anchor) continue;
                size_t i=j-p.anchor;
                if (i<length && i+p.words.size()<=n &&
                    std::equal(p.words.begin(),p.words.end(),buffer.begin()+i))
                    std::cout << start+i << ' ' << it->second << '\n';
            }
        }
    }
}
