from pathlib import Path
import subprocess
base=Path(__file__).resolve().parent
binary='/var/tmp/mimir-gguf-v18-work/build/bin/llama-quantize'
for name in ['DFM-Mimir-v1.8-Mini','DFM-Mimir-v1.8']:
 folder=base/(name+'-GGUF'); stem=name.lower()
 for quant in ['Q8_0','Q4_K_M']:
  out=folder/(stem+'-'+quant.lower()+'.gguf')
  assert not out.exists()
  with (base/(stem+'-'+quant+'.log')).open('w') as log:
   subprocess.run([binary,str(folder/(stem+'-bf16.gguf')),str(out),quant,'8'],stdout=log,stderr=subprocess.STDOUT,check=True)
  print(out.name,out.stat().st_size,flush=True)
