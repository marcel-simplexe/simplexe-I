import numpy as np, sys, datetime as dt, subprocess, io
D0 = dt.date(1957,10,1)
KP = np.fromfile('../donnees/kp_tiers.u8', np.uint8); N = len(KP)
def lancer(L0=365, lam=1.0, S=1.5, Kmax=8, Kmin=5, p=1, pas=5, tend=0, bruit=.15):
    out = subprocess.run(['./regle','../donnees/kp_tiers.u8','profil24.txt',str(L0),str(lam),str(S),str(Kmax),str(Kmin),str(p),str(pas),str(tend),str(bruit)],capture_output=True,text=True).stdout
    a = np.loadtxt(io.StringIO(out), delimiter=',', ndmin=2)
    return a
def resume(a, titre):
    deps = np.unique(a[:,0]) if len(a) else []
    # premier effondrement : délai en années depuis le départ
    prem = np.array([a[a[:,0]==d][0,2]-d for d in deps if (a[:,0]==d).any()])/2922
    # nombre par décennie pour les départs qui ont au moins 40 ans de données
    longs = [d for d in deps if N - d >= 40*2922]
    dec = []
    for d in longs:
        r = a[a[:,0]==d]; t = (r[:,2]-d)/2922
        dec.append([((t>=10*i)&(t<10*(i+1))).sum() for i in range(4)])
    dec = np.array(dec)
    print(f"{titre}\n  premier effondrement (ans) : médiane {np.median(prem):.2f}, 10 % {np.percentile(prem,10):.2f}, 90 % {np.percentile(prem,90):.2f}, max {prem.max():.2f}")
    if len(dec): print('  effondrements par décennie (médiane [min–max]) :', ' | '.join(f'{int(np.median(dec[:,i]))} [{dec[:,i].min()}–{dec[:,i].max()}]' for i in range(4)))
    du = [a[a[:,1]==k][:,7]/365.25 for k in range(8)]
    print('  durée des ères (ans, médiane) :', ' '.join(f'{np.median(x):.1f}' for x in du if len(x)))
    print('  Kp au déclenchement :', {k/3: int(v) for k,v in zip(*np.unique(a[:,4],return_counts=True))})
    print('  charge au déclenchement : médiane %.2f, 90 %% %.2f ; part après saturation %.0f %%' % (np.median(a[:,3]), np.percentile(a[:,3],90), 100*(a[:,6]>=0).mean()))
if __name__ == '__main__':
    import itertools
    for lam, S, p in [(1.0,1.5,1),(1.0,1.5,3),(1.0,2.0,3),(1.2,2.0,3),(1.5,2.0,3),(1.0,2.0,4)]:
        resume(lancer(lam=lam, S=S, p=p, pas=10), f'lambda={lam}, S={S}, p={p}')
