#include <algorithm>
#include <atomic>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>
#include <unordered_map>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include <omp.h>
using L=int64_t;using U=uint32_t;
std::vector<std::string> load(const char* file){
 std::vector<std::string> out;std::ifstream f(file,std::ios::binary);if(!f)exit(2);
 U n;while(f.read((char*)&n,4)){out.emplace_back(n,'\0');if(!f.read(out.back().data(),n))exit(2);}return out;
}
uint64_t hash16(const char* v){
 uint64_t a,b;memcpy(&a,v,8);memcpy(&b,v+8,8);
 uint64_t h=a*0x9e3779b97f4a7c15ULL ^ b*0x100000001b3ULL;return h^(h>>31);
}
int main(int argc,char** argv){
 if(argc!=8)return 2;
 auto vocab=load(argv[1]);auto qs=load(argv[2]);
 std::unordered_map<uint64_t,std::vector<std::pair<int,int>>> refs;
 std::vector<char> bloom(1<<26);
 for(int i=0;i<(int)qs.size();i++){
  auto& q=qs[i];if(q.size()<31)return 2;
  int best=-1,at=0;
  for(size_t p=0;p+31<=q.size();p+=13){
   bool seen[256]={};int distinct=0;
   for(int k=0;k<31;k++){auto ch=(unsigned char)q[p+k];if(!seen[ch]){seen[ch]=true;++distinct;}}
   if(distinct>best){best=distinct;at=p;}
  }
  for(int p=at;p<at+16;p++){auto h=hash16(q.data()+p);refs[h].push_back({i,p});bloom[h&(bloom.size()-1)]=1;}
 }
 int fd=open(argv[3],O_RDONLY);if(fd<0)return 2;struct stat st;if(fstat(fd,&st))return 2;
 L off=std::stoll(argv[4]),size=std::stoll(argv[5]);if(st.st_size!=off+4*size)return 2;
 auto raw=(char*)mmap(nullptr,st.st_size,PROT_READ,MAP_SHARED,fd,0);if(raw==MAP_FAILED)return 2;
 auto src=(const U*)(raw+off);FILE* out=fopen(argv[6],"w");if(!out)return 2;
 const L chunk=1LL<<20,halo=65536;std::atomic<L> done{0};
 L begin=std::stoll(argv[7]);
 #pragma omp parallel
 {
 std::string buf;buf.reserve(8*(chunk+halo));std::vector<U> offsets;offsets.reserve(chunk+halo+1);
 #pragma omp for schedule(dynamic)
 for(L start=begin;start<size;start+=chunk){
  L end=std::min(start+chunk,size),until=std::min(size,end+halo);
  buf.clear();offsets.clear();
  for(L i=start;i<until;i++){offsets.push_back(buf.size());buf+=vocab[src[i]];}
  offsets.push_back(buf.size());
  for(size_t j=0;j+16<=buf.size();j+=16){
   auto h=hash16(buf.data()+j);if(!bloom[h&(bloom.size()-1)])continue;
   auto it=refs.find(h);if(it==refs.end())continue;
   for(auto [id,at]:it->second){
    if(j<(size_t)at)continue;size_t lo=j-at,hi=lo+qs[id].size();
    if(lo>=offsets[end-start] || hi>buf.size() || memcmp(buf.data()+lo,qs[id].data(),qs[id].size()))continue;
    L a=start+(std::upper_bound(offsets.begin(),offsets.end(),lo)-offsets.begin())-1;
    L b=start+(std::lower_bound(offsets.begin(),offsets.end(),hi)-offsets.begin());
    #pragma omp critical
    fprintf(out,"%d\t%lld\t%lld\n",id,(long long)a,(long long)b);
   }
  }
  auto n=++done;if(n%1024==0)fprintf(stderr,"%lld chunks complete\n",(long long)n);
 }
 }
 if(fclose(out))return 2;std::cerr<<"complete "<<(size-std::stoll(argv[7]))<<" tokens, "<<done<<" chunks, "<<qs.size()<<" patterns\n";
}
