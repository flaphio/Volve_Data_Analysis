"""Gera as figuras em inglês do relatório D1 a partir das tabelas e predições do repositório
(raiz, três pastas acima). Rodar a partir desta pasta: python gerar_figuras.py"""
import pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import os
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..","..")+os.sep
os.makedirs("figuras",exist_ok=True)
T=R+"D1/results/tabelas/"; D=R+"D1/dados/"
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8.5,'axes.spines.top':False,'axes.spines.right':False,
 'axes.edgecolor':'#666666','axes.labelcolor':'#191919','xtick.color':'#444444','ytick.color':'#444444',
 'axes.grid':True,'grid.color':'#e6e6e6','grid.linewidth':0.6,'axes.axisbelow':True,'legend.frameon':False,'savefig.dpi':300})
C={'BY':'#257de0','XGB':'#f47230','HYB':'#00b894','RF':'#f2a600','LSTM':'#ee7fac','RECAL':'#6a4ce2','GRAY':'#9c9c9c','INK':'#191919','INK2':'#666666'}
W1,W2=3.35,6.9
def save(f,n): f.savefig(f'figuras/{n}.png',bbox_inches='tight'); plt.close(f)

# Fig 1 data/partition
b=pd.read_csv(D+'base_d1.csv.gz')
g=b.groupby(['papel_d1','poco']).agg(m=('prof','size'),rc=('rop_controlada','mean')).reset_index(); g['m']*=0.5
order={'treino':0,'teste_comum':1,'novo_regime':2}
g['o']=g.papel_d1.map(order); g=g.sort_values(['o','poco'],ascending=[False,False])
lab={'treino':'Training','teste_comum':'Common test','novo_regime':'New regime (2013-14)'}
col={'treino':'#3d3d3d','teste_comum':'#7a7a7a','novo_regime':'#b5b5b5'}
f,ax=plt.subplots(figsize=(W2,3.3))
y=np.arange(len(g))
for i,(_,r) in enumerate(g.iterrows()):
    ax.barh(i,r.m*(1-r.rc),color=col[r.papel_d1],height=0.72)
    ax.barh(i,r.m*r.rc,left=r.m*(1-r.rc),color='white',edgecolor=col[r.papel_d1],hatch='////',height=0.72,linewidth=0.6)
ax.set_yticks(y); ax.set_yticklabels(g.poco); ax.set_xlabel('Drilled length on the 0.5 m grid (m)'); ax.grid(axis='y',visible=False)
from matplotlib.patches import Patch
h=[Patch(color=col[k],label=lab[k]) for k in ['treino','teste_comum','novo_regime']]+[Patch(facecolor='white',edgecolor='#555',hatch='////',label='Driller-controlled ROP')]
ax.legend(handles=h,loc='upper right',bbox_to_anchor=(1.0,0.86))
save(f,'fig1_partition')

# Fig 2 model comparison + optimism
cm=pd.read_csv(T+'comparacao_metricas.csv'); cm=cm[cm.amostra=='sem ROP controlada']
names={'mediana_treino':'Training median','BY_fase':'Bourgoyne-Young (per phase)','Ridge':'Ridge','RF':'Random forest','XGB':'XGBoost','MLP':'MLP','LSTM':'LSTM','H_Ridge':'Hybrid (B-Y + Ridge)','H_RF':'Hybrid (B-Y + RF)','H_XGB':'Hybrid (B-Y + XGBoost)'}
mods=list(names)[::-1]
sets=[('treino','Training wells\n(slot left out)'),('teste_comum','Common test\n(F-14, F-15)'),('novo_regime','New regime\n(2013-14 wells)')]
f,axs=plt.subplots(1,3,figsize=(W2,3.0),sharey=True)
for ax,(s,t) in zip(axs,sets):
    d=cm[cm.conjunto==s].set_index('modelo').MAE
    by=d['BY_fase']
    ax.axvline(by,color=C['BY'],lw=1,ls='--')
    for i,m in enumerate(mods):
        c=C['BY'] if m=='BY_fase' else ('#191919' if d[m]<by else C['GRAY'])
        ax.plot([by,d[m]],[i,i],color='#d0d0d0',lw=1.2,zorder=1)
        ax.scatter(d[m],i,s=26,color=c,zorder=3,edgecolor='white',linewidth=0.8)
        ax.text(d[m]+0.25 if d[m]>=by else d[m]-0.25,i,f'{d[m]:.2f}',va='center',ha='left' if d[m]>=by else 'right',fontsize=6.5,color='#444')
    ax.set_title(t,fontsize=8.5); ax.set_xlabel('MAE (m/h)'); ax.grid(axis='y',visible=False)
    lo,hi=d.min(),d.max(); ax.set_xlim(lo-2.2,hi+1.6)
axs[0].set_yticks(range(len(mods))); axs[0].set_yticklabels([names[m] for m in mods])
save(f,'fig2_comparison')

op=pd.read_csv(T+'ml_otimismo_divisao_aleatoria.csv').dropna()
f,ax=plt.subplots(figsize=(W1,1.9))
for i,r in op.reset_index().iterrows():
    ax.plot([r.MAE_aleatoria,r.MAE_slot_de_fora],[i,i],color='#d0d0d0',lw=1.4)
    ax.scatter(r.MAE_aleatoria,i,s=28,color=C['GRAY'],zorder=3); ax.scatter(r.MAE_slot_de_fora,i,s=28,color=C['INK'],zorder=3)
    ax.text(r.MAE_slot_de_fora+0.5,i,f"{r['otimismo_%']:.0f}%",va='center',fontsize=7,color='#444')
ax.set_yticks(range(len(op))); ax.set_yticklabels(['Ridge','KNN','Random forest','XGBoost']); ax.set_xlabel('MAE on training wells (m/h)')
ax.scatter([],[],color=C['GRAY'],label='Random 5-fold split'); ax.scatter([],[],color=C['INK'],label='Slot left out')
ax.legend(loc='upper center',bbox_to_anchor=(0.45,1.32),ncol=2,fontsize=7); ax.set_xlim(2,26); ax.grid(axis='y',visible=False)
save(f,'_fig3a_optimism')

# Fig 4 USROP leakage
u=pd.read_csv(T+'usrop_poco_contra_slot.csv',index_col=0)
lbl=['Well left out\n(published scheme)','Slot left out','Slot left out,\nF-7 with F-9','Slot left out,\nF-7 not scored']
f,ax=plt.subplots(figsize=(W1,2.3)); x=np.arange(4); w=0.36
for k,(row,c,n) in enumerate([('BY_fase_corr',C['BY'],'Bourgoyne-Young (per phase)'),('XGB_todas',C['XGB'],'XGBoost (11 USROP inputs)')]):
    v=u.loc[row].values
    ax.bar(x+(k-0.5)*w,v,w-0.04,color=c,label=n)
    for xi,vi in zip(x,v): ax.text(xi+(k-0.5)*w,vi+0.15,f'{vi:.1f}',ha='center',fontsize=6.5,color='#444')
ax.set_xticks(x); ax.set_xticklabels(lbl,fontsize=6.5); ax.set_ylabel('MAE on USROP (m/h)'); ax.set_ylim(0,15.5); ax.grid(axis='x',visible=False)
ax.legend(loc='upper center',bbox_to_anchor=(0.5,1.22),ncol=1,fontsize=7)
save(f,'_fig3b_usrop')

# Fig 5 transfer
tp=pd.read_csv(T+'transferencia_mae_por_fase.csv',index_col=0); ks=[0,50,100,200,400]
bt=pd.read_csv(T+'transferencia_bootstrap_por_fase.csv')
f,(a,b2)=plt.subplots(1,2,figsize=(W2,2.6)); f.subplots_adjust(wspace=0.3)
for m,c,n in [('BY_fase',C['BY'],'B-Y, training fit'),('BY_recal',C['RECAL'],'B-Y, level recalibrated'),('XGB',C['XGB'],'XGBoost'),('H_XGB',C['HYB'],'Hybrid (B-Y + XGBoost)')]:
    v=tp.loc[m,[str(k) for k in ks]].values
    a.plot(ks,v,'-o',color=c,lw=2,ms=4.5,label=n,markeredgecolor='white',markeredgewidth=0.7)
a.set_xticks(ks); a.set_xlabel('Metres of the new phase in training'); a.set_ylabel('MAE in evaluated interval (m/h)'); a.legend(fontsize=6.8,loc='upper left',bbox_to_anchor=(0.0,-0.25),ncol=2); a.set_title('(a) MAE, 11 well-phase intervals',fontsize=8.5,loc='left')
for m,c,off,n in [('XGB',C['XGB'],-6,'XGBoost'),('H_XGB',C['HYB'],6,'Hybrid')]:
    d=bt[bt.modelo==m]
    b2.errorbar(d.k_m+off,d.dif_MAE,yerr=[d.dif_MAE-d.IC95_inf,d.IC95_sup-d.dif_MAE],fmt='o',color=c,ms=4.5,capsize=2.5,lw=1.2,label=n)
b2.axhline(0,color=C['BY'],lw=1,ls='--'); b2.text(400,0.15,'B-Y, training fit',color=C['INK2'],fontsize=6.5,ha='right')
b2.set_xticks(ks); b2.set_xlabel('Metres of the new phase in training'); b2.set_ylabel('MAE minus B-Y MAE (m/h)'); b2.legend(fontsize=6.8)
b2.set_title('(b) Difference to B-Y, 95% bootstrap interval',fontsize=8.5,loc='left')
save(f,'fig4_transfer')

# Fig 6 depth profile new well with interval
pb=pd.read_csv(D+'pred_by.csv.gz'); pm=pd.read_csv(D+'pred_ml.csv.gz'); pi=pd.read_csv(D+'pred_intervalos.csv.gz')
w='NO 15/9-F-11 T2'
d=pb[pb.wellbore==w].merge(pm,on=['wellbore','prof']).merge(pi,on=['wellbore','prof']).sort_values('prof')
d=d[~d.rop_controlada]
def sm(s): return s.rolling(41,center=True,min_periods=5).median()
f,ax=plt.subplots(figsize=(W2,2.4))
dd=d.set_index('prof').reindex(np.arange(d.prof.min(),d.prof.max()+0.5,0.5))
ax.fill_between(dd.index,sm(dd.QRc_q05),sm(dd.QRc_q95),color=C['XGB'],alpha=0.13,lw=0,label='XGBoost 90% conformal interval')
ax.plot(dd.index,dd.ROP,color='#b0b0b0',lw=0.6,label='Measured ROP')
ax.plot(dd.index,sm(dd.BY_fase),color=C['BY'],lw=1.6,label='Bourgoyne-Young (per phase)')
ax.plot(dd.index,sm(dd.XGB),color=C['XGB'],lw=1.6,label='XGBoost')
ax.set_xlabel('Measured depth (m)'); ax.set_ylabel('ROP (m/h)'); ax.set_ylim(0,100)
ax.legend(ncol=4,fontsize=6.6,loc='upper center',bbox_to_anchor=(0.5,1.17))
save(f,'fig6_f11t2')

# Fig 7 XAI
sh=pd.read_csv(T+'xai_shap_importancia.csv',index_col=0); pe=pd.read_csv(T+'xai_permutacao.csv',index_col=0); el=pd.read_csv(T+'xai_elasticidades.csv')
nm={'prof':'Depth','TQ':'Torque','FLOW':'Flow rate','RPM_broca':'Rotary speed','pp_emw':'Pore pressure','ECD_uso':'ECD','WOB':'WOB','bit_in':'Bit diameter'}
f,(a,b2,c3)=plt.subplots(1,3,figsize=(W2,2.4),gridspec_kw={'width_ratios':[1.1,1.1,1]}); f.subplots_adjust(wspace=0.45)
o=sh.treino.sort_values().index
a.barh([nm[i] for i in o],sh.loc[o,'treino'],color=C['XGB'],height=0.65); a.set_xlabel('Mean |SHAP| on training (m/h)'); a.grid(axis='y',visible=False)
a.set_title('(a) TreeSHAP',fontsize=8.5,loc='left')
v=pe.loc[o,'novo_regime']; b2.barh([nm[i] for i in o],v,color=[C['XGB'] if x>0 else C['GRAY'] for x in v],height=0.65); b2.axvline(0,color='#666',lw=0.8)
b2.set_xlabel('MAE increase, new regime (m/h)'); b2.set_yticklabels([]); b2.grid(axis='y',visible=False); b2.set_title('(b) Permutation',fontsize=8.5,loc='left')
x=np.arange(3); lab3=['WOB','RPM','Flow']
c3.bar(x-0.19,el.elasticidade_XGB,0.36,color=C['XGB'],label='XGBoost (PDP)')
c3.bar(x+0.19,el.expoente_BY.fillna(0),0.36,color=C['BY'],label='B-Y exponent')
c3.text(2+0.19,0.02,'no term',ha='center',fontsize=6,color='#666',rotation=90,va='bottom')
c3.axhline(0,color='#666',lw=0.8); c3.set_xticks(x); c3.set_xticklabels(lab3); c3.set_ylabel('Elasticity of ROP'); c3.legend(fontsize=6.5,loc='lower left'); c3.grid(axis='x',visible=False)
c3.set_title('(c) Elasticities',fontsize=8.5,loc='left')
save(f,'fig5_xai')

# Fig 8 coverage
ic=pd.read_csv(T+'incerteza_cobertura.csv')
mn={'QR_XGB':'Quantile XGBoost','QR_XGB_conf':'Quantile XGBoost +\nconformal (CQR)','BY_resid':'B-Y residual quantiles','LSTM_ens':'LSTM deep ensemble'}
f,(a,b2)=plt.subplots(1,2,figsize=(W2,2.2),sharey=True)
ms=list(mn)[::-1]
for j,(s,t,mk) in enumerate([('teste_comum','Common test','o'),('novo_regime','New regime','s')]):
    d=ic[ic.conjunto==s].set_index('metodo')
    a.scatter(d.loc[ms,'cobertura'],np.arange(4)+(j-0.5)*0.22,marker=mk,s=26,color=['#191919','#7a7a7a'][j],label=t,zorder=3)
    b2.scatter(d.loc[ms,'largura_media'],np.arange(4)+(j-0.5)*0.22,marker=mk,s=26,color=['#191919','#7a7a7a'][j],zorder=3)
a.axvline(0.9,color=C['BY'],ls='--',lw=1); a.text(0.885,3.3,'nominal 0.90',fontsize=6.5,color=C['INK2'],ha='right')
a.set_yticks(range(4)); a.set_yticklabels([mn[m] for m in ms]); a.set_xlabel('Coverage of the 90% interval'); a.set_xlim(0,1.05); a.legend(fontsize=6.8,loc='center left')
b2.set_xlabel('Mean interval width (m/h)'); a.grid(axis='y',visible=False); b2.grid(axis='y',visible=False)
save(f,'fig7_coverage')
print('ok')

from PIL import Image, ImageDraw, ImageFont
a=Image.open('figuras/_fig3a_optimism.png'); b=Image.open('figuras/_fig3b_usrop.png')
h=max(a.height,b.height); pad=60
c=Image.new('RGB',(a.width+b.width+pad,h+70),'white')
c.paste(a,(0,70+(h-a.height)//2)); c.paste(b,(a.width+pad,70+(h-b.height)//2))
d=ImageDraw.Draw(c)
try: fnt=ImageFont.truetype('DejaVuSans.ttf',36)
except OSError: fnt=ImageFont.load_default()
d.text((10,5),'(a) Random split versus slot left out',fill='#191919',font=fnt)
d.text((a.width+pad+10,5),'(b) USROP, four validation schemes',fill='#191919',font=fnt)
c.save('figuras/fig3_validation.png')
