from pathlib import Path
import sys,numpy as np,pandas as pd
root=Path(__file__).resolve().parents[2]/'logs/repairs/qwen35-dfm16'
sys.path.insert(0,str(root/'compare50'))
from compare import read,test,m,length,select
T=pd.read_csv(root/'compare50/comparison-abc-50000.csv',index_col=0)
U=pd.read_csv(root/'compare50/ult20.csv',index_col=0)
rows=[]
for a in 'abc':
 loss,h,p,*extra=read(root/f'thresholds-{a}-50k','step50000-rank',['loss','hits','prob']+(['utility'] if a=='b' else []))
 ok=h[test]==m[test,None]
 first=np.where(ok.any(1),ok.argmax(1),0)
 print(a,'fixed4,oracle,passes',ok[:,3].mean(),ok.any(1).mean(),np.average(first+1,weights=length[test]))
 for l in ([a,'d'] if a=='b' else [a]):
  for k in (2,3):
   row=T.loc[l+str(k)]
   s=-p[:,:3].astype(float) if l!='d' else extra[0][:,:,1]-extra[0][:,:,2]
   route=select(s.astype(float),row.threshold)[test]
   pred=ok[np.arange(len(test)),route]
   assert abs(100*pred.mean()-row.exact)<1e-6
   delta=(pred.astype(float)-ok[:,k-1])*100
   rows.append([l+str(k),row.token_passes,100*ok[:,k-1].mean(),row.exact,delta.mean(),delta.std(ddof=1)/len(test)**.5,row.ce-T.loc[a+'_fixed'+str(k),'ce'],100*ok.any(1).mean(),np.average(first+1,weights=length[test])])
R=pd.DataFrame(rows,columns='policy depth fixed exact delta se dce oracle min_depth'.split()).set_index('policy').sort_index()
print(R.round(4));R.to_csv('routing.csv')
for a in 'abc':
 t=pd.read_csv(root/f'thresholds-{a}-50k/results.csv')
 print(t[t.step==50000].iloc[:8,:5].round(4).to_string(index=False) if a=='a' else t[t.step==50000].iloc[5:6,:5].round(4))
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib.colors import LinearSegmentedColormap
ink='#16324A';sea='#007D75';gold='#AD4828';grey='#526678';line='#D3E0E2';sky='#35719C'
mpl.rcParams.update({'font.family':'Lato','font.size':10,'text.color':ink,'axes.labelcolor':ink,'xtick.color':grey,'ytick.color':ink,'pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False,'xtick.major.size':0,'ytick.major.size':0,'axes.axisbelow':True})
def save(n):
 plt.savefig(n+'.pdf',bbox_inches='tight',pad_inches=.05);plt.close()
fig,ax=plt.subplots(figsize=(8,1.3));ax.set(xlim=(0,10),ylim=(0,2));ax.axis('off')
for x,w,t,sub,c in [(0,2.4,'Input block','Layers 1–8',ink),(3.1,3.8,'Shared middle block','Layers 9–16   /   1 to 4 passes',sea),(7.6,2.4,'Output block','Layers 17–24',ink)]:
 ax.add_patch(FancyBboxPatch((x,.07),w,1.12,boxstyle='round,pad=0.01,rounding_size=0.09',fc=c,ec='none'))
 for y,s,f in [(.83,t,11),(.39,sub,9.5)]:ax.text(x+w/2,y,s,ha='center',va='center',color='white',fontsize=f,weight='bold' if f==11 else 'normal')
for a,b in [(2.4,3.1),(6.9,7.6)]:ax.annotate('',(b,.62),(a,.62),arrowprops={'arrowstyle':'->','color':ink,'lw':1.5})
ax.plot([6.55,6.55,3.45],[1.2,1.55,1.55],color=sea,lw=1.5)
ax.annotate('',(3.45,1.17),(3.45,1.59),arrowprops={'arrowstyle':'->','color':sea,'lw':1.5})
ax.text(5,1.71,'Continue or exit after each pass',ha='center',weight='bold',color=sea)
save('model')
fig,axes=plt.subplots(1,2,figsize=(8,2.15),gridspec_kw={'wspace':.32})
for ax,title,items in zip(axes,['A   /   At trained depth','B   /   Combined forced to exit early'],[[('Plain 1',2,ink),('Combined 4',11,sea)],[('Combined 3',10,gold)]]):
 ax.set_title(title,loc='left',size=11,weight='bold',color=ink,pad=11)
 ax.grid(axis='y',color=line)
 for name,i,c in items:
  col={2:3,11:6,10:5}[i]
  y=[float(row.split('|')[col].replace('*','')) for row in (root/'depthmatrix.md').read_text().splitlines()[2 if i==2 else 7:7 if i==2 else 12]]
  ax.plot(range(10,51,10),y,'o-',markersize=5,lw=2,color=c,label=name)
 ax.set_xticks(range(10,51,10),[f'{k}K' for k in range(10,51,10)])
 ax.legend(loc='upper left' if i==10 else 'upper right',frameon=False,fontsize=9,ncol=2,bbox_to_anchor=(0,1.04) if i==10 else (1,1.07))
 if i!=10:ax.set_ylim(.866,.918)
save('depth')
fig,ax=plt.subplots(figsize=(8,1.32))
for j,a in enumerate('abc'):
 t=pd.read_csv(root/f'thresholds-{a}-50k/results.csv');row=t[(t.step==50000)&(t.policy=='0.50')].iloc[0];left=0
 for i,c in enumerate(['#D7E7EB','#90C7C4','#368780',ink]):
  w=row[f'exit{i+1}'];ax.barh(2-j,w,left=left,color=c,height=.7)
  if w>7:ax.text(left+w/2,2-j,f'{w:.1f}%',ha='center',va='center',color='white' if i>=2 else ink,fontsize=9.5)
  left+=w
 ax.text(103,2-j,f'{row.passes:.2f} passes',va='center',weight='bold')
ax.set_yticks([2,1,0],['A   Linear','B   Quadratic','C   Zero cost']);ax.set_xticks([]);ax.set_xlim(0,120)
save('exits')
fig,axes=plt.subplots(1,2,figsize=(8,1.92),sharey=True,gridspec_kw={'wspace':.15})
for k,ax in zip([2,3],axes):
 ax.set_title(f'Target of {k} passes',loc='left',fontsize=11,weight='bold',color=ink)
 ax.axvline(0,color=ink,lw=1);ax.grid(axis='x',color=line)
 for i,a in enumerate('abcd'):
  r=R.loc[a+str(k)];x=r.delta;c=sea if a=='d' else gold
  ax.errorbar(x,3-i,xerr=1.96*r.se,fmt='o',ms=6,capsize=3,color=c,lw=1.6)
  ax.text(x+(-.11 if -.4<x<-.15 else .13),3-i,f'{x:+.2f}',va='center',ha='right' if -.4<x<-.15 else 'left',color=c,fontsize=10,weight='bold')
 ax.set(yticks=[3,2,1,0],yticklabels=['A','B','C','D'],xticks=[-1,-.75,-.5,-.25,0,.25],xlim=(-1.05,.59),ylim=(-.5,3.5))
save('effects')
def label(l):return l.upper() if len(l)==2 else l.capitalize().replace('plain1','Plain').replace('Plain1','Plain').replace('Combined','Combined ')
order=['plain1','combined2','combined3','combined4','a2','a3','b2','b3','c2','c3','d2','d3']
with open('scores.tex','w') as f:
 for l in order:
  if l in ['combined2','a2','b2','c2','d2']:print(r'\addlinespace[2pt]',file=f)
  vals=[r'\textbf{'+f'{x:.2f}'+'}' if x==U[k].max() else f'{x:.2f}' for k,x in U.loc[l].iloc[:4].items()]
  print(label(l)+' & '+' & '.join(vals)+r' \\',file=f)
 print(r'\bottomrule',file=f)
fig,ax=plt.subplots(figsize=(8,1.72))
for i,(l,c) in enumerate([('c2',sky),('c3',sea),('combined4',gold)]):
 x=np.arange(3)+.21*(i-1);y=U.loc[l,['GSM8k','MATH','humaneval']].to_numpy()
 ax.bar(x,y,width=.19,color=c,label=label(l))
 for a,b in zip(x,y):ax.text(a,b+1.6,f'{b:.1f}',ha='center',fontsize=9.5,color=c,weight='bold')
ax.set_xticks(range(3),['GSM8K','MATH','HumanEval']);ax.set(yticks=[0,25,50,75],ylim=(0,87))
ax.grid(axis='y',color=line);ax.legend(loc='upper right',ncol=3,frameon=False,fontsize=9)
save('math')
F=pd.read_json(root/'compare50/format_audit.jsonl',lines=True).set_index('policy')
fig,ax=plt.subplots(figsize=(8,2.45))
ls=['plain1','combined4','a3','b3','c2','c3','d3']
Z=F.loc[ls,['ARC','MMLU','Winogrande','BoolQ','HellaSwag']].values
ax.imshow(Z,aspect='auto',vmin=0,vmax=100,cmap=LinearSegmentedColormap.from_list('s',['#F2F4F5','#9CD5CA',sea]))
ax.set_xticks(range(5),['ARC','MMLU','WinoGrande','BoolQ','HellaSwag']);ax.xaxis.tick_top()
ax.set_yticks(range(len(ls)),[label(l) for l in ls])
for (i,j),v in np.ndenumerate(Z):ax.text(j,i,f'{v:.1f}',ha='center',va='center',color='white' if v>74 else ink,fontsize=9.3)
save('format')
