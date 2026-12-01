import sqlite3
from resolucoes import salvar_resolucao
import hidraulica as hi
from solver import resolver, carregarEquacoes, MODOS_BOMBA
from sistemas import simularRede, mostrarRede, gerarGraficos
from cadastros import menuCadastros
from fluidos_db import selecionar_fluido
from bombas_db import selecionar_bomba
from resolucoes import listar_resolucoes, buscar_resolucao

VARIAVEIS = {
    "rho": ("Massa específica", "kg/m³"),
    "m": ("Massa", "kg"),
    "volume": ("Volume", "m³"),
    "gama": ("Peso específico", "N/m³"),
    "g": ("Gravidade", "m/s²"),

    "P": ("Pressão", "Pa"),
    "P0": ("Pressão inicial", "Pa"),
    "h": ("Profundidade", "m"),
    "deltaP": ("Perda de pressão", "Pa"),

    "A": ("Área da seção", "m²"),
    "D": ("Diâmetro interno", "m"),
    "Q": ("Vazão volumétrica", "m³/s"),
    "V": ("Velocidade média", "m/s"),
    "m_dot": ("Vazão mássica", "kg/s"),

    "nu": ("Viscosidade cinemática", "m²/s"),
    "mu": ("Viscosidade dinâmica", "Pa.s"),
    "Re": ("Número de Reynolds", ""),
    "r": ("Rugosidade relativa", ""),
    "epsilon": ("Rugosidade absoluta", "m"),

    "f": ("Fator de atrito", ""),
    "L": ("Comprimento da tubulação", "m"),
    "K": ("Coeficiente de perda localizada", ""),
    "hf": ("Perda distribuída", "m"),
    "hl": ("Perda localizada", "m"),
    "hT": ("Perda total", "m"),

    "z1": ("Cota da seção 1", "m"),
    "z2": ("Cota da seção 2", "m"),
    "P1": ("Pressão na seção 1", "Pa"),
    "P2": ("Pressão na seção 2", "Pa"),
    "V1": ("Velocidade na seção 1", "m/s"),
    "V2": ("Velocidade na seção 2", "m/s"),
    "alfa1": ("Coeficiente cinético 1", ""),
    "alfa2": ("Coeficiente cinético 2", ""),

    "HB": ("Altura manométrica da bomba", "m"),
    "hturb": ("Altura retirada por turbina", "m"),

    "a": ("Coeficiente a da curva da bomba", ""),
    "b": ("Coeficiente b da curva da bomba", ""),
    "c": ("Coeficiente c da curva da bomba", ""),
    "H0": ("Altura de fechamento da bomba", "m"),
    "k": ("Coeficiente k da bomba", ""),
    "R": ("Resistência hidráulica", "s²/m⁵"),
    "Hest": ("Altura estática", "m"),
    "HS": ("Altura requerida pelo sistema", "m"),

    "Ph": ("Potência hidráulica", "W"),
    "Peixo": ("Potência no eixo", "W"),
    "Peletrica": ("Potência elétrica", "W"),
    "eta": ("Rendimento da bomba", ""),
    "eta_motor": ("Rendimento do motor", ""),

    "HB1": ("Altura da bomba 1", "m"),
    "HB2": ("Altura da bomba 2", "m"),
    "HBtotal": ("Altura total das bombas", "m"),

    "QB1": ("Vazão da bomba 1", "m³/s"),
    "QB2": ("Vazão da bomba 2", "m³/s"),
    "QBtotal": ("Vazão total das bombas", "m³/s"),

    "N1": ("Rotação inicial", "rpm"),
    "N2": ("Rotação final", "rpm"),
    "Q1": ("Vazão inicial", "m³/s"),
    "Q2": ("Vazão final", "m³/s"),
    "H1": ("Altura inicial", "m"),
    "H2": ("Altura final", "m"),
    "Pot1": ("Potência inicial", "W"),
    "Pot2": ("Potência final", "W"),

    "NPSHd": ("NPSH disponível", "m"),
    "NPSHr": ("NPSH requerido", "m"),
    "Patm": ("Pressão atmosférica", "Pa"),
    "Pv": ("Pressão de vapor", "Pa"),
    "zs": ("Cota da superfície de sucção", "m"),
    "zb": ("Cota de referência da bomba", "m"),
    "hfs": ("Perda de carga na sucção", "m"),
    "margemNPSH": ("Margem de NPSH", "m"),

    "E": ("Energia específica", "m"),
    "y": ("Profundidade da água", "m"),
    "b_canal": ("Largura do canal", "m"),
    "yc": ("Profundidade crítica", "m"),
    "Emin": ("Energia específica mínima", "m"),
}

def titulo(texto):
    print("\n" + "=" * 60)
    print(texto)
    print("=" * 60)

def lerNumero(
    mensagem,
    permitir_vazio=False,
    minimo=None,
    maximo=None,
    minimo_exclusivo=False
):

    while True:
        entrada = input(mensagem).strip()

        if permitir_vazio and entrada == "":
            return None

        try:
            valor = float(
                entrada.replace(",", ".")
            )

            if not (
                float("-inf") < valor < float("inf")
            ):
                raise ValueError

        except ValueError:
            print("Valor inválido. Digite um número.")
            continue

        if minimo is not None:

            if minimo_exclusivo:
                invalido = valor <= minimo
            else:
                invalido = valor < minimo

            if invalido:
                operador = "maior que" if minimo_exclusivo else "maior ou igual a"
                print(f"O valor deve ser {operador} {minimo}.")
                continue

        if maximo is not None and valor > maximo:
            print(f"O valor deve ser menor ou igual a {maximo}.")
            continue

        return valor

def lerInteiro(mensagem, minimo=0):

    while True:
        valor = lerNumero(mensagem)

        if valor.is_integer() and valor >= minimo:
            return int(valor)

        print(
            f"Informe um número inteiro "
            f"maior ou igual a {minimo}."
        )

def confirmar(mensagem):

    while True:

        resposta = input(
            f"{mensagem} (s/n): "
        ).strip().lower()

        if resposta in ("s", "sim"):
            return True

        if resposta in ("n", "nao", "não"):
            return False

        print(
            "Resposta inválida. "
            "Digite 's' para sim ou 'n' para não."
        )

def oferecerSalvarResolucao(
    tipo,
    dados,
    resultados,
    historico=None,
    configuracao=None
):

    if not confirmar(
        "Deseja salvar esta resolução?"
    ):
        return

    nome = input(
        "Nome da resolução "
        "(Enter para nome automático): "
    ).strip()

    try:

        id_resolucao = salvar_resolucao(
            tipo=tipo,
            titulo=nome,
            dados=dados,
            resultados=resultados,
            historico=historico,
            configuracao=configuracao
        )

        print(
            "\nResolução salva com sucesso!"
        )

        print(
            f"ID da resolução: {id_resolucao}"
        )

    except (
        sqlite3.Error,
        OSError,
        TypeError,
        ValueError
    ) as erro:

        print(
            f"\nNão foi possível salvar: {erro}"
        )


def descrever(nome):
    return VARIAVEIS.get(
        nome,
        (nome, "")
    )

def formatar(valor):

    if valor == 0:
        return "0.00"

    if abs(valor) < 0.0001:
        return f"{valor:.6e}"

    if abs(valor) < 0.1:
        return f"{valor:.6f}"

    return f"{valor:.2f}"

def receberAcessorios():

    titulo("ACESSÓRIOS DA TUBULAÇÃO")

    quantidade = lerInteiro(
        "Quantos tipos de acessórios existem? ",
        minimo=1
    )

    acessorios = []

    for i in range(quantidade):

        print(f"\nAcessório {i + 1}")

        qtd = lerInteiro(
            "Quantidade: ",
            minimo=1
        )

        coef = lerNumero(
            "Coeficiente K de cada acessório: ",
            minimo=0
        )

        acessorios.append((qtd, coef))

    return acessorios

def escolherModelo(tipo):

    modo_bernoulli = None
    modo_bomba = None

    if tipo == "2":
        modo_bomba = "automatico"

    if tipo == "1":
        if confirmar(
            "Deseja utilizar uma equação de Bernoulli?"
        ):

            modos = {
                "1": "perdas",
                "2": "reservatorios",
                "3": "geral"
            }

            while True:

                print("\n1 - Bernoulli com perdas")
                print("2 - Bernoulli entre reservatórios")
                print("3 - Bernoulli generalizada")

                escolha = input("Escolha: ").strip()

                if escolha in modos:
                    modo_bernoulli = modos[escolha]
                    break

                print("Opção inválida. Escolha 1, 2 ou 3.")

    return modo_bernoulli, modo_bomba

def escolherMetodoAtrito():

    print("\nMÉTODO DE ATRITO TURBULENTO")
    print("1 - Haaland")
    print("2 - Colebrook")

    while True:

        escolha = input(
            "Escolha [1]: "
        ).strip()

        if escolha in ("", "1"):
            return "haaland"

        if escolha == "2":
            return "colebrook"

        print(
            "Opção inválida. "
            "Escolha 1 ou 2."
        )

def obterVariaveis(modo_bernoulli=None, modo_bomba=None):

    if modo_bomba == "automatico":
        modos = list(MODOS_BOMBA.keys())
    else:
        modos = modo_bomba

    equacoes = carregarEquacoes(
        modo_bernoulli=modo_bernoulli,
        modo_bomba=modos
    )

    variaveis = {
        simbolo.name
        for _, equacao in equacoes
        for simbolo in equacao.free_symbols
    }

    return sorted(variaveis)

def receberDados(variaveis, dados_iniciais=None):

    dados = dict(dados_iniciais or {})

    disponiveis = [
        nome for nome in variaveis
        if nome not in dados
    ]

    titulo("INFORMAÇÕES DISPONÍVEIS")

    if dados:
        print("\nPropriedades preenchidas automaticamente:")

        for nome, valor in dados.items():
            descricao, unidade = descrever(nome)

            print(
                f"{nome} = {formatar(valor)} {unidade}"
            )

    print(
        "\nInforme quais grandezas você conhece.\n"
        "Digite os códigos separados por vírgula.\n"
    )

    for i, nome in enumerate(disponiveis, 1):

        descricao, unidade = descrever(nome)

        print(
            f"{i:02d} - {nome:<14}"
            f"{descricao} ({unidade})"
        )

    while True:

        entrada = input(
            "\nQuais informações você possui? "
        ).strip()

        partes = [
            item.strip()
            for item in entrada.replace(";", ",").split(",")
        ]

        selecionadas = []
        invalidas = []

        for item in partes:

            if not item:
                continue

            if item.isdigit():

                indice = int(item) - 1

                if 0 <= indice < len(disponiveis):
                    nome = disponiveis[indice]

                else:
                    invalidas.append(item)
                    continue

            else:
                nome = item

            if nome not in disponiveis:
                invalidas.append(item)
                continue

            if nome not in selecionadas:
                selecionadas.append(nome)

        if invalidas:
            print(
                "\nVariáveis desconhecidas: "
                + ", ".join(invalidas)
            )
            print("Informe novamente as variáveis.")
            continue

        if not selecionadas and not dados:
            print("Informe pelo menos uma variável.")
            continue

        break

    positivas = {
        "D", "A", "rho", "mu", "nu",
        "g", "volume", "b_canal",
        "eta", "eta_motor", "f"
    }

    nao_negativas = {
        "L", "epsilon", "r", "K",
        "Re", "hf", "hl", "hT",
        "Q", "m", "m_dot",
        "yc", "y", "E", "Emin"
    }

    rendimentos = {"eta", "eta_motor"}

    titulo("VALORES CONHECIDOS")

    for nome in selecionadas:

        descricao, unidade = descrever(nome)

        print(f"\n{descricao} ({nome})")

        if nome in rendimentos:

            valor = lerNumero(
                (f"Valor em {unidade}: " if unidade else "Valor: "),
                minimo=0,
                minimo_exclusivo=True,
                maximo=1
            )

        elif nome in positivas:

            valor = lerNumero(
                (f"Valor em {unidade}: " if unidade else "Valor: "),
                minimo=0,
                minimo_exclusivo=True
            )

        elif nome in nao_negativas:

            valor = lerNumero(
                (f"Valor em {unidade}: " if unidade else "Valor: "),
                minimo=0
            )

        else:

            valor = lerNumero(
                (f"Valor em {unidade}: " if unidade else "Valor: "),
            )

        dados[nome] = valor

    if "g" in variaveis and "g" not in dados:

        if confirmar("Deseja adotar g = 9,81 m/s²?"):
            dados["g"] = 9.81

    if "K" in variaveis and "K" not in dados:

        if confirmar(
            "Possui acessórios com coeficientes K?"
        ):
            dados["acessorios"] = receberAcessorios()

    return dados

def escolherObjetivo(variaveis, dados):

    titulo("RESULTADO DESEJADO")

    print("Qual grandeza você deseja calcular?")
    print("Digite ENTER para calcular tudo que for possível.\n")

    disponiveis = [
        nome
        for nome in variaveis
        if nome not in dados
    ]

    for i, nome in enumerate(disponiveis, 1):

        descricao, unidade = descrever(nome)

        print(
            f"{i:02d} - {nome:<14}"
            f"{descricao} ({unidade})"
        )

    while True:

        entrada = input(
            "\nVariável desejada: "
        ).strip()

        if not entrada:
            return None

        if entrada.isdigit():

            indice = int(entrada) - 1

            if 0 <= indice < len(disponiveis):
                return disponiveis[indice]

        elif entrada in disponiveis:
            return entrada

        print(
            "\nVariável inválida. "
            "Escolha uma variável da lista "
            "ou pressione ENTER para calcular todas."
        )

def mostrarResultados(resultados, historico, objetivo):

    titulo("ETAPAS DOS CÁLCULOS")

    if historico:
        for etapa in historico:
            print(etapa)
    else:
        print("Nenhuma nova variável foi calculada.")

    titulo("RESULTADOS")

    for nome, valor in sorted(resultados.items()):

        descricao, unidade = descrever(nome)

        print(
            f"{nome:<14} = "
            f"{formatar(valor):<16} "
            f"{unidade}"
        )

    if objetivo is not None:

        titulo("RESULTADO SOLICITADO")

        if objetivo in resultados:

            descricao, unidade = descrever(objetivo)

            print(
                f"{descricao}: "
                f"{formatar(resultados[objetivo])} "
                f"{unidade}"
            )

        else:
            print(
                f"Não foi possível calcular {objetivo} "
                "com os dados informados."
            )
            print(
                "Pode ser necessário fornecer mais "
                "informações ou resolver um sistema "
                "de equações simultâneas."
            )


def menuEquacoes(tipo):

    modo_bernoulli, modo_bomba = escolherModelo(tipo)

    variaveis = obterVariaveis(
        modo_bernoulli,
        modo_bomba
    )

    dados_iniciais = {}

    if tipo == "2":

        dados_bomba = selecionar_bomba()

        dados_iniciais.update(dados_bomba)

    if "rho" in variaveis and "mu" in variaveis:

        dados_fluido = selecionar_fluido(
            permitir_pular=True
        )

        dados_iniciais.update(dados_fluido)

    dados = receberDados(
        variaveis,
        dados_iniciais=dados_iniciais
    )

    objetivo = escolherObjetivo(
        variaveis,
        dados
    )

    print("\nMÉTODO DE ATRITO TURBULENTO")
    print("1 - Haaland")
    print("2 - Colebrook")

    while True:

        metodo = input(
            "Escolha [1]: "
        ).strip()

        if metodo in ("", "1", "2"):
            break

        print(
            "\nOpção inválida. "
            "Digite 1 ou 2."
        )

    metodo_atrito = (
        "colebrook"
        if metodo == "2"
        else "haaland"
    )

    resultados, historico = resolver(
        dados,
        objetivo=objetivo,
        modo_bernoulli=modo_bernoulli,
        modo_bomba=modo_bomba,
        metodo_atrito=metodo_atrito
    )


    mostrarResultados(
        resultados,
        historico,
        objetivo
    )

    if historico and (
        objetivo is None
        or objetivo in resultados
    ):

        oferecerSalvarResolucao(
            tipo=(
                "hidraulica"
                if tipo == "1"
                else "bomba"
            ),
            dados=dados,
            resultados=resultados,
            historico=historico,
            configuracao={
                "objetivo": objetivo,
                "modo_bernoulli": modo_bernoulli,
                "modo_bomba": modo_bomba,
                "metodo_atrito": metodo_atrito
            }
        )

    return resultados

def receberNos():

    titulo("CADASTRO DOS NÓS")

    quantidade = lerInteiro(
        "Quantidade de nós: ",
        minimo=2
    )

    nos = {}

    for i in range(quantidade):

        print(f"\nNÓ {i + 1}")

        while True:

            nome = input(
                "Nome do nó: "
            ).strip()

            if not nome:
                print("O nome não pode estar vazio.")
                continue

            if nome in nos:
                print(
                    "Esse nó já existe. "
                    "Informe outro nome."
                )
                continue

            break

        z = lerNumero(
            "Cota geométrica z (m): "
        )

        dados = {"z": z}

        if confirmar(
            "A carga hidráulica H é conhecida?"
        ):

            dados["H"] = lerNumero(
                "Carga hidráulica H (m): "
            )

        else:

            dados["demanda"] = lerNumero(
                "Demanda do nó (m³/s, 0 se não houver): ",
                minimo=0
            )

        nos[nome] = dados

    return nos

def receberTrechos(nos):

    titulo("CADASTRO DAS TUBULAÇÕES")

    quantidade = lerInteiro(
        "Quantidade de trechos: ",
        minimo=1
    )

    trechos = {}

    for i in range(quantidade):

        print(f"\nTRECHO {i + 1}")

        while True:

            nome = input(
                "Nome do trecho: "
            ).strip()

            if not nome:
                print("O nome não pode estar vazio.")
                continue

            if nome in trechos:
                print(
                    "Esse trecho já existe. "
                    "Informe outro nome."
                )
                continue

            break

        print(
            "Nós disponíveis: "
            + ", ".join(nos)
        )

        while True:

            origem = input(
                "Nó de origem: "
            ).strip()

            if origem not in nos:
                print(
                    "Nó inexistente. "
                    "Escolha um dos nós cadastrados."
                )
                continue

            break

        while True:

            destino = input(
                "Nó de destino: "
            ).strip()

            if destino not in nos:
                print(
                    "Nó inexistente. "
                    "Escolha um dos nós cadastrados."
                )
                continue

            if destino == origem:
                print(
                    "A origem e o destino "
                    "devem ser diferentes."
                )
                continue

            break

        L = lerNumero(
            "Comprimento L (m): ",
            minimo=0
        )

        D = lerNumero(
            "Diâmetro interno D (m): ",
            minimo=0,
            minimo_exclusivo=True
        )

        epsilon = lerNumero(
            "Rugosidade absoluta (m): ",
            minimo=0
        )
        trecho = {
            "origem": origem,
            "destino": destino,
            "L": L,
            "D": D,
            "epsilon": epsilon
        }

        if confirmar(
            "Existem acessórios nesse trecho?"
        ):
            trecho["acessorios"] = receberAcessorios()

        if confirmar(
            "Existe uma bomba nesse trecho?"
        ):

            while True:
                print("\n1 - Curva simplificada")
                print("2 - Curva polinomial")

                tipo = input("Escolha: ").strip()

                if tipo in ("1", "2"):
                    break

                print("Tipo de bomba inválido. Tente novamente.")
            if tipo == "1":

                trecho["bomba"] = {
                    "tipo": "simplificada",
                    "H0": lerNumero(
                        "Altura H0 (m): "
                    ),
                    "k": lerNumero(
                        "Coeficiente k: "
                    )
                }

            elif tipo == "2":

                trecho["bomba"] = {
                    "tipo": "polinomial",
                    "a": lerNumero("Coeficiente a: "),
                    "b": lerNumero("Coeficiente b: "),
                    "c": lerNumero("Coeficiente c: ")
                }

        trechos[nome] = trecho

    return trechos

def menuRedes():

    titulo("SIMULAÇÃO DE REDE HIDRÁULICA")

    nos = receberNos()
    trechos = receberTrechos(nos)

    
    titulo("PROPRIEDADES DO FLUIDO")

    dados_fluido = selecionar_fluido(
        permitir_pular=False
    )

    rho = dados_fluido["rho"]
    mu = dados_fluido["mu"]

    g = lerNumero(
        "Gravidade (m/s²): ",
        minimo=0,
        minimo_exclusivo=True
    )

    metodo = escolherMetodoAtrito()

    resultados = simularRede(
        nos,
        trechos,
        rho=rho,
        mu=mu,
        g=g,
        metodo_atrito=metodo
    )

    mostrarRede(resultados)

    if resultados["convergiu"]:

        if confirmar(
            "Deseja gerar os gráficos?"
        ):

            gerarGraficos(
                nos,
                trechos,
                resultados,
                salvar=confirmar(
                    "Deseja salvar os gráficos?"
                )
            )

    
    if resultados.get("convergiu", False):

        oferecerSalvarResolucao(
            tipo="rede",
            dados={
                "nos": nos,
                "trechos": trechos,
                "rho": rho,
                "mu": mu,
                "g": g
            },
            resultados=resultados,
            historico=[],
            configuracao={
                "metodo_atrito": metodo
            }
        )


    return resultados


def exibirValorSalvo(valor):

    if isinstance(valor, bool):
        return "Sim" if valor else "Não"

    if valor is None:
        return "Não informado"

    if isinstance(valor, (int, float)):
        return formatar(valor)

    return str(valor)


def exibirEstruturaSalva(estrutura, nivel=0):

    espacos = " " * nivel

    if isinstance(estrutura, dict):

        for chave, valor in estrutura.items():

            if isinstance(valor, (dict, list)):

                print(f"{espacos}{chave}:")

                exibirEstruturaSalva(
                    valor,
                    nivel + 4
                )

            else:

                descricao, unidade = descrever(chave)

                texto = exibirValorSalvo(valor)

                if unidade:
                    texto += f" {unidade}"

                print(
                    f"{espacos}{chave} = {texto}"
                )

    elif isinstance(estrutura, list):

        for i, valor in enumerate(estrutura, 1):

            if isinstance(valor, (dict, list)):

                print(f"{espacos}[{i}]:")

                exibirEstruturaSalva(
                    valor,
                    nivel + 4
                )

            else:

                print(
                    f"{espacos}- "
                    f"{exibirValorSalvo(valor)}"
                )

    else:

        print(
            f"{espacos}{exibirValorSalvo(estrutura)}"
        )


def mostrarResolucaoSalva(resolucao):

    titulo("RESOLUÇÃO SALVA")

    print(f"ID: {resolucao['id']}")
    print(f"Nome: {resolucao['titulo']}")
    print(f"Tipo: {resolucao['tipo']}")
    print(f"Data: {resolucao['criado_em']}")

    titulo("DADOS INFORMADOS")

    exibirEstruturaSalva(
        resolucao["dados"]
    )

    titulo("RESULTADOS CALCULADOS")

    exibirEstruturaSalva(
        resolucao["resultados"]
    )

    titulo("ETAPAS DOS CÁLCULOS")

    historico = resolucao["historico"]

    if historico:

        for etapa in historico:
            print(etapa)

    else:

        print(
            "Nenhuma etapa individual registrada."
        )

    titulo("CONFIGURAÇÕES UTILIZADAS")

    configuracao = resolucao["configuracao"]

    if configuracao:

        exibirEstruturaSalva(
            configuracao
        )

    else:

        print("Nenhuma configuração adicional.")


def menuExerciciosCadastrados():
    import json
    from contextlib import closing
    from database import conectar

    while True:
        with closing(conectar()) as conexao:
            exercicios = conexao.execute("""
                SELECT id, numero, item, assunto
                FROM exercicios
                ORDER BY
                    CAST(capitulo AS INTEGER),
                    CAST(numero AS REAL),
                    numero, item
            """).fetchall()

        titulo("EXERCÍCIOS CADASTRADOS")

        if not exercicios:
            print("Não há exercícios cadastrados.")
            return

        print(f"Total: {len(exercicios)} exercícios\n")

        for ex in exercicios:
            numero = ex["numero"]

            if ex["item"]:
                numero += f" ({ex['item']})"

            assunto = ex["assunto"] or "Sem descrição"

            print(
                f"ID {ex['id']:>3} | "
                f"{numero:<12} | {assunto}"
            )

        print("\n0 - Voltar")

        escolha = input(
            "ID do exercício que deseja visualizar: "
        ).strip()

        if escolha == "0":
            return

        if not escolha.isdigit():
            print("Digite um ID válido.")
            continue

        with closing(conectar()) as conexao:
            exercicio = conexao.execute("""
                SELECT *
                FROM exercicios
                WHERE id = ?
            """, (int(escolha),)).fetchone()

            if exercicio is None:
                print("Exercício não encontrado.")
                continue

            graficos = conexao.execute("""
                SELECT titulo, caminho
                FROM graficos_exercicios
                WHERE exercicio_id = ?
                ORDER BY id
            """, (exercicio["id"],)).fetchall()

        numero = exercicio["numero"]

        if exercicio["item"]:
            numero += f" ({exercicio['item']})"

        titulo(f"EXERCÍCIO {numero}")

        print(f"Livro: {exercicio['livro']}")
        print(f"Edição: {exercicio['edicao']}")
        print(
            f"Assunto: "
            f"{exercicio['assunto'] or 'Não informado'}"
        )
        print(f"Tipo: {exercicio['tipo']}")

        titulo("DADOS CADASTRADOS")

        exibirEstruturaSalva(
            json.loads(exercicio["dados_json"])
        )

        titulo("RESULTADOS DE REFERÊNCIA")

        exibirEstruturaSalva(
            json.loads(
                exercicio["resultados_esperados_json"]
            )
        )

        if exercicio["observacoes"]:
            titulo("OBSERVAÇÕES")
            print(exercicio["observacoes"])

        if graficos:
            titulo("GRÁFICOS ASSOCIADOS")

            for grafico in graficos:
                print(
                    f"{grafico['titulo']}: "
                    f"{grafico['caminho']}"
                )

        print(
            "\nEstes são dados armazenados; "
            "o exercício não foi recalculado."
        )

        input(
            "Pressione ENTER para voltar à lista..."
        )


def menuConsultaBanco():
    while True:
        titulo("CONSULTAR BANCO DE DADOS")

        print("1 - Exercícios cadastrados")
        print("2 - Resoluções salvas pelo programa")
        print("0 - Voltar ao menu principal")

        opcao = input(
            "Escolha uma opção: "
        ).strip()

        if opcao == "0":
            return

        elif opcao == "1":
            menuExerciciosCadastrados()

        elif opcao == "2":
            menuResolucoesSalvas()

        else:
            print("Opção inválida.")


def menuResolucoesSalvas():

    while True:

        titulo("RESOLUÇÕES SALVAS")

        resolucoes = listar_resolucoes()

        if not resolucoes:

            print(
                "Nenhuma resolução salva "
                "foi encontrada."
            )

            return

        print(
            f"{'ID':<6}"
            f"{'NOME':<35}"
            f"{'TIPO':<12}"
            f"DATA"
        )

        print("-" * 75)

        ids_validos = set()

        for resolucao in resolucoes:

            id_resolucao = resolucao["id"]

            ids_validos.add(id_resolucao)

            nome = resolucao["titulo"]

            if len(nome) > 32:
                nome = nome[:29] + "..."

            print(
                f"{id_resolucao:<6}"
                f"{nome:<35}"
                f"{resolucao['tipo']:<12}"
                f"{resolucao['criado_em']}"
            )

        print("\n0 - Voltar ao menu principal")

        escolha = input(
            "\nDigite o ID da resolução: "
        ).strip()

        if escolha == "0":
            return

        if not escolha.isdigit():

            print("Informe um ID válido.")
            continue

        id_resolucao = int(escolha)

        if id_resolucao not in ids_validos:

            print(
                "Resolução não encontrada."
            )

            continue

        resolucao = buscar_resolucao(
            id_resolucao
        )

        if resolucao is None:

            print(
                "A resolução não está mais "
                "disponível."
            )

            continue

        mostrarResolucaoSalva(
            resolucao
        )

        input(
            "\nPressione ENTER para voltar "
            "à lista de resoluções..."
        )


def menu():

    while True:

        titulo("SISTEMAS FLUIDOMECÂNICOS - A3")

        print("1 - Resolver equações hidráulicas")
        print("2 - Resolver problemas de bombas")
        print("3 - Simular rede de tubulações")
        print("4 - Escoamento em canais abertos")
        print("5 - Cadastros")
        print("6 - Consultar resoluções salvas")
        print("0 - Sair")

        opcao = input(
            "\nEscolha uma opção: "
        ).strip()

        if opcao not in ("0", "1", "2", "3", "4", "5", "6"):
            print("\nOpção inválida. Tente novamente.")
            continue

        if opcao == "0":
            print("\nEncerrando programa.")
            break

        try:
            if opcao in ("1", "2"):
                menuEquacoes(opcao)

            elif opcao == "3":
                menuRedes()

            elif opcao == "4":
                menuCanais()

            elif opcao == "5":
                menuCadastros()
                continue

            elif opcao == "6":
                menuConsultaBanco()
                continue

        except (
            ValueError,
            KeyError,
            TypeError,
            ZeroDivisionError
        ) as erro:
            print(f"\nERRO: {erro}")

        if not confirmar(
            "\nDeseja realizar outro cálculo?"
        ):
            print("\nEncerrando programa.")
            break

def menuCanais():

    titulo("ESCOAMENTO EM CANAIS ABERTOS")

    equacoes = [
        ("energiaEspecifica", hi.energiaEspecifica()),
        ("profundidadeCritica", hi.profundidadeCritica()),
        ("energiaMinima", hi.energiaMinima())
    ]
    
    variaveis = sorted({
        simbolo.name
        for _, equacao in equacoes
        for simbolo in equacao.free_symbols
    })

    dados = receberDados(variaveis)
    dados_iniciais = dados.copy()

    objetivo = escolherObjetivo(
        variaveis,
        dados
    )

    resultados, historico, alternativas = resolver(
        dados,
        objetivo=objetivo,
        modo_canal=True,
        retornar_alternativas=True
    )

    mostrarResultados(
        resultados,
        historico,
        objetivo
    )

    if objetivo in alternativas:

        solucoes = alternativas[objetivo]

        titulo("SOLUÇÕES ENCONTRADAS")

        for i, valor in enumerate(solucoes, 1):

            descricao = ""

            if objetivo == "y" and "yc" in resultados:

                yc = resultados["yc"]

                if valor < yc:
                    descricao = " - Supercrítico"
                elif valor > yc:
                    descricao = " - Subcrítico"
                else:
                    descricao = " - Crítico"

            print(
                f"{i} - {objetivo} = "
                f"{valor:.6f}{descricao}"
            )

        print(
            "\nExistem múltiplas soluções possíveis."
        )

        while True:

            escolha = input(
                "Escolha uma solução para continuar "
                "(Enter para não selecionar): "
            ).strip()

            if escolha == "":
                break

            if escolha.isdigit():

                indice = int(escolha) - 1

                if 0 <= indice < len(solucoes):

                    valor = solucoes[indice]

                    dados[objetivo] = valor

                    resultados, historico = resolver(
                        dados,
                        modo_canal=True
                    )

                    titulo("RESULTADOS DA SOLUÇÃO ESCOLHIDA")

                    mostrarResultados(
                        resultados,
                        historico,
                        objetivo
                    )

                    break

            print("Opção inválida. Tente novamente.")

    tem_alternativas = bool(
        alternativas.get(objetivo)
    )

    objetivo_resolvido = (
        objetivo is None
        or objetivo in resultados
    )

    if historico and objetivo_resolvido:
        solucao_escolhida = None

        if (
            tem_alternativas
            and objetivo in dados
        ):
            solucao_escolhida = dados[objetivo]

        oferecerSalvarResolucao(
            tipo="canal",
            dados=dados_iniciais,
            resultados=resultados,
            historico=historico,
            configuracao={
                "objetivo": objetivo,
                "alternativas": alternativas,
                "solucao_escolhida": solucao_escolhida
            }
        )

    if not confirmar(
        "Deseja gerar o gráfico?"
    ):
        return resultados

    print("\nINFORMAÇÕES DO GRÁFICO")

    print("Equação: Energia específica")
    print("Eixo X: Energia específica (E)")
    print("Eixo Y: Profundidade (y)")

    b = dados.get("b_canal")
    g = dados.get("g")

    if b is None or g is None:
        print(
            "Para gerar as curvas, informe "
            "a largura b_canal e a gravidade g."
        )
        return resultados

    while True:
        try:
            entrada = input(
                "Vazões para o gráfico (ex.: 0,2,5,10): "
            )

            vazoes = [
                float(item.strip())
                for item in entrada.split(",")
            ]

            if not vazoes or any(q < 0 for q in vazoes):
                raise ValueError

            break

        except ValueError:
            print("Informe vazões válidas separadas por vírgula.")

    gerarGraficos(
        equacao=hi.energiaEspecifica(),
        eixo_x=hi.E,
        eixo_y=hi.y,
        parametro=hi.Q,
        constantes={
            hi.b_canal: b,
            hi.g: g
        },
        valores=vazoes,
        pontos_criticos=True,
        titulo="Energia Específica - Canal Retangular",
        salvar=confirmar("Deseja salvar o gráfico?"),
        arquivo=None
    )
    return resultados

if __name__ == "__main__":
    menu()