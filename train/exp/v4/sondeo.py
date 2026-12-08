"""Sesgo público por variable a partir de 3 scores: base S0, pred+δ (Sp) y pred−δ (Sm), desplazando solo esa variable.
r(δ) = r0 − 4(S(δ) − S0);  D²(r+² + r−²)/2 = M + δ²;  b = mean(obs − pred) = D²(r−² − r+²)/(4δ)."""
import sys, numpy as np
D = dict(RH=25.360, T=2.0652, U=2.6776, V=2.0876)
def resolver(v, d, S0, Sp, Sm):
    Dv = D[v]
    # r0 desconocido: r± = r0 − 4(S± − S0); se resuelve r0 con la ecuación de M
    a, c = -4 * (Sp - S0), -4 * (Sm - S0)
    # ((r0+a)² + (r0+c)²)/2 · D² = r0²D² + δ²  →  r0(a+c) + (a²+c²)/2 = δ²/D²
    r0 = (d**2 / Dv**2 - (a**2 + c**2) / 2) / (a + c)
    rp, rm = r0 + a, r0 + c
    b = Dv**2 * (rm**2 - rp**2) / (4 * d)
    M = (r0 * Dv) ** 2
    # escore óptimo con corrección b: MSE → M − b²
    r_opt = np.sqrt(M - b**2) / Dv
    print(f'{v}: ratio base {r0:.4f} (RMSE {np.sqrt(M):.3f}) · sesgo obs−pred = {b:+.3f} · ganancia con corrección = {(r0 - r_opt)/4:+.5f}')
    return b
if __name__ == '__main__':
    v, d, S0, Sp, Sm = sys.argv[1], *map(float, sys.argv[2:])
    resolver(v, d, S0, Sp, Sm)
