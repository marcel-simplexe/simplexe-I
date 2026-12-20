/* Simulation de la règle d'effondrement de Simplexe I sur le Kp historique réel (tranches de 3 h).
   Usage : regle kp_tiers.u8 profil24.txt L0_jours lambda S Kmax Kmin p pas_depart_jours [tendance_par_an] [bruit]
   Sortie (stdout) : une ligne par effondrement :
   depart, ere, tranche, charge, kp_tiers, kp_exige, tranche_saturation(-1), duree_ere_jours */
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
static unsigned long long rs;
static double unif(void){ rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17; return (rs >> 11) * (1.0/9007199254740992.0); }
static double gauss(void){ double u=unif()+1e-12, v=unif(); return sqrt(-2*log(u))*cos(6.283185307*v); }
int main(int argc, char **argv){
  if (argc < 10) return 1;
  FILE *f = fopen(argv[1], "rb"); fseek(f, 0, SEEK_END); long n = ftell(f); rewind(f);
  unsigned char *kp = malloc(n); if (fread(kp, 1, n, f) != (size_t)n) return 2; fclose(f);
  double prof[24]; FILE *g = fopen(argv[2], "r"); for (int i = 0; i < 24; i++) if (fscanf(g, "%lf", &prof[i]) != 1) return 3; fclose(g);
  double L0 = atof(argv[3]), lam = atof(argv[4]), S = atof(argv[5]), Kmax = atof(argv[6]), Kmin = atof(argv[7]), p = atof(argv[8]);
  int pas = atoi(argv[9]) * 8; double tend = argc > 10 ? atof(argv[10]) : 0, bruit = argc > 11 ? atof(argv[11]) : 0.15;
  double a3[8]; for (int s = 0; s < 8; s++) a3[s] = (prof[3*s] + prof[3*s+1] + prof[3*s+2]);   /* heures d'activité par tranche */
  for (long d0 = 0; d0 < n; d0 += pas){
    rs = 88172645463325252ULL ^ (unsigned long long)(d0 * 2654435761ULL + 1);
    double C = 0, L = L0, Dprev = 0; int ere = 0; long debut = d0, sat = -1; double jour = 1;
    for (long t = d0; t < n; t++){
      if ((t & 7) == 0) jour = exp(bruit * gauss() - bruit*bruit/2);            /* variation d'un jour à l'autre */
      double ans = (t - d0) / 2922.0, a = a3[t & 7] * jour * pow(1 + tend, ans);
      C += a / (L * 24.0);
      if (C >= S && sat < 0) sat = t;
      double ageL = (t - d0) / 8.0, ageE = (t - debut) / 8.0;
      if (C < 1 || ageL < L0 || ageE < Dprev) continue;
      double x = C >= S ? 1 : pow((C - 1) / (S - 1), p), K = Kmax - (Kmax - Kmin) * x;
      if (kp[t] / 3.0 >= K - 1e-9){
        double D = (t - debut + 1) / 8.0;
        printf("%ld,%d,%ld,%.4f,%d,%.3f,%ld,%.2f\n", d0, ere, t, C, kp[t], K, sat, D);
        ere++; Dprev = D; L = fmax(L0, lam * D); C = 0; debut = t + 1; sat = -1;
      }
    }
  }
  return 0;
}
