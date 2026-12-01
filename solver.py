
import math
import sympy as sp

import hidraulica as hi
import bombas as bo

EQUACOES_BASICAS = [
    "massaEspecifica",
    "pesoEspecifico",
    "pressaoHidrostatica",
    "perdaPressao",
    "areaSecao",
    "vazao",
    "vazaoMassica",
    "viscosidade",
    "reynolds",
    "rugosidadeRelativa",
    "perdaDistribuida",
    "perdaLocalizada",
    "perdaTotal"
]

BERNOULLI = {
    "perdas": "bernoulliPerdas",
    "reservatorios": "bernoulliReservatorios",
    "geral": "bernoulli"
}

MODOS_BOMBA = {
    "altura": [
        "alturaManometrica"
    ],

    "curva": [
        "curvaBomba"
    ],

    "curva_simplificada": [
        "curvaBombaSimplificada"
    ],

    "sistema": [
        "curvaSistema"
    ],

    "ponto": [
        "pontoOperacao",
        "curvaBomba",
        "curvaSistema"
    ],

    "ponto_simplificado": [
        "pontoOperacaoSimplificado",
        "curvaBombaSimplificada",
        "curvaSistema"
    ],

    "resistencia": [
        "resistenciaHidraulica"
    ],

    "potencia": [
        "potenciaHidraulica",
        "potenciaEixo",
        "potenciaEletrica"
    ],

    "serie": [
        "bombasSerie",
        "vazaoSerie"
    ],

    "paralelo": [
        "bombasParalelo",
        "alturaParalelo"
    ],

    "afinidade": [
        "afinidadeVazao",
        "afinidadeAltura",
        "afinidadePotencia"
    ],

    "npsh": [
        "npshDisponivel",
        "margemNPSH"
    ]
}

NAO_NEGATIVAS = {
    "rho", "m", "volume", "gama", "g",
    "A", "D", "Q", "V", "m_dot",
    "nu", "mu", "Re", "r", "epsilon",
    "f", "L", "K", "hf", "hl", "hT",
    "deltaP", "HB", "hturb",
    "alfa1", "alfa2",
    "Ph", "Peixo", "Peletrica",
    "eta", "eta_motor",
    "HB1", "HB2", "HBtotal",
    "QB1", "QB2", "QBtotal",
    "N1", "N2", "Q1", "Q2",
    "H1", "H2", "Pot1", "Pot2",
    "NPSHd", "NPSHr", "Pv",
    "hfs", "R", "k",
    "E", "y", "b_canal", "yc", "Emin"
}

def identificarModosBomba(dados):

    conhecidos = {
        chave.name if isinstance(chave, sp.Symbol) else chave
        for chave in dados
    }

    modos_identificados = []

    for modo, funcoes in MODOS_BOMBA.items():

        for nome in funcoes:

            equacao = getattr(bo, nome)()

            variaveis = {
                simbolo.name
                for simbolo in equacao.free_symbols
            }

            faltantes = variaveis - conhecidos

            if len(faltantes) == 1:

                modos_identificados.append(modo)
                break

    if "QBtotal" in conhecidos:
        if "serie" in modos_identificados:
            modos_identificados.remove("serie")
            
    if {"a", "b", "c"}.issubset(conhecidos):
        if "curva" not in modos_identificados:
            modos_identificados.append("curva")

    if {"H0", "k"}.issubset(conhecidos):
        if "curva_simplificada" not in modos_identificados:
            modos_identificados.append("curva_simplificada")


    return modos_identificados

def carregarEquacoes(
    modo_bernoulli=None,
    modo_bomba=None,
    modo_canal=False
):
    equacoes = []

    if modo_bernoulli not in (None, *BERNOULLI):
        raise ValueError("Modo de Bernoulli inválido.")

    for nome in EQUACOES_BASICAS:
        equacoes.append((
            nome,
            getattr(hi, nome)()
        ))

    if modo_bernoulli:
        nome = BERNOULLI[modo_bernoulli]

        equacoes.append((
            nome,
            getattr(hi, nome)()
        ))

    if modo_bomba is not None:

        if isinstance(modo_bomba, str):
            modos = [modo_bomba]
        else:
            modos = list(modo_bomba)

        adicionadas = set()

        for modo in modos:

            if modo not in MODOS_BOMBA:
                raise ValueError(
                    f"Modo de bomba inválido: {modo}"
                )

            for nome in MODOS_BOMBA[modo]:

                if nome in adicionadas:
                    continue

                equacoes.append((
                    nome,
                    getattr(bo, nome)()
                ))

                adicionadas.add(nome)

    if modo_canal:
        for nome in (
            "energiaEspecifica",
            "profundidadeCritica",
            "energiaMinima"
        ):
            equacoes.append((
                nome,
                getattr(hi, nome)()
            ))

    for nome, equacao in equacoes:
        if not isinstance(equacao, sp.Equality):
            raise TypeError(
                f"{nome}() deve retornar sp.Eq()"
            )

    return equacoes

def numeroReal(expressao):
    try:
        expressao = sp.N(expressao, 15)

        if expressao.free_symbols:
            return None

        numero = complex(expressao)

        if not (
            math.isfinite(numero.real)
            and math.isfinite(numero.imag)
        ):
            return None

        tolerancia = 1e-10 * max(
            1.0, abs(numero.real)
        )

        if abs(numero.imag) > tolerancia:
            return None

        return float(numero.real)

    except (
        TypeError,
        ValueError,
        OverflowError
    ):
        return None

def resolverEquacao(
    equacao,
    variavel,
    conhecidos,
    retornar_todas=False
):
    expressao = (
        equacao.lhs.subs(conhecidos)
        - equacao.rhs.subs(conhecidos)
    )

    try:
        solucoes = sp.solve(
            expressao,
            variavel
        )

    except (
        NotImplementedError,
        ValueError,
        TypeError
    ):
        return [] if retornar_todas else None

    validas = []

    for solucao in solucoes:

        valor = numeroReal(solucao)

        if valor is None:
            continue

        if variavel.name in NAO_NEGATIVAS:

            if valor < -1e-10:
                continue

            valor = max(0.0, valor)

        if not any(
            math.isclose(
                valor,
                x,
                rel_tol=1e-10,
                abs_tol=1e-12
            )
            for x in validas
        ):
            validas.append(valor)

    validas.sort()

    if retornar_todas:
        return validas

    if len(validas) == 1:
        return validas[0]

    return None

def calcularAtrito(
    reynolds,
    rugosidade=None,
    metodo="haaland"
):
    if reynolds <= 0:
        raise ValueError(
            "Reynolds deve ser positivo."
        )

    if metodo not in ("haaland", "colebrook"):
        raise ValueError(
            "Método de atrito inválido."
        )

    if reynolds < 2300:

        equacao = hi.atritoLaminar()

        resultado = sp.solve(
            equacao.subs(hi.Re, reynolds),
            hi.f
        )[0]

        return float(resultado), "atritoLaminar"

    if rugosidade is None:
        return None, None

    if rugosidade < 0:
        raise ValueError(
            "Rugosidade não pode ser negativa."
        )

    if metodo == "haaland":

        equacao = hi.atrito_haaland()

        equacao = equacao.subs({
            hi.Re: reynolds,
            hi.r: rugosidade
        })

        resultado = sp.solve(
            equacao,
            hi.f
        )[0]

        return float(resultado), "atrito_haaland"

    equacao = hi.atritoColebrook()

    expressao = (
        equacao.lhs - equacao.rhs
    ).subs({
        hi.Re: reynolds,
        hi.r: rugosidade
    })

    funcao = sp.lambdify(
        hi.f,
        expressao,
        "math"
    )

    inferior = 1e-8
    superior = 1.0

    valor_inferior = funcao(inferior)
    valor_superior = funcao(superior)

    if valor_inferior * valor_superior > 0:
        raise ValueError(
            "Não foi possível encontrar "
            "a raiz de Colebrook."
        )

    for _ in range(100):

        meio = (inferior + superior) / 2
        valor_meio = funcao(meio)

        if valor_inferior * valor_meio <= 0:
            superior = meio
        else:
            inferior = meio
            valor_inferior = valor_meio

    return (
        (inferior + superior) / 2,
        "atritoColebrook"
    )

def formatarValor(valor):
    if valor != 0 and abs(valor) < 0.1:
        return f"{valor:.6f}"

    return f"{valor:.2f}"

def validarValorFisico(nome, valor):
    valor = float(valor)

    if not math.isfinite(valor):
        raise ValueError(
            f"{nome} deve ser um número finito."
        )

    positivas = {
        "D", "A", "rho", "mu", "nu",
        "g", "volume", "b_canal"
    }

    if nome in positivas and valor <= 0:
        raise ValueError(
            f"{nome} deve ser maior que zero."
        )

    if nome in ("eta", "eta_motor"):
        if not 0 < valor <= 1:
            raise ValueError(
                f"{nome} = {valor:.6f} é inválido. "
                "O rendimento deve estar entre 0 e 1."
            )

    nao_negativas = {
        "m", "L", "epsilon", "r", "K",
        "Re", "f", "hf", "hl", "hT",
        "y", "yc", "E", "Emin",
        "N1", "N2", "NPSHr"
    }

    if nome in nao_negativas and valor < 0:
        raise ValueError(
            f"{nome} não pode ser negativo."
        )

    return valor    

def verificarDadosConsistentes(equacoes, conhecidos):

    for nome_equacao, equacao in equacoes:

        if not equacao.free_symbols.issubset(
            conhecidos.keys()
        ):
            continue

        diferenca = numeroReal(
            (equacao.lhs - equacao.rhs).subs(conhecidos)
        )

        esquerda = numeroReal(
            equacao.lhs.subs(conhecidos)
        )

        direita = numeroReal(
            equacao.rhs.subs(conhecidos)
        )

        if (
            diferenca is None
            or esquerda is None
            or direita is None
        ):
            raise ValueError(
                f"Não foi possível verificar "
                f"a equação {nome_equacao}."
            )

        if not math.isclose(
            esquerda,
            direita,
            rel_tol=1e-7,
            abs_tol=1e-9
        ):
            raise ValueError(
                f"Dados inconsistentes na equação "
                f"{nome_equacao}: "
                f"{esquerda:.6g} != {direita:.6g}"
            )

def resolver(
    dados,
    objetivo=None,
    modo_bernoulli=None,
    metodo_atrito="haaland",
    max_passos=30,
    modo_bomba=None,
    modo_canal=False,
    retornar_alternativas=False
):
    if metodo_atrito not in ("haaland", "colebrook"):
        raise ValueError(
            "Método de atrito inválido."
        )

    dados = dados.copy()

    if "acessorios" in dados:

        K_calculado = hi.coeficiente(
            dados.pop("acessorios")
        )

        if "K" in dados and not math.isclose(
            float(dados["K"]),
            float(K_calculado),
            rel_tol=1e-9,
            abs_tol=1e-12
        ):
            raise ValueError(
                "K informado difere dos acessórios."
            )

        dados["K"] = K_calculado

    if modo_bomba == "automatico":
        modo_bomba = identificarModosBomba(dados)

    equacoes = carregarEquacoes(
        modo_bernoulli=modo_bernoulli,
        modo_bomba=modo_bomba,
        modo_canal=modo_canal
    )
    simbolos = {}

    for _, equacao in equacoes:
        for simbolo in equacao.free_symbols:
            simbolos[simbolo.name] = simbolo

    conhecidos = {}

    for nome, valor in dados.items():

        if isinstance(nome, sp.Symbol):
            nome = nome.name

        if nome not in simbolos:
            raise ValueError(
                f"Variável desconhecida: {nome}"
            )

        numero = numeroReal(
            sp.sympify(valor)
        )

        if numero is None:
            raise ValueError(
                f"Valor inválido para {nome}: {valor}"
            )

        conhecidos[simbolos[nome]] = validarValorFisico(
            nome,
            numero
        )

    if isinstance(objetivo, sp.Symbol):
        objetivo = objetivo.name

    if (
        objetivo is not None
        and objetivo not in simbolos
    ):
        raise ValueError(
            f"Objetivo desconhecido: {objetivo}"
        )

    verificarDadosConsistentes(
        equacoes,
        conhecidos
    )

    historico = []

    for _ in range(max_passos):

        houve_calculo = False

        for nome, equacao in equacoes:

            faltantes = (
                equacao.free_symbols
                - conhecidos.keys()
            )

            if len(faltantes) != 1:
                continue

            variavel = next(iter(faltantes))

            valor = resolverEquacao(
                equacao,
                variavel,
                conhecidos
            )
            if valor is None:
                continue

            valor = validarValorFisico(
                variavel.name,
                valor
            )

            conhecidos[variavel] = valor

            historico.append(
                f"{nome}: {variavel} = "
                f"{formatarValor(valor)}"
            )

            houve_calculo = True

        simbolo_f = simbolos["f"]
        simbolo_re = simbolos["Re"]
        simbolo_r = simbolos["r"]

        if (
            simbolo_f not in conhecidos
            and simbolo_re in conhecidos
        ):

            valor, formula = calcularAtrito(
                conhecidos[simbolo_re],
                conhecidos.get(simbolo_r),
                metodo_atrito
            )

            if valor is not None:

                valor = validarValorFisico("f", valor)

                conhecidos[simbolo_f] = valor

                historico.append(
                    f"{formula}: f = "
                    f"{formatarValor(valor)}"
                )

                houve_calculo = True

        if objetivo is not None:

            if simbolos[objetivo] in conhecidos:
                break

        if not houve_calculo:
            break

    verificarDadosConsistentes(
        equacoes,
        conhecidos
    )

    resultados = {
        simbolo.name: valor
        for simbolo, valor in conhecidos.items()
    }

    if retornar_alternativas:

        alternativas = {}

        if objetivo is not None:
            simbolo_objetivo = simbolos[objetivo]

            if simbolo_objetivo not in conhecidos:

                solucoes_encontradas = []

                for nome, equacao in equacoes:

                    faltantes = (
                        equacao.free_symbols
                        - conhecidos.keys()
                    )

                    if faltantes != {simbolo_objetivo}:
                        continue

                    solucoes = resolverEquacao(
                        equacao,
                        simbolo_objetivo,
                        conhecidos,
                        retornar_todas=True
                    )

                    for valor in solucoes:

                        if not any(
                            math.isclose(
                                valor,
                                existente,
                                rel_tol=1e-10,
                                abs_tol=1e-12
                            )
                            for existente in solucoes_encontradas
                        ):
                            solucoes_encontradas.append(valor)

                if solucoes_encontradas:
                    alternativas[objetivo] = sorted(
                        solucoes_encontradas
                    )

        return resultados, historico, alternativas

    return resultados, historico