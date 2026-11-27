import sympy as sp

rho, m, volume, gama, g = sp.symbols(
    'rho m volume gama g'
)

P, P0, h, deltaP = sp.symbols(
    'P P0 h deltaP'
)

A, D, Q, V, m_dot = sp.symbols(
    'A D Q V m_dot'
)

nu, mu, Re, r, epsilon = sp.symbols(
    'nu mu Re r epsilon'
)

f, L, K, hf, hl, hT = sp.symbols(
    'f L K hf hl hT'
)

z1, z2, P1, P2, V1, V2 = sp.symbols(
    'z1 z2 P1 P2 V1 V2'
)

HB, hturb = sp.symbols('HB hturb')

alfa1, alfa2 = sp.symbols('alfa1 alfa2')

def massaEspecifica():
    return sp.Eq(rho, m / volume)

def pesoEspecifico():
    return sp.Eq(gama, rho * g )

def pressaoHidrostatica():
    return sp.Eq(P, P0 + rho * g * h)

def perdaPressao():
    return sp.Eq(deltaP, rho * g * hT)

def areaSecao():
    return sp.Eq(A, sp.pi * D**2 / 4)

def vazao():
    return sp.Eq(Q, V * A)

def vazaoMassica():
    return sp.Eq(m_dot, rho * Q)

def viscosidade():
    return sp.Eq(nu, mu / rho)

def reynolds():
    return sp.Eq(Re, rho * V * D / mu)

def rugosidadeRelativa():
    return sp.Eq(r, epsilon / D)

def atritoLaminar():
    return sp.Eq(f, 64/Re)

def atritoColebrook():
    return sp.Eq(
        1 / sp.sqrt(f),
        -2 * sp.log(
            r / sp.Rational(37,10)
            + sp.Rational(251, 100) / (Re * sp.sqrt(f)),
            10
            )
    )

def atrito_haaland():
    termo = (
        (r / sp.Rational(37,10)) ** sp.Rational(111, 100)
        + sp.Rational(69, 10) / Re
    )
    return sp.Eq(
        f,
        (-sp.Rational(18, 10) * sp.log(termo, 10)) **(-2)
    )

def perdaDistribuida():
    return sp.Eq(hf, f * (L/D) * (V**2 / (2 * g)))

def perdaLocalizada():
    return sp.Eq(hl, K * V**2 / (2 * g))

def perdaTotal():
    return sp.Eq(hT, hf + hl)

def coeficiente(acessorios):
    return(sum(quantidade * coeficiente for quantidade, coeficiente in acessorios))

def bernoulliPerdas():
    return sp.Eq(
        z1 + P1 / (rho * g) + alfa1 * V1**2 / (2 * g),
        z2 + P2 / (rho * g) + alfa2 * V2**2 / (2 * g) + hT
    )

def bernoulliReservatorios():
    return sp.Eq(z1 - z2, hT)

def comprimento_maximo():
    return sp.Eq(
        L,
        (D / f) * (
            2 * g * (z1 - z2) / V**2 - K
        )
    )

def bernoulli():
    return sp.Eq(
        z1 + P1 / (rho * g) + alfa1 * V1**2 / (2 * g) + HB,
        z2 + P2 / (rho * g) + alfa2 * V2**2 / (2 * g) + hT + hturb
    )

E, y, b_canal, yc, Emin = sp.symbols(
    "E y b_canal yc Emin"
)

def energiaEspecifica():
    return sp.Eq(
        E,
        y + Q**2 / (2 * g * b_canal**2 * y**2)
    )


def profundidadeCritica():
    return sp.Eq(
        yc,
        (Q**2 / (g * b_canal**2)) ** sp.Rational(1, 3)
    )


def energiaMinima():
    return sp.Eq(
        Emin,
        sp.Rational(3, 2) * yc
    )