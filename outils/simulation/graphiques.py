import numpy as np, datetime as dt, json, subprocess, io
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.dates as md
from analyse import N, D0
KP=np.fromfile('../donnees/kp_tiers.u8',np.uint8)
BLEU,ORANGE,GRIS,ENCRE,ENCRE2='#257de0','#f47230','#b8b8b8','#1f1f1f','#6b6b6b'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.edgecolor':'#cfcfcf','axes.labelcolor':ENCRE2,'xtick.color':ENCRE2,'ytick.color':ENCRE2,
  'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.color':'#ececec','grid.linewidth':.8,'axes.titlesize':11,'axes.titleweight':'bold','axes.titlecolor':ENCRE,'figure.dpi':150})
def date(s): return dt.datetime(1957,10,1)+dt.timedelta(hours=3*float(s))
def note(fig, t): fig.text(.01,.01,t,fontsize=7.5,color=ENCRE2)
SRC='Kp tri-horaire définitif (GFZ, via CelesTrak SW-All), 1er oct. 1957 – 20 juil. 2025. Simulation : règle proposée, activité de Wikipédia au profil mesuré.'
# 1. loi du Kp exigé
C=np.linspace(0.8,2.3,400)
fig,ax=plt.subplots(figsize=(7,3.6))
for p,col,lab in [(1,GRIS,'linéaire (p = 1)'),(3,BLEU,'proposée (p = 3)')]:
    x=np.clip((C-1)/1,0,1); K=np.where(C<1,np.nan,8-3*x**p); ax.plot(C,K,color=col,lw=2); ax.text(1.62 if p==3 else 1.28, (8-3*(.62)**p)+.15 if p==3 else 8-3*.28+.2, lab, color=ENCRE, fontsize=9)
ax.axvline(1,color=ENCRE2,lw=1,ls=':'); ax.axvline(2,color=ENCRE2,lw=1,ls=':')
ax.text(1.01,8.75,'maturité',color=ENCRE2,fontsize=8.5); ax.text(2.01,8.75,'saturation',color=ENCRE2,fontsize=8.5)
ax.text(.82,6.4,'aucune chute\npossible',color=ENCRE2,fontsize=8.5)
ax.set_xlim(.8,2.3); ax.set_ylim(4.5,9.2); ax.set_xlabel('charge de l’ère'); ax.set_ylabel('Kp exigé')
ax.set_title('Le Kp exigé baisse quand la charge monte'); fig.tight_layout(); fig.savefig('../graphiques/1-kp-exige.png'); plt.close()
# 2. une vie simulée : départ à la même phase du cycle que décembre 2026 (cycle 19, mai 1960)
a=np.load('base.npy'); deps=np.unique(a[:,0]); cible=(dt.date(1960,5,26)-dt.date(1957,10,1)).days*8
d0=deps[np.argmin(abs(deps-cible))]; r=a[a[:,0]==d0]
# recalcul de la charge, tranche par tranche, avec la même règle (sans bruit, pour le tracé)
prof=np.loadtxt('profil24.txt'); a3=[prof[3*s:3*s+3].sum() for s in range(8)]
t=np.arange(int(d0),N); Cc=np.zeros(len(t)); C=0; L=365; deb=d0; ev=list(r[:,2].astype(int)); k=0; Dp=0
for i,tt in enumerate(t):
    C+=a3[tt&7]/(L*24); Cc[i]=C
    if k<len(ev) and tt==ev[k]:
        D=(tt-deb+1)/8; L=max(365,1.2*D); C=0; deb=tt+1; k+=1
X=[date(x) for x in t]; jours=slice(0,None,8)
fig,(a1,a2)=plt.subplots(2,1,figsize=(9,5.2),sharex=True,gridspec_kw={'height_ratios':[1,1.1]})
kpj=np.array([KP[tt:tt+8].max()/3 for tt in t[::8]]); Xj=X[::8]
a1.vlines(Xj,0,kpj,color=GRIS,lw=.35); a1.set_ylabel('Kp max du jour'); a1.set_ylim(0,9.3)
for e in ev: a1.axvline(date(e),color=ORANGE,lw=1.4)
a1.set_title('Une vie simulée de 60 ans, lancée à la même phase du cycle solaire que décembre 2026')
a2.plot(X[::8],Cc[::8],color=BLEU,lw=1.6); a2.axhline(1,color=ENCRE2,lw=.8,ls=':'); a2.axhline(2,color=ENCRE2,lw=.8,ls=':')
a2.text(X[-1],1.03,'maturité',ha='right',color=ENCRE2,fontsize=8); a2.text(X[-1],2.03,'saturation',ha='right',color=ENCRE2,fontsize=8)
for e in ev: a2.axvline(date(e),color=ORANGE,lw=1.4)
a2.set_ylabel('charge de l’ère'); a2.set_ylim(0,2.25)
a1.text(date(ev[0]+400),8.75,'effondrements',color=ORANGE,fontsize=8.5,ha='left',bbox=dict(fc='white',ec='none',pad=1))
note(fig,SRC); fig.tight_layout(rect=(0,.03,1,1)); fig.savefig('../graphiques/2-une-vie.png'); plt.close()
print('vie : départ', date(d0).date(), 'effondrements', [date(e).date().isoformat() for e in ev])
# 3. attente d'un orage Kp >= 5 (années calmes)
yr=np.array([(D0+dt.timedelta(days=int(i//8))).year for i in range(N)]); calmes=np.isin(yr,[1964,1965,1975,1976,1986,1987,1996,1997,2007,2008,2009,2010,2018,2019,2020])
fig,ax=plt.subplots(figsize=(7,3.8))
for s,col,lab in [(15,BLEU,'Kp ≥ 5 (lecture stricte)'),(14,ORANGE,'Kp ≥ 5− (4,67)')]:
    w=np.full(N,np.inf); nx=np.inf
    for i in range(N-1,-1,-1):
        if KP[i]>=s: nx=i
        w[i]=nx-i
    w=w[calmes & np.isfinite(w)]/8; xs=np.sort(w); ax.plot(xs,np.arange(1,len(xs)+1)/len(xs)*100,color=col,lw=2)
    ax.text(xs[-1],101.5,f'{xs[-1]:.0f} j',color=ENCRE,fontsize=8.5,ha='right')
    i90=np.percentile(w,90); ax.text(150,40 if s==15 else 52,lab+f' : 90 % en {i90:.0f} j',color=col,fontsize=9)
ax.set_xlabel('jours avant le prochain orage, depuis un instant quelconque'); ax.set_ylabel('% des instants'); ax.set_ylim(0,106); ax.set_xlim(0,340)
ax.set_title('En minimum solaire, après la saturation : l’attente de l’orage'); note(fig,'Années calmes : 1964-65, 1975-76, 1986-87, 1996-97, 2007-10, 2018-20.')
fig.tight_layout(rect=(0,.03,1,1)); fig.savefig('../graphiques/3-attente.png'); plt.close()
# 4. durée des ères
cal=json.load(open('calib.json'))
fig,ax=plt.subplots(figsize=(7,3.6))
for nom,col,lab,dx in [('lam1',GRIS,'λ = 1 : au moins la précédente',-.08),('base',BLEU,'λ = 1,2 : proposée',.08)]:
    e=np.array(cal[nom]['eres']); k=np.arange(1,len(e)+1)+dx
    ax.vlines(k,e[:,0],e[:,2],color=col,lw=2); ax.plot(k,e[:,1],'o',color=col,ms=7,mec='white',mew=1.5)
    ax.text(k[-1]+.15,e[-1,1],lab,color=ENCRE,fontsize=8.5,va='center')
ax.set_xlim(.5,10.2); ax.set_xticks(range(1,8)); ax.set_xlabel('ère'); ax.set_ylabel('durée (ans)')
ax.set_title('Les ères s’allongent (médiane, 10 %–90 %)'); fig.tight_layout(); fig.savefig('../graphiques/4-eres.png'); plt.close()
