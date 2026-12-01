import json
import math
import sqlite3
from contextlib import closing

from database import conectar

def pedir_texto(mensagem, obrigatorio=False):
    while True:
        texto = input(mensagem).strip()

        if texto:
            return texto

        if not obrigatorio:
            return None

        print("Este campo é obrigatório.")

def pedir_numero(
    mensagem,
    minimo=None,
    exclusivo=False,
    padrao=None,
    opcional=False
):
    while True:
        entrada = input(mensagem).strip()

        if not entrada:
            if padrao is not None:
                return padrao
            if opcional:
                return None

        try:
            valor = float(entrada.replace(",", "."))
        except ValueError:
            print("Informe um número válido.")
            continue

        if not math.isfinite(valor):
            print("Informe um número finito.")
            continue

        if minimo is not None:
            invalido = (
                valor <= minimo if exclusivo
                else valor < minimo
            )

            if invalido:
                print(f"Valor fora do limite: {minimo}.")
                continue

        return valor

def inserir(sql, valores):
    with closing(conectar()) as conexao:
        with conexao:
            cursor = conexao.execute(sql, valores)
            return cursor.lastrowid

def selecionar_registro(tabela):
    consultas = {
        "fluidos": """
            SELECT id, nome AS descricao
            FROM fluidos ORDER BY nome
        """,
        "tipos_bombas": """
            SELECT id, nome AS descricao
            FROM tipos_bombas ORDER BY nome
        """,
        "bombas": """
            SELECT id,
                TRIM(
                    COALESCE(fabricante || ' - ', '')
                    || modelo
                ) AS descricao
            FROM bombas ORDER BY modelo
        """
    }

    with closing(conectar()) as conexao:
        registros = conexao.execute(
            consultas[tabela]
        ).fetchall()

    if not registros:
        print(f"Nenhum registro em {tabela}.")
        print("Cadastre um primeiro.")
        return None

    print()

    for registro in registros:
        print(
            f'{registro["id"]} - '
            f'{registro["descricao"]}'
        )

    ids = {
        str(registro["id"]): registro["id"]
        for registro in registros
    }

    while True:
        escolha = input(
            "Informe o ID (0 para cancelar): "
        ).strip()

        if escolha == "0":
            return None

        if escolha in ids:
            return ids[escolha]

        print("ID inválido.")

def cadastrar_fluido():
    nome = pedir_texto(
        "Nome do fluido: ", obrigatorio=True
    )
    categoria = pedir_texto(
        "Categoria (opcional): "
    )
    descricao = pedir_texto(
        "Descrição (opcional): "
    )

    id_ = inserir("""
        INSERT INTO fluidos
        (nome, categoria, descricao)
        VALUES (?, ?, ?)
    """, (nome, categoria, descricao))

    print(f"Fluido cadastrado! ID: {id_}")

def cadastrar_propriedade():
    fluido_id = selecionar_registro("fluidos")

    if fluido_id is None:
        return

    print("\nPropriedades do fluido a 20°C")

    rho = pedir_numero(
        "Massa específica (kg/m³): ",
        minimo=0,
        exclusivo=True
    )

    mu = pedir_numero(
        "Viscosidade dinâmica (Pa.s): ",
        minimo=0,
        exclusivo=True
    )

    fonte = pedir_texto(
        "Fonte (opcional): "
    )

    observacoes = pedir_texto(
        "Observações (opcional): "
    )


    id_ = inserir("""
        INSERT INTO propriedades_fluidos
        (
            fluido_id,
            temperatura_c,
            rho,
            mu,
            fonte,
            observacoes
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        fluido_id,
        20,
        rho,
        mu,
        fonte,
        observacoes
    ))


    print(f"Propriedades cadastradas! ID: {id_}")

def cadastrar_tipo_bomba():
    nome = pedir_texto(
        "Tipo de bomba: ", obrigatorio=True
    )
    descricao = pedir_texto(
        "Descrição (opcional): "
    )

    id_ = inserir("""
        INSERT INTO tipos_bombas
        (nome, descricao)
        VALUES (?, ?)
    """, (nome, descricao))

    print(f"Tipo de bomba cadastrado! ID: {id_}")

def cadastrar_bomba():
    tipo_id = selecionar_registro("tipos_bombas")

    if tipo_id is None:
        return

    fabricante = pedir_texto(
        "Fabricante (opcional): "
    )
    modelo = pedir_texto(
        "Modelo: ", obrigatorio=True
    )
    descricao = pedir_texto(
        "Descrição (opcional): "
    )
    fonte = pedir_texto(
        "Fonte (opcional): "
    )

    id_ = inserir("""
        INSERT INTO bombas
        (tipo_id, fabricante, modelo, descricao, fonte)
        VALUES (?, ?, ?, ?, ?)
    """, (
        tipo_id, fabricante, modelo,
        descricao, fonte
    ))

    print(f"Bomba cadastrada! ID: {id_}")

def cadastrar_curva():
    bomba_id = selecionar_registro("bombas")

    if bomba_id is None:
        return

    while True:
        print("\n1 - Curva simplificada")
        print("    HB = H0 - k*Q²")
        print("2 - Curva polinomial")
        print("    HB = a + b*Q + c*Q²")

        escolha = input("Escolha: ").strip()

        if escolha in ("1", "2"):
            break

        print("Opção inválida.")

    if escolha == "1":
        tipo = "simplificada"

        H0 = pedir_numero(
            "H0 (m): ", minimo=0
        )
        k = pedir_numero(
            "k: ", minimo=0
        )

        a = b = c = None

    else:
        tipo = "polinomial"
        H0 = k = None

        a = pedir_numero("Coeficiente a: ")
        b = pedir_numero("Coeficiente b: ")
        c = pedir_numero("Coeficiente c: ")

    rpm = pedir_numero(
        "Rotação (rpm, opcional): ",
        minimo=0,
        exclusivo=True,
        opcional=True
    )

    observacoes = pedir_texto(
        "Observações (opcional): "
    )

    id_ = inserir("""
        INSERT INTO curvas_bombas
        (
            bomba_id,
            tipo_curva,
            H0, k, a, b, c,
            rotacao_rpm,
            observacoes
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        bomba_id, tipo, H0, k, a, b, c,
        rpm, observacoes
    ))

    print(f"Curva cadastrada! ID: {id_}")

def pedir_json(mensagem):
    while True:
        entrada = input(mensagem).strip()

        try:
            dados = json.loads(entrada)

            if not isinstance(dados, dict):
                raise ValueError(
                    "Informe um objeto JSON."
                )

            return json.dumps(
                dados, ensure_ascii=False
            )

        except (json.JSONDecodeError, ValueError) as erro:
            print(f"JSON inválido: {erro}")

def cadastrar_exercicio():
    livro = pedir_texto(
        "Livro: ", obrigatorio=True
    )
    edicao = pedir_texto(
        "Edição: ", obrigatorio=True
    )
    capitulo = pedir_texto(
        "Capítulo: ", obrigatorio=True
    )
    numero = pedir_texto(
        "Número do exercício: ", obrigatorio=True
    )
    item = pedir_texto("Item (opcional): ") or ""
    assunto = pedir_texto("Assunto (opcional): ")

    tipos = {
        "1": "hidraulica",
        "2": "bomba",
        "3": "rede",
        "4": "canal"
    }

    while True:
        print("\n1 - Hidráulica")
        print("2 - Bomba")
        print("3 - Rede")
        print("4 - Canal")

        escolha = input("Tipo: ").strip()

        if escolha in tipos:
            break

        print("Tipo inválido.")

    dados = pedir_json(
        "Dados conhecidos (JSON): "
    )
    esperado = pedir_json(
        "Resultados esperados (JSON): "
    )
    observacoes = pedir_texto(
        "Observações (opcional): "
    )

    id_ = inserir("""
        INSERT INTO exercicios
        (
            livro, edicao, capitulo,
            numero, item, assunto, tipo,
            dados_json,
            resultados_esperados_json,
            observacoes
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        livro, edicao, capitulo,
        numero, item, assunto,
        tipos[escolha], dados,
        esperado, observacoes
    ))

    print(f"Exercício cadastrado! ID: {id_}")

def submenu(titulo, opcoes):
    while True:
        print(f"\n========== {titulo} ==========")

        for numero, (rotulo, _) in opcoes.items():
            print(f"{numero} - {rotulo}")

        print("0 - Voltar")

        escolha = input(
            "\nEscolha uma opção: "
        ).strip()

        if escolha == "0":
            return

        if escolha not in opcoes:
            print("Opção inválida.")
            continue

        try:
            opcoes[escolha][1]()

        except sqlite3.IntegrityError as erro:
            print(
                "Cadastro não realizado "
                f"(restrição do banco): {erro}"
            )

        except sqlite3.Error as erro:
            print(f"Erro de banco de dados: {erro}")

def menu_fluidos():
    submenu("FLUIDOS", {
        "1": (
            "Cadastrar fluido",
            cadastrar_fluido
        ),
        "2": (
            "Cadastrar propriedades de um fluido",
            cadastrar_propriedade
        )
    })

def menu_bombas():
    submenu("BOMBAS", {
        "1": (
            "Cadastrar tipo de bomba",
            cadastrar_tipo_bomba
        ),
        "2": (
            "Cadastrar modelo de bomba",
            cadastrar_bomba
        ),
        "3": (
            "Cadastrar curva de bomba",
            cadastrar_curva
        )
    })

def menuCadastros():
    submenu("CADASTROS", {
        "1": ("Fluidos", menu_fluidos),
        "2": ("Bombas", menu_bombas),
        "3": (
            "Cadastrar exercício",
            cadastrar_exercicio
        )
    })