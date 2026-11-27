
import sympy as sp
import hidraulica as hi

a, b, c = sp.symbols("a b c")
H0, k, R, Hest = sp.symbols("H0 k R Hest")
HS = sp.Symbol("HS")

Ph, Peixo, Peletrica = sp.symbols(
    "Ph Peixo Peletrica"
)
eta, eta_motor = sp.symbols("eta eta_motor")

HB1, HB2, HBtotal = sp.symbols(
    "HB1 HB2 HBtotal"
)
QB1, QB2, QBtotal = sp.symbols(
    "QB1 QB2 QBtotal"
)

N1, N2 = sp.symbols("N1 N2")
Q1, Q2 = sp.symbols("Q1 Q2")
H1, H2 = sp.symbols("H1 H2")
Pot1, Pot2 = sp.symbols("Pot1 Pot2")

NPSHd, NPSHr = sp.symbols("NPSHd NPSHr")
Patm, Pv = sp.symbols("Patm Pv")
zs, zb, hfs = sp.symbols("zs zb hfs")

def alturaManometrica():
    return sp.Eq(
        hi.HB,
        (hi.P2 - hi.P1) / (hi.rho * hi.g)
        + (
            hi.alfa2 * hi.V2**2
            - hi.alfa1 * hi.V1**2
        ) / (2 * hi.g)
        + (hi.z2 - hi.z1)
        + hi.hT
        + hi.hturb
    )

def curvaBomba():
    return sp.Eq(
        hi.HB,
        a + b * hi.Q + c * hi.Q**2
    )

def curvaBombaSimplificada():
    return sp.Eq(
        hi.HB,
        H0 - k * hi.Q**2
    )

def curvaSistema():
    return sp.Eq(
        HS,
        Hest + R * hi.Q**2
    )

def pontoOperacao():
    return sp.Eq(
        a + b * hi.Q + c * hi.Q**2,
        Hest + R * hi.Q**2
    )

def pontoOperacaoSimplificado():
    return sp.Eq(
        H0 - k * hi.Q**2,
        Hest + R * hi.Q**2
    )

def resistenciaHidraulica():
    return sp.Eq(
        R,
        8 / (hi.g * sp.pi**2 * hi.D**4)
        * (hi.f * hi.L / hi.D + hi.K)
    )

def potenciaHidraulica():
    return sp.Eq(
        Ph,
        hi.rho * hi.g * hi.Q * hi.HB
    )

def potenciaEixo():
    return sp.Eq(
        Peixo,
        Ph / eta
    )

def potenciaEletrica():
    return sp.Eq(
        Peletrica,
        Peixo / eta_motor
    )

def bombasSerie():
    return sp.Eq(
        HBtotal,
        HB1 + HB2
    )

def vazaoSerie():
    return sp.Eq(
        QB1,
        QB2
    )

def bombasParalelo():
    return sp.Eq(
        QBtotal,
        QB1 + QB2
    )

def alturaParalelo():
    return sp.Eq(
        HB1,
        HB2
    )

def afinidadeVazao():
    return sp.Eq(
        Q2 / Q1,
        N2 / N1
    )

def afinidadeAltura():
    return sp.Eq(
        H2 / H1,
        (N2 / N1)**2
    )

def afinidadePotencia():
    return sp.Eq(
        Pot2 / Pot1,
        (N2 / N1)**3
    )

def npshDisponivel():
    return sp.Eq(
        NPSHd,
        Patm / (hi.rho * hi.g)
        + zs - zb
        - hfs
        - Pv / (hi.rho * hi.g)
    )

def margemNPSH():
    return sp.Eq(
        sp.Symbol("margemNPSH"),
        NPSHd - NPSHr
    )