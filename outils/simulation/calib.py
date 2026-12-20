import numpy as np, datetime as dt, json
from analyse import lancer, N, D0
B = dict(L0=365, lam=1.2, S=2.0, Kmax=8, Kmin=5, p=3)
res = {}
def date(slot): return D0 + dt.timedelta(days=slot/8)
def an(a): return a/2922
for nom, kw in [('retenue', dict(B, lam=1.5, Kmin=14/3, Kmax=23/3))]:
    a = lancer(pas=2, **kw); np.save(f'{nom}.npy', a)
    deps = np.unique(a[:,0])
    prem = np.array([a[a[:,0]==d][0] for d in deps])
    # après saturation : délai entre saturation et chute
    s = a[a[:,6]>=0]; dsat = (s[:,2]-s[:,6])/8
    yrs = np.array([date(x).year for x in s[:,6]])
    calmes = np.isin(yrs,[1964,1965,1975,1976,1986,1987,1996,1997,2007,2008,2009,2010,2018,2019,2020])
    longs = [d for d in deps if N-d >= 30*2922]
    dec = np.array([[((an(a[a[:,0]==d][:,2]-d)>=10*i)&(an(a[a[:,0]==d][:,2]-d)<10*(i+1))).sum() for i in range(3)] for d in longs])
    r = {'premier_med': float(np.median(an(prem[:,2]-prem[:,0]))), 'premier_p10': float(np.percentile(an(prem[:,2]-prem[:,0]),10)),
         'premier_p90': float(np.percentile(an(prem[:,2]-prem[:,0]),90)), 'premier_max': float(an(prem[:,2]-prem[:,0]).max()),
         'part_apres_sat': float((a[:,6]>=0).mean()), 'dsat_med': float(np.median(dsat)), 'dsat_max': float(dsat.max()),
         'dsat_calme_med': float(np.median(dsat[calmes])) if calmes.any() else None, 'dsat_calme_max': float(dsat[calmes].max()) if calmes.any() else None,
         'n_sat': int(len(s)), 'n_sat_calme': int(calmes.sum()),
         'par_decennie': [[int(np.percentile(dec[:,i],q)) for q in (10,50,90)] for i in range(3)],
         'eres': [[float(np.percentile(a[a[:,1]==k][:,7]/365.25,q)) for q in (10,50,90)] for k in range(7) if (a[:,1]==k).sum()>20]}
    # lancé maintenant : même phase du cycle (maximum lissé + 2,2 ans), fenêtre de ±4 mois
    maxima = [1958.2, 1968.9, 1979.9, 1989.6, 2001.9, 2014.3]
    an_ = []
    for m in maxima:
        c = m + 2.17; lo, hi = c-.33, c+.33
        for row in prem:
            y = date(row[0]); yy = y.year + (y.timetuple().tm_yday-1)/365.25
            if lo <= yy <= hi: an_.append((m, an(row[2]-row[0]), row[4]/3, row[3]))
    an_ = np.array(an_)
    r['maintenant'] = {'med': float(np.median(an_[:,1])), 'p10': float(np.percentile(an_[:,1],10)), 'p90': float(np.percentile(an_[:,1],90)), 'min': float(an_[:,1].min()), 'max': float(an_[:,1].max()),
        'par_cycle': {str(m): [float(np.median(an_[an_[:,0]==m][:,1])), float(an_[an_[:,0]==m][:,1].min()), float(an_[an_[:,0]==m][:,1].max())] for m in maxima}}
    res[nom] = r
    np.save(f'{nom}_maintenant.npy', an_)
json.dump(res, open('calib-retenue.json','w'), indent=1)
for k,v in res.items():
    print('==',k); [print(' ',x,':',y) for x,y in v.items()]
