import math
import os

import numpy as np
import sympy as sp
import matplotlib.pyplot as plt

from scipy.optimize import least_squares

import hidraulica as hi
import bombas as bo

eq_hf = sp.solve(
    hi.perdaDistribuida(), hi.hf
)[0]

calc_hf = sp.lambdify(
    (hi.f, hi.L, hi.D, hi.V, hi.g),
    eq_hf,
    "numpy"
)
eq_hl = sp.solve(
    hi.perdaLocalizada(), hi.hl
)[0]

calc_hl = sp.lambdify(
    (hi.K, hi.V, hi.g),
    eq_hl,
    "numpy"
)

eq_laminar = sp.solve(
    hi.atritoLaminar(), hi.f
)[0]

calc_laminar = sp.lambdify(
    hi.Re, eq_laminar, "numpy"
)

eq_haaland = sp.solve(
    hi.atrito_haaland(), hi.f
)[0]

calc_haaland = sp.lambdify(
    (hi.Re, hi.r),
    eq_haaland,
    "numpy"
)

calc_bomba = sp.lambdify(
    (hi.Q, bo.a, bo.b, bo.c),
    bo.curvaBomba().rhs,
    "numpy"
)

calc_bomba_simples = sp.lambdify(
    (hi.Q, bo.H0, bo.k),
    bo.curvaBombaSimplificada().rhs,
    "numpy"
)

def fatorAtrito(Re, r, metodo="haaland"):

    if Re <= 0:
        return 0.0

    if Re < 2300:
        return float(calc_laminar(Re))

    if metodo == "haaland":
        return float(calc_haaland(Re, r))

    if metodo == "colebrook":
        equacao = hi.atritoColebrook()

        expressao = (
            equacao.lhs - equacao.rhs
        ).subs({
            hi.Re: Re,
            hi.r: r
        })

        inicial = float(calc_haaland(Re, r))

        resultado = sp.nsolve(
            expressao,
            hi.f,
            inicial
        )

        valor = float(resultado)

        if valor <= 0:
            raise ValueError(
                "Fator de atrito inválido."
            )

        return valor

    raise ValueError(
        f"Método de atrito desconhecido: {metodo}"
    )

def alturaBomba(bomba, Q):

    if bomba is None:
        return 0.0

    tipo = bomba.get("tipo", "simplificada")

    if tipo == "simplificada":
        return float(calc_bomba_simples(
            Q,
            bomba["H0"],
            bomba["k"]
        ))

    if tipo == "polinomial":
        return float(calc_bomba(
            Q,
            bomba["a"],
            bomba["b"],
            bomba["c"]
        ))

    raise ValueError(
        f"Tipo de bomba desconhecido: {tipo}"
    )

def calcularTrecho(
    trecho,
    Q,
    rho,
    mu,
    g,
    metodo_atrito="haaland"
):

    D = trecho["D"]
    L = trecho["L"]
    epsilon = trecho.get("epsilon", 0.0)

    K = trecho.get("K", 0.0)

    if "acessorios" in trecho:
        K += hi.coeficiente(
            trecho["acessorios"]
        )

    A = math.pi * D**2 / 4

    V = Q / A
    Re = rho * abs(V) * D / mu
    r = epsilon / D

    if Re > 0:
        f = fatorAtrito(
            Re, r, metodo_atrito
        )
    else:
        f = 0.0

    if abs(Q) < 1e-14:
        hf = 0.0

    elif Re < 2300:

        hf = (
            128 * mu * L * abs(Q)
            / (math.pi * rho * g * D**4)
        )

    else:
        hf = float(calc_hf(
            f, L, D, abs(V), g
        ))

    hl = float(calc_hl(
        K, abs(V), g
    ))

    hT = hf + hl

    perda_assinada = math.copysign(
        hT, Q
    ) if Q != 0 else 0.0

    bomba = trecho.get("bomba")

    HB = alturaBomba(
        bomba, max(Q, 0.0)
    )

    return {
        "Q": Q,
        "A": A,
        "V": V,
        "Re": Re,
        "r": r,
        "f": f,
        "K": K,
        "hf": hf,
        "hl": hl,
        "hT": hT,
        "perda_assinada": perda_assinada,
        "HB": HB
    }

def validarRede(nos, trechos):

    if not nos or not trechos:
        raise ValueError(
            "A rede deve possuir nós e trechos."
        )

    if not any(
        "H" in dados for dados in nos.values()
    ):
        raise ValueError(
            "Informe a carga hidráulica "
            "de pelo menos um reservatório."
        )

    for nome, dados in nos.items():

        if "z" not in dados:
            raise ValueError(
                f"Informe a cota z do nó {nome}."
            )

        if (
            "H" in dados
            and "demanda" in dados
            and dados["demanda"] != 0
        ):
            raise ValueError(
                f"O nó {nome} tem carga fixa "
                "e demanda. Use um nó separado "
                "para representar esse consumo."
            )

    for nome, trecho in trechos.items():

        origem = trecho["origem"]
        destino = trecho["destino"]

        if origem not in nos or destino not in nos:
            raise ValueError(
                f"Trecho {nome}: nó inexistente."
            )

        if origem == destino:
            raise ValueError(
                f"Trecho {nome}: origem e "
                "destino são iguais."
            )

        if trecho["D"] <= 0 or trecho["L"] < 0:
            raise ValueError(
                f"Trecho {nome}: geometria inválida."
            )

        if trecho.get("epsilon", 0) < 0:
            raise ValueError(
                f"Trecho {nome}: rugosidade inválida."
            )

        if trecho.get("bomba") is not None:
            bomba = trecho["bomba"]

            tipo = bomba.get(
                "tipo", "simplificada"
            )

            if tipo == "simplificada":
                if bomba["k"] < 0:
                    raise ValueError(
                        f"Bomba do trecho {nome}: "
                        "k deve ser não negativo."
                    )

            elif tipo != "polinomial":
                raise ValueError(
                    f"Tipo de bomba inválido: {tipo}"
                )

    adjacencias = {
        nome: set() for nome in nos
    }

    for trecho in trechos.values():
        a = trecho["origem"]
        b = trecho["destino"]

        adjacencias[a].add(b)
        adjacencias[b].add(a)

    visitados = set()
    pilha = [
        nome for nome, dados in nos.items()
        if "H" in dados
    ]

    while pilha:
        atual = pilha.pop()

        if atual in visitados:
            continue

        visitados.add(atual)
        pilha.extend(adjacencias[atual])

    if len(visitados) != len(nos):
        raise ValueError(
            "Existem nós sem ligação com "
            "um reservatório de carga conhecida."
        )

def simularRede(
    nos,
    trechos,
    rho=998.2,
    mu=1.005e-3,
    g=9.81,
    metodo_atrito="haaland",
    vazao_inicial=0.01
):

    validarRede(nos, trechos)

    if rho <= 0 or mu <= 0 or g <= 0:
        raise ValueError(
            "Propriedades físicas inválidas."
        )

    if vazao_inicial <= 0:
        raise ValueError(
            "A vazão inicial deve ser positiva."
        )

    if metodo_atrito not in (
        "haaland", "colebrook"
    ):
        raise ValueError(
            "Método de atrito inválido."
        )

    nomes_trechos = list(trechos)

    nos_livres = [
        nome for nome, dados in nos.items()
        if "H" not in dados
    ]

    nQ = len(nomes_trechos)

    indice_Q = {
        nome: i
        for i, nome in enumerate(nomes_trechos)
    }

    indice_H = {
        nome: nQ + i
        for i, nome in enumerate(nos_livres)
    }

    H_conhecidos = [
        dados["H"]
        for dados in nos.values()
        if "H" in dados
    ]

    H_inicial = sum(H_conhecidos) / len(
        H_conhecidos
    )

    x0 = np.array(
        [vazao_inicial] * nQ
        + [H_inicial] * len(nos_livres),
        dtype=float
    )

    limites_inf = np.full(
        len(x0), -np.inf
    )

    limites_sup = np.full(
        len(x0), np.inf
    )

    for nome in nomes_trechos:
        i = indice_Q[nome]

        if trechos[nome].get("bomba") is not None:
            limites_inf[i] = 0.0

    def cargaNo(nome, x):

        if "H" in nos[nome]:
            return nos[nome]["H"]

        return x[indice_H[nome]]

    def residuos(x):

        erros = []

        for nome in nomes_trechos:

            trecho = trechos[nome]
            Q = x[indice_Q[nome]]

            origem = trecho["origem"]
            destino = trecho["destino"]

            Hi = cargaNo(origem, x)
            Hj = cargaNo(destino, x)

            calculo = calcularTrecho(
                trecho,
                Q,
                rho,
                mu,
                g,
                metodo_atrito
            )

            erro = (
                Hi
                + calculo["HB"]
                - Hj
                - calculo["perda_assinada"]
            )

            erros.append(erro)

        for nome in nos_livres:

            entrada = 0.0
            saida = 0.0

            for trecho_nome in nomes_trechos:

                trecho = trechos[trecho_nome]
                Q = x[indice_Q[trecho_nome]]

                if trecho["destino"] == nome:
                    entrada += Q

                if trecho["origem"] == nome:
                    saida += Q

            demanda = nos[nome].get(
                "demanda", 0.0
            )

            erro = entrada - saida - demanda

            erros.append(
                erro / vazao_inicial
            )

        return np.array(
            erros, dtype=float
        )

    solucao = least_squares(
        residuos,
        x0,
        bounds=(limites_inf, limites_sup),
        max_nfev=3000,
        ftol=1e-11,
        xtol=1e-11,
        gtol=1e-11
    )

    x = solucao.x

    resultados_nos = {}

    for nome, dados in nos.items():

        H = float(cargaNo(nome, x))
        z = dados["z"]

        P = rho * g * (H - z)

        resultados_nos[nome] = {
            "H": H,
            "z": z,
            "P": P
        }

    resultados_trechos = {}

    for nome, trecho in trechos.items():

        Q = float(x[indice_Q[nome]])

        resultados_trechos[nome] = (
            calcularTrecho(
                trecho,
                Q,
                rho,
                mu,
                g,
                metodo_atrito
            )
        )

    erros_finais = residuos(x)

    erros_energia = erros_finais[:nQ]
    erros_continuidade = (
        erros_finais[nQ:] * vazao_inicial
    )

    max_energia = (
        float(np.max(np.abs(erros_energia)))
        if len(erros_energia) else 0.0
    )

    max_vazao = (
        float(np.max(np.abs(erros_continuidade)))
        if len(erros_continuidade) else 0.0
    )

    bombas_validas = all(
        resultados_trechos[nome]["HB"] >= -1e-9
        for nome, trecho in trechos.items()
        if trecho.get("bomba") is not None
    )

    convergiu = (
        solucao.success
        and max_energia < 1e-5
        and max_vazao < 1e-7
        and bombas_validas
    )
    return {
        "convergiu": convergiu,
        "mensagem": solucao.message,
        "nos": resultados_nos,
        "trechos": resultados_trechos,
        "erro_energia": max_energia,
        "erro_vazao": max_vazao
    }

def mostrarRede(resultados):

    print("\n" + "=" * 55)
    print("SIMULAÇÃO DE REDE HIDRÁULICA")
    print("=" * 55)

    print(
        "\nConvergência:",
        "SIM" if resultados["convergiu"] else "NÃO"
    )

    print("\nRESULTADOS DOS NÓS:")

    for nome, dados in resultados["nos"].items():

        print(f"\nNó: {nome}")
        print(f"  Carga H = {dados['H']:.2f} m")
        print(f"  Cota z = {dados['z']:.2f} m")
        print(f"  Pressão = {dados['P']:.2f} Pa")

    print("\nRESULTADOS DOS TRECHOS:")

    for nome, dados in resultados["trechos"].items():

        print(f"\nTrecho: {nome}")
        print(f"  Vazão = {dados['Q']:.6f} m³/s")
        print(f"  Velocidade = {dados['V']:.4f} m/s")
        print(f"  Reynolds = {dados['Re']:.2f}")
        print(f"  Fator de atrito = {dados['f']:.6f}")
        print(f"  Perda distribuída = {dados['hf']:.4f} m")
        print(f"  Perda localizada = {dados['hl']:.4f} m")
        print(f"  Perda total = {dados['hT']:.4f} m")
        print(f"  Altura da bomba = {dados['HB']:.4f} m")

    print("\nVERIFICAÇÃO NUMÉRICA:")
    print(
        f"Erro máximo de energia = "
        f"{resultados['erro_energia']:.6e} m"
    )

    print(
        f"Erro máximo de vazão = "
        f"{resultados['erro_vazao']:.6e} m³/s"
    )

    if not resultados["convergiu"]:
        print(
            "\nATENÇÃO: solução não validada. "
            "Confira os dados e as condições da rede."
        )


import matplotlib.pyplot as plt





def gerarGraficos(
    *args,
    equacao=None,
    eixo_x=None,
    eixo_y=None,
    constantes=None,
    parametro=None,
    valores=None,
    intervalo_x=None,
    intervalo_y=None,
    dados_grafico=None,
    pontos_criticos=False,
    titulo=None,
    salvar=False,
    arquivo=None,
    mostrar=True,
    capitulo_exercicio=None,
    numero_exercicio=None,
    item_exercicio=""
):
    constantes = constantes or {}

    modo_rede = (
        len(args) >= 3
        and all(isinstance(a, dict) for a in args[:3])
        and "nos" in args[2]
        and "trechos" in args[2]
    )

    if modo_rede:
        nos, trechos, resultados = args[:3]

        if not resultados.get("convergiu", False):
            raise ValueError("A simulação não convergiu.")

        fig, axs = plt.subplots(
            2, 2, figsize=(16, 10),
            constrained_layout=True
        )
        fig.suptitle(
            titulo or "Simulação de Rede Hidráulica",
            fontsize=17
        )

        nomes_t = list(resultados["trechos"])
        nomes_n = list(resultados["nos"])

        ax = axs[0, 0]
        encontrou = False

        for nome, trecho in trechos.items():
            bomba = trecho.get("bomba")
            if bomba is None:
                continue

            encontrou = True
            op = resultados["trechos"][nome]
            qop, hop = op["Q"], op["HB"]

            qs = np.linspace(
                0, max(abs(qop) * 1.8, 0.001), 300
            )
            hs = np.array([
                alturaBomba(bomba, q) for q in qs
            ])

            ax.plot(
                qs, np.where(hs >= 0, hs, np.nan),
                label=f"Bomba: {nome}"
            )
            ax.scatter(qop, hop, color="red", zorder=5)
            ax.annotate(
                f"Q = {qop:.5f}\nH = {hop:.2f}",
                (qop, hop), xytext=(10, 12),
                textcoords="offset points"
            )

        if encontrou:
            ax.legend()
        else:
            ax.text(
                0.5, 0.5, "Rede sem bombas",
                ha="center", va="center",
                transform=ax.transAxes
            )

        ax.set(
            title="Curvas das bombas",
            xlabel="Vazão (m³/s)",
            ylabel="Altura manométrica (m)"
        )
        ax.grid(alpha=0.3)

        ax = axs[0, 1]
        qs = [
            resultados["trechos"][n]["Q"]
            for n in nomes_t
        ]
        barras = ax.barh(nomes_t, qs)
        ax.bar_label(barras, fmt="%.5f", padding=4)
        ax.invert_yaxis()
        ax.margins(x=0.2)
        ax.set(
            title="Distribuição de vazão",
            xlabel="Vazão (m³/s)"
        )
        ax.grid(axis="x", alpha=0.3)

        ax = axs[1, 0]
        pos = np.arange(len(nomes_n))

        cargas = [
            resultados["nos"][n]["H"]
            for n in nomes_n
        ]
        cotas = [
            resultados["nos"][n]["z"]
            for n in nomes_n
        ]

        ax.plot(
            pos, cargas, "o-",
            label="Carga piezométrica"
        )
        ax.plot(
            pos, cotas, "s--",
            label="Cota geométrica"
        )
        ax.set_xticks(pos, nomes_n, rotation=20)
        ax.set(
            title="Cargas hidráulicas",
            ylabel="Altura (m)"
        )
        ax.margins(y=0.15)
        ax.legend()
        ax.grid(alpha=0.3)

        ax = axs[1, 1]
        hf = np.array([
            resultados["trechos"][n]["hf"]
            for n in nomes_t
        ])
        hl = np.array([
            resultados["trechos"][n]["hl"]
            for n in nomes_t
        ])

        pos = np.arange(len(nomes_t))
        ax.bar(pos, hf, label="Distribuída")
        ax.bar(
            pos, hl, bottom=hf,
            label="Localizada"
        )

        for i, total in enumerate(hf + hl):
            ax.annotate(
                f"{total:.3f} m",
                (i, total),
                xytext=(0, 5),
                textcoords="offset points",
                ha="center"
            )

        ax.set_xticks(pos, nomes_t, rotation=20)
        ax.set_ylim(
            0, max(float(np.max(hf + hl)) * 1.25, 0.01)
        )
        ax.set(
            title="Perdas de carga",
            ylabel="Perda (m)"
        )
        ax.legend()
        ax.grid(axis="y", alpha=0.3)

    elif equacao is not None:

        if eixo_x is None or eixo_y is None:
            raise ValueError("Informe eixo_x e eixo_y.")

        if isinstance(eixo_x, str):
            eixo_x = sp.Symbol(eixo_x)
        if isinstance(eixo_y, str):
            eixo_y = sp.Symbol(eixo_y)
        if isinstance(parametro, str):
            parametro = sp.Symbol(parametro)

        equacoes = (
            list(equacao)
            if isinstance(equacao, (list, tuple))
            else [equacao]
        )

        if parametro is not None and valores is None:
            raise ValueError(
                "Informe os valores do parâmetro."
            )

        valores = list(valores) if valores is not None else [None]

        for intervalo in (intervalo_x, intervalo_y):
            if intervalo is not None and intervalo[0] >= intervalo[1]:
                raise ValueError("Intervalo inválido.")

        curvas = []
        criticos = []
        implicitas = []

        for indice, eq in enumerate(equacoes):
            expr = (
                eq.lhs - eq.rhs
                if isinstance(eq, sp.Equality)
                else sp.sympify(eq)
            ).subs(constantes)

            for valor in valores:
                atual = (
                    expr.subs(parametro, valor)
                    if parametro is not None else expr
                )

                faltantes = (
                    atual.free_symbols - {eixo_x, eixo_y}
                )
                if faltantes:
                    raise ValueError(
                        f"Variáveis sem valores: {faltantes}"
                    )

                legenda = (
                    f"{parametro} = {valor}"
                    if parametro is not None
                    else f"Equação {indice + 1}"
                )
                if len(equacoes) > 1:
                    legenda += f" | Curva {indice + 1}"

                try:
                    ramos = sp.solve(atual, eixo_x)
                except (ValueError, TypeError, NotImplementedError):
                    ramos = []

                validos = 0

                for ramo in ramos:
                    if (
                        ramo.has(eixo_x)
                        or ramo.free_symbols - {eixo_y}
                    ):
                        continue

                    try:
                        funcao = sp.lambdify(
                            eixo_y, ramo, "numpy"
                        )
                    except (TypeError, ValueError):
                        continue

                    curvas.append((funcao, legenda))
                    validos += 1

                    if pontos_criticos:
                        try:
                            derivada = sp.diff(ramo, eixo_y)
                            raizes = sp.solve(
                                derivada, eixo_y
                            )
                        except (
                            ValueError,
                            TypeError,
                            NotImplementedError
                        ):
                            raizes = []

                        for raiz in raizes:
                            try:
                                yy = complex(sp.N(raiz))
                                if abs(yy.imag) > 1e-9:
                                    continue

                                yy = float(yy.real)

                                xx = complex(sp.N(
                                    ramo.subs(eixo_y, yy)
                                ))
                                segunda = complex(sp.N(
                                    sp.diff(
                                        ramo, eixo_y, 2
                                    ).subs(eixo_y, yy)
                                ))

                                if (
                                    np.isfinite(xx.real)
                                    and abs(xx.imag) < 1e-9
                                    and abs(segunda.imag) < 1e-9
                                    and segunda.real > 0
                                ):
                                    criticos.append((
                                        float(xx.real),
                                        yy,
                                        legenda
                                    ))
                            except (
                                ValueError,
                                TypeError,
                                OverflowError
                            ):
                                pass

                if validos == 0:
                    implicitas.append((atual, legenda))

        if intervalo_y is None:
            referencias_y = [
                abs(y)
                for _, y, _ in criticos
                if np.isfinite(y)
            ]

            escala_y = max(referencias_y, default=1.0)
            escala_y = max(escala_y, 1e-10)

            ymin = max(escala_y * 0.001, 1e-12)
            ymax = escala_y * 5.0
        else:
            ymin, ymax = intervalo_y

        ys = np.linspace(ymin, ymax, 2200)
        dados_curvas = []

        for funcao, legenda in curvas:
            with np.errstate(
                divide="ignore",
                invalid="ignore",
                over="ignore"
            ):
                try:
                    xs = np.asarray(
                        funcao(ys),
                        dtype=np.complex128
                    )

                    if xs.ndim == 0:
                        xs = np.full(
                            ys.shape, xs,
                            dtype=np.complex128
                        )

                    xs = np.broadcast_to(xs, ys.shape)
                    xs = np.where(
                        (np.abs(xs.imag) < 1e-9)
                        & np.isfinite(xs.real),
                        xs.real, np.nan
                    )

                    dados_curvas.append((
                        xs, ys, legenda
                    ))

                except (
                    ValueError,
                    TypeError,
                    OverflowError
                ):
                    continue

        if intervalo_x is None:
            referencias_x = [
                x for x, _, _ in criticos
                if np.isfinite(x)
            ]

            for xs, _, _ in dados_curvas:
                finitos = xs[np.isfinite(xs)]

                if finitos.size:
                    referencias_x.append(
                        float(np.median(finitos))
                    )
                    referencias_x.append(
                        float(np.percentile(finitos, 75))
                    )

            if referencias_x:
                menor = min(referencias_x)
                maior = max(referencias_x)
                amplitude = max(
                    maior - menor,
                    abs(maior) * 0.1,
                    1e-8
                )

                xmin = (
                    0 if menor >= 0
                    else menor - 0.15 * amplitude
                )
                xmax = maior + 0.25 * amplitude
            else:
                xmin, xmax = 0.0, 1.0
        else:
            xmin, xmax = intervalo_x

        fig, ax = plt.subplots(
            figsize=(10, 7),
            constrained_layout=True
        )

        desenhou = False

        for xs, yy, legenda in dados_curvas:
            visiveis = np.where(
                (xs >= xmin) & (xs <= xmax),
                xs, np.nan
            )

            if np.any(np.isfinite(visiveis)):
                ax.plot(
                    visiveis, yy,
                    linewidth=2,
                    label=legenda
                )
                desenhou = True

        if implicitas:
            X, Y = np.meshgrid(
                np.linspace(xmin, xmax, 350),
                np.linspace(ymin, ymax, 350)
            )

            for expr, legenda in implicitas:
                try:
                    funcao = sp.lambdify(
                        (eixo_x, eixo_y),
                        expr, "numpy"
                    )

                    with np.errstate(
                        divide="ignore",
                        invalid="ignore",
                        over="ignore"
                    ):
                        Z = np.asarray(
                            funcao(X, Y),
                            dtype=np.complex128
                        )
                        Z = np.broadcast_to(
                            Z, X.shape
                        )
                        Z = np.where(
                            np.abs(Z.imag) < 1e-9,
                            Z.real, np.nan
                        )

                    if np.any(np.isfinite(Z)):
                        ax.contour(
                            X, Y, Z,
                            levels=[0]
                        )
                        desenhou = True

                except (
                    ValueError,
                    TypeError,
                    OverflowError
                ):
                    continue

        if pontos_criticos:
            print("\nPONTOS CRÍTICOS ENCONTRADOS:")

            encontrados = set()

            for x, y, legenda in criticos:
                chave = (
                    round(x, 10),
                    round(y, 10),
                    legenda
                )

                if chave in encontrados:
                    continue

                encontrados.add(chave)

                print(
                    f"{legenda} | "
                    f"{eixo_x} = {x:.6f} | "
                    f"{eixo_y} = {y:.6f}"
                )

                if (
                    xmin <= x <= xmax
                    and ymin <= y <= ymax
                ):
                    ax.scatter(
                        x, y,
                        color="black",
                        s=35,
                        zorder=5
                    )

            if not encontrados:
                print("Nenhum mínimo interior encontrado.")

        if not desenhou:
            plt.close(fig)
            raise ValueError(
                "Nenhuma curva real pôde ser desenhada."
            )

        ax.set_xlim(xmin, xmax)
        ax.set_ylim(ymin, ymax)
        ax.set_xlabel(str(eixo_x))
        ax.set_ylabel(str(eixo_y))
        ax.set_title(
            titulo or "Gráfico das Equações"
        )
        ax.grid(alpha=0.3)

        if ax.get_legend_handles_labels()[0]:
            ax.legend()

    elif dados_grafico is not None:
        fig, ax = plt.subplots(
            figsize=(10, 7),
            constrained_layout=True
        )

        for serie in dados_grafico:
            xs = np.asarray(serie["x"], dtype=float)
            ys = np.asarray(serie["y"], dtype=float)

            if xs.shape != ys.shape:
                raise ValueError(
                    "Os vetores X e Y devem ter "
                    "o mesmo tamanho."
                )

            ax.plot(
                xs, ys,
                marker=serie.get("marker"),
                linestyle=serie.get("linestyle", "-"),
                label=serie.get("nome", "Série")
            )

        ax.set_title(
            titulo or "Resultados da Simulação"
        )
        ax.set_xlabel(str(eixo_x or "X"))
        ax.set_ylabel(str(eixo_y or "Y"))

        if intervalo_x is not None:
            ax.set_xlim(intervalo_x)
        if intervalo_y is not None:
            ax.set_ylim(intervalo_y)

        if ax.get_legend_handles_labels()[0]:
            ax.legend()

        ax.grid(alpha=0.3)

    else:
        raise ValueError(
            "Informe uma rede, uma equação "
            "ou dados numéricos."
        )

    if salvar:

        pasta_projeto = os.path.dirname(
            os.path.abspath(__file__)
        )

        pasta_graficos = os.path.join(
            pasta_projeto,
            "graficos"
        )

        os.makedirs(
            pasta_graficos,
            exist_ok=True
        )

        if arquivo is None:
            from datetime import datetime

            identificador = (
                f"ex_{str(numero_exercicio).replace('.', '_')}"
                if numero_exercicio is not None
                else "grafico"
            )

            arquivo = (
                f"{identificador}_"
                f"{datetime.now():%Y%m%d_%H%M%S_%f}.png"
            )
            
        if os.path.basename(arquivo) != arquivo:
            raise ValueError(
                "Informe apenas o nome do arquivo, "
                "sem diretórios."
            )

        caminho = os.path.join(
            pasta_graficos,
            arquivo
        )

        fig.savefig(
            caminho,
            dpi=300,
            bbox_inches="tight"
        )

        print(
            f"\nGráfico salvo em: {caminho}"
        )

        if numero_exercicio is not None:

            if capitulo_exercicio is None:
                raise ValueError(
                    "Informe capitulo_exercicio "
                    "para associar o gráfico ao BD."
                )

            from graficos_db import (
                registrar_grafico
            )

            grafico_id = registrar_grafico(
                capitulo=capitulo_exercicio,
                numero=numero_exercicio,
                item=item_exercicio,
                titulo=(
                    titulo
                    or f"Gráfico do exercício "
                       f"{numero_exercicio}"
                ),
                caminho=caminho
            )

            print(
                f"Gráfico associado ao "
                f"exercício {numero_exercicio}. "
                f"ID no banco: {grafico_id}"
            )

    if mostrar:
        plt.show()
    else:
        plt.close(fig)

    return fig
