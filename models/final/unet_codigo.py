"""Clases de las 18 U-Net (copiadas de experimentos/candidatas/4_v4_mejor_18modelos/codigo.py)."""
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F

class Block(nn.Module):
    def __init__(self, cin, cout, drop=0.0):
        super().__init__()
        self.c1, self.n1 = nn.Conv2d(cin, cout, 3, padding=1), nn.GroupNorm(8, cout)
        self.c2, self.n2 = nn.Conv2d(cout, cout, 3, padding=1), nn.GroupNorm(8, cout)
        self.drop = nn.Dropout2d(drop) if drop > 0 else nn.Identity()
        self.skip = nn.Conv2d(cin, cout, 1) if cin != cout else nn.Identity()
    def forward(self, x):
        h = self.drop(F.gelu(self.n1(self.c1(x))))
        return F.gelu(self.n2(self.c2(h)) + self.skip(x))

class Downscaler(nn.Module):
    BUFFERS = ['mu_x', 'sd_x', 'clim', 'gclim', 'asd', 'mu_y', 'sd_y', 'static', 'grid']

    def __init__(self, cfg, stats, n_learned=8):
        super().__init__()
        for k in self.BUFFERS:
            self.register_buffer(k, torch.tensor(np.asarray(stats[k]), dtype=torch.float32))
        self.L, self.i0 = len(cfg['LAGS']), cfg['LAGS'].index(0)
        self.delta, self.noise = cfg['BASE'] == 'delta', cfg['NOISE']
        w, cx, dr = cfg['WIDTH'], 4 * len(cfg['LAGS']), cfg['DROPOUT']
        self.coarse = nn.Sequential(nn.Conv2d(cx + 2, w, 3, padding=1), nn.GELU(), Block(w, w))
        self.learned = nn.Parameter(torch.zeros(1, n_learned, 70, 35))
        cin = w + cx + self.static.shape[1] + n_learned + 2 + 4
        self.e1, self.e2, self.e3 = Block(cin, w), Block(w, 2 * w), Block(2 * w, 4 * w)
        self.mid = Block(4 * w, 4 * w, dr)
        self.d3, self.d2, self.d1 = Block(8 * w, 2 * w, dr), Block(4 * w, w, dr), Block(2 * w, w, dr)
        self.out = nn.Conv2d(w, 4, 1)
        nn.init.zeros_(self.out.weight); nn.init.zeros_(self.out.bias)

    def base(self, x_raw, h):
        b = self.clim[h]
        if self.delta:
            x0 = x_raw[:, self.i0].permute(0, 3, 1, 2)
            gi = F.grid_sample(x0, self.grid.expand(x0.shape[0], -1, -1, -1), align_corners=True)
            b = b + gi.permute(0, 2, 3, 1) - self.gclim[h]
        return b

    def forward(self, x_raw, h):
        B = x_raw.shape[0]
        base = self.base(x_raw, h)
        x = (x_raw - self.mu_x) / self.sd_x
        if self.training and self.noise > 0:
            x = x + self.noise * torch.randn_like(x)
        xc = x.permute(0, 1, 4, 2, 3).reshape(B, 4 * self.L, 17, 13)
        ang = 2 * np.pi * h.float() / 24
        hh = torch.stack([torch.sin(ang), torch.cos(ang)], 1)[..., None, None]
        f = self.coarse(torch.cat([xc, hh.expand(B, 2, 17, 13)], 1))
        g = self.grid.expand(B, -1, -1, -1)
        basen = ((base - self.mu_y) / self.sd_y).permute(0, 3, 1, 2)
        zz = torch.cat([F.grid_sample(f, g, align_corners=True), F.grid_sample(xc, g, align_corners=True),
                        self.static.expand(B, -1, -1, -1), self.learned.expand(B, -1, -1, -1),
                        hh.expand(B, 2, 70, 35), basen], 1)
        zz = F.pad(zz, (0, 5, 0, 2), mode='replicate')
        up = lambda a: F.interpolate(a, scale_factor=2, mode='bilinear', align_corners=False)
        e1 = self.e1(zz)
        e2 = self.e2(F.max_pool2d(e1, 2))
        e3 = self.e3(F.max_pool2d(e2, 2))
        m = self.mid(F.max_pool2d(e3, 2))
        d = self.d3(torch.cat([up(m), e3], 1))
        d = self.d2(torch.cat([up(d), e2], 1))
        d = self.d1(torch.cat([up(d), e1], 1))
        return base, self.out(d)[:, :, :70, :35].permute(0, 2, 3, 1)

    @torch.no_grad()
    def predict(self, x_raw, h):
        base, out = self.forward(x_raw, h)
        y = base.float() + out.float() * self.asd
        return torch.cat([y[..., :1].clamp(0, 100), y[..., 1:]], -1)

