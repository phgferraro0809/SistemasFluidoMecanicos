import math
import sqlite3
from contextlib import closing
from database import conectar

def ler_real(mensagem, minimo=None, padrao=None):
    while True:
        entrada = input(mensagem).strip()

        if not entrada and padrao is not None:
            return padrao

        try:
            valor = float(entrada.replace(",", "."))
        except ValueError:
            print("Informe um número válido.")
            continue

        if not math.isfinite(valor):
            print("O valor deve ser finito.")
            continue

        if minimo is not None and valor <= minimo:
            print(f"O valor deve ser maior que {minimo}.")
            continue

        return valor

def confirmar(mensagem):
    while True:
        resposta = input(
            f"{mensagem} (s/n): "
        ).strip().lower()

        if resposta in ("s", "sim"):
            return True

        if resposta in ("n", "nao", "não"):
            return False

        print("Digite s ou n.")

def listar_fluidos():
    with closing(conectar()) as conexao:
        return conexao.execute("""
            SELECT
                p.id AS propriedade_id,
                f.nome,
                p.rho,
                p.mu
            FROM propriedades_fluidos p
            JOIN fluidos f
                ON f.id = p.fluido_id
            WHERE p.temperatura_c = 20
            ORDER BY f.nome, p.id
        """).fetchall()

def selecionar_cadastrado():
    registros = listar_fluidos()

    if not registros:
        print("\nNenhum fluido cadastrado a 20°C.")
        return None

    print("\n========== FLUIDOS CADASTRADOS ==========")

    for registro in registros:
        print(
            f'{registro["propriedade_id"]} - '
            f'{registro["nome"]}'
        )

    opcoes = {
        str(registro["propriedade_id"]): registro
        for registro in registros
    }

    while True:
        escolha = input(
            "\nID do fluido (0 para voltar): "
        ).strip()

        if escolha == "0":
            return None

        if escolha not in opcoes:
            print("ID inválido.")
            continue

        fluido = opcoes[escolha]

        rho = fluido["rho"]
        mu = fluido["mu"]

        print(f'\nFluido: {fluido["nome"]}')
        print(f"Temperatura: 20°C")
        print(f"rho = {rho} kg/m³")
        print(f"mu = {mu} Pa.s")
        print(f"nu = {mu / rho:.6e} m²/s")

        return {
            "rho": rho,
            "mu": mu
        }

def salvar_fluido(rho, mu):
    while True:
        nome = input(
            "\nNome do fluido: "
        ).strip()

        if nome:
            break

        print("O nome é obrigatório.")

    categoria = (
        input("Categoria [Líquido]: ").strip()
        or "Líquido"
    )

    temperatura = ler_real(
        "Temperatura dos dados (°C) [20]: ",
        minimo=-273.15,
        padrao=20.0
    )

    try:
        with closing(conectar()) as conexao:
            with conexao:

                fluido = conexao.execute("""
                    SELECT id
                    FROM fluidos
                    WHERE nome = ? COLLATE NOCASE
                """, (nome,)).fetchone()

                if fluido:
                    fluido_id = fluido["id"]

                else:
                    cursor = conexao.execute("""
                        INSERT INTO fluidos
                        (nome, categoria)
                        VALUES (?, ?)
                    """, (nome, categoria))

                    fluido_id = cursor.lastrowid

                existente = conexao.execute("""
                    SELECT id
                    FROM propriedades_fluidos
                    WHERE fluido_id = ?
                      AND temperatura_c = ?
                """, (
                    fluido_id,
                    temperatura
                )).fetchone()

                if existente:
                    print(
                        "\nEsse fluido já possui "
                        "propriedades nessa temperatura."
                    )
                    print(
                        "Nenhum registro foi sobrescrito."
                    )
                    return False

                conexao.execute("""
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
                    temperatura,
                    rho,
                    mu,
                    "Cadastro manual",
                    "Valores informados pelo usuário"
                ))

        print("\nFluido salvo com sucesso!")
        return True

    except sqlite3.Error as erro:
        print(f"\nNão foi possível salvar: {erro}")
        return False

def informar_manualmente():
    print("\n========== DADOS MANUAIS ==========")

    rho = ler_real(
        "Massa específica (kg/m³): ",
        minimo=0
    )

    mu = ler_real(
        "Viscosidade dinâmica (Pa.s): ",
        minimo=0
    )

    print(f"\nnu = {mu / rho:.6e} m²/s")

    if confirmar(
        "Deseja salvar este fluido no banco?"
    ):
        salvar_fluido(rho, mu)

    return {
        "rho": rho,
        "mu": mu
    }

def selecionar_fluido(permitir_pular=True):
    while True:
        print("\n========== PROPRIEDADES DO FLUIDO ==========")
        print("1 - Selecionar fluido cadastrado")
        print("2 - Informar propriedades manualmente")

        if permitir_pular:
            print("0 - Não informar propriedades do fluido")
        else:
            print("0 - Voltar à seleção")

        opcao = input(
            "\nEscolha uma opção: "
        ).strip()

        if opcao == "1":
            dados = selecionar_cadastrado()

            if dados is not None:
                return dados

        elif opcao == "2":
            return informar_manualmente()

        elif opcao == "0" and permitir_pular:
            return {}

        elif opcao == "0":
            print(
                "Selecione um fluido ou "
                "informe suas propriedades."
            )

        else:
            print("Opção inválida.")