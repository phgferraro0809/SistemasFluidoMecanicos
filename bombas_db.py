
import sqlite3
from contextlib import closing

from database import conectar
from fluidos_db import confirmar, ler_real

def ler_texto(mensagem, obrigatorio=False):
    while True:
        valor = input(mensagem).strip()

        if valor or not obrigatorio:
            return valor

        print("Este campo é obrigatório.")

def listar_curvas():
    with closing(conectar()) as conexao:
        return conexao.execute("""
            SELECT
                c.id,
                b.modelo,
                b.fabricante,
                c.tipo_curva,
                c.rotacao_rpm,
                c.H0,
                c.k,
                c.a,
                c.b,
                c.c,
                c.observacoes
            FROM curvas_bombas c
            JOIN bombas b ON b.id = c.bomba_id
            ORDER BY b.modelo, c.rotacao_rpm, c.id
        """).fetchall()

def selecionar_cadastrada():
    curvas = listar_curvas()

    if not curvas:
        print("\nNenhuma curva cadastrada.")
        return None

    print("\n========== BOMBAS CADASTRADAS ==========")

    for curva in curvas:
        rpm = curva["rotacao_rpm"]
        rotacao = f"{rpm:g} rpm" if rpm is not None else "rpm não informada"

        print(
            f'{curva["id"]} - '
            f'{curva["fabricante"] or ""} '
            f'{curva["modelo"]} | '
            f'{rotacao} | '
            f'{curva["tipo_curva"]}'
        )

    opcoes = {str(curva["id"]): curva for curva in curvas}

    while True:
        escolha = input(
            "\nID da curva (0 para voltar): "
        ).strip()

        if escolha == "0":
            return None

        curva = opcoes.get(escolha)

        if curva is None:
            print("ID inválido.")
            continue

        if curva["tipo_curva"] == "polinomial":
            dados = {
                "a": curva["a"],
                "b": curva["b"],
                "c": curva["c"]
            }

        elif curva["tipo_curva"] == "simplificada":
            dados = {
                "H0": curva["H0"],
                "k": curva["k"]
            }

        else:
            print("Tipo de curva não reconhecido.")
            continue

        if any(valor is None for valor in dados.values()):
            print("Essa curva está com coeficientes incompletos.")
            continue

        print(f'\nBomba selecionada: {curva["modelo"]}')

        if curva["rotacao_rpm"] is not None:
            print(f'Rotação: {curva["rotacao_rpm"]:g} rpm')

        print(f'Tipo de curva: {curva["tipo_curva"]}')

        for nome, valor in dados.items():
            print(f"{nome} = {valor}")

        if curva["observacoes"]:
            print(f'Observações: {curva["observacoes"]}')

        return dados

def escolher_modelo():
    with closing(conectar()) as conexao:
        modelos = conexao.execute("""
            SELECT id, fabricante, modelo
            FROM bombas
            ORDER BY modelo, id
        """).fetchall()

        tipos = conexao.execute("""
            SELECT id, nome
            FROM tipos_bombas
            ORDER BY id
        """).fetchall()

    print("\n========== MODELO DA BOMBA ==========")

    for bomba in modelos:
        print(
            f'{bomba["id"]} - '
            f'{bomba["fabricante"] or ""} '
            f'{bomba["modelo"]}'
        )

    print("N - Cadastrar novo modelo")
    print("0 - Cancelar salvamento")

    ids_modelos = {str(b["id"]): b["id"] for b in modelos}

    while True:
        escolha = input("Escolha: ").strip()

        if escolha == "0":
            return None

        if escolha in ids_modelos:
            return {
                "bomba_id": ids_modelos[escolha]
            }

        if escolha.lower() == "n":
            break

        print("Opção inválida.")

    fabricante = ler_texto("Fabricante: ")
    modelo = ler_texto("Modelo: ", obrigatorio=True)
    descricao = ler_texto("Descrição (opcional): ")
    fonte = ler_texto("Fonte (opcional): ")

    print("\n========== TIPO DE BOMBA ==========")

    for tipo in tipos:
        print(f'{tipo["id"]} - {tipo["nome"]}')

    print("N - Cadastrar novo tipo")
    print("0 - Cancelar salvamento")

    ids_tipos = {str(t["id"]): t["id"] for t in tipos}

    while True:
        escolha = input("Escolha: ").strip()

        if escolha == "0":
            return None

        if escolha in ids_tipos:
            return {
                "bomba_id": None,
                "tipo_id": ids_tipos[escolha],
                "fabricante": fabricante,
                "modelo": modelo,
                "descricao": descricao,
                "fonte": fonte
            }

        if escolha.lower() == "n":
            nome_tipo = ler_texto(
                "Nome do novo tipo: ",
                obrigatorio=True
            )

            descricao_tipo = ler_texto(
                "Descrição do tipo (opcional): "
            )

            return {
                "bomba_id": None,
                "tipo_id": None,
                "novo_tipo": nome_tipo,
                "descricao_tipo": descricao_tipo,
                "fabricante": fabricante,
                "modelo": modelo,
                "descricao": descricao,
                "fonte": fonte
            }

        print("Opção inválida.")

def salvar_curva(tipo_curva, dados):
    cadastro = escolher_modelo()

    if cadastro is None:
        print("\nSalvamento cancelado.")
        return False

    rotacao = None

    while True:
        entrada = input(
            "\nRotação (rpm, Enter se desconhecida): "
        ).strip()

        if not entrada:
            break

        try:
            from math import isfinite

            valor = float(entrada.replace(",", "."))

            if isfinite(valor) and valor > 0:
                rotacao = valor
                break

        except ValueError:
            pass

        print("Informe uma rotação positiva.")

    rotor = ler_texto(
        "Diâmetro do rotor em mm (opcional): "
    )

    observacoes = ler_texto(
        "Observações (opcional): "
    )

    if rotor:
        observacoes = (
            f"Rotor = {rotor} mm. {observacoes}"
        ).strip()

    try:
        with closing(conectar()) as conexao:
            with conexao:

                bomba_id = cadastro["bomba_id"]

                if bomba_id is None:

                    tipo_id = cadastro["tipo_id"]

                    if tipo_id is None:
                        cursor = conexao.execute("""
                            INSERT INTO tipos_bombas
                            (nome, descricao)
                            VALUES (?, ?)
                        """, (
                            cadastro["novo_tipo"],
                            cadastro["descricao_tipo"]
                        ))

                        tipo_id = cursor.lastrowid

                    cursor = conexao.execute("""
                        INSERT INTO bombas
                        (
                            tipo_id,
                            fabricante,
                            modelo,
                            descricao,
                            fonte
                        )
                        VALUES (?, ?, ?, ?, ?)
                    """, (
                        tipo_id,
                        cadastro["fabricante"],
                        cadastro["modelo"],
                        cadastro["descricao"],
                        cadastro["fonte"]
                    ))

                    bomba_id = cursor.lastrowid

                if tipo_curva == "polinomial":
                    conexao.execute("""
                        INSERT INTO curvas_bombas
                        (
                            bomba_id,
                            tipo_curva,
                            a, b, c,
                            rotacao_rpm,
                            observacoes
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        bomba_id,
                        tipo_curva,
                        dados["a"],
                        dados["b"],
                        dados["c"],
                        rotacao,
                        observacoes
                    ))

                else:
                    conexao.execute("""
                        INSERT INTO curvas_bombas
                        (
                            bomba_id,
                            tipo_curva,
                            H0, k,
                            rotacao_rpm,
                            observacoes
                        )
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        bomba_id,
                        tipo_curva,
                        dados["H0"],
                        dados["k"],
                        rotacao,
                        observacoes
                    ))

        print("\nCurva salva com sucesso!")
        return True

    except sqlite3.Error as erro:
        print(f"\nErro ao salvar curva: {erro}")
        return False

def informar_manualmente():
    while True:
        print("\n========== TIPO DE CURVA ==========")
        print("1 - Polinomial: HB = a + bQ + cQ²")
        print("2 - Simplificada: HB = H0 - kQ²")
        print("0 - Voltar")

        escolha = input("Escolha: ").strip()

        if escolha == "0":
            return None

        if escolha == "1":
            tipo_curva = "polinomial"

            dados = {
                "a": ler_real("Coeficiente a: "),
                "b": ler_real("Coeficiente b: "),
                "c": ler_real("Coeficiente c: ")
            }
            break

        if escolha == "2":
            tipo_curva = "simplificada"

            H0 = ler_real(
                "Altura H0 (m): ",
                minimo=0
            )

            while True:
                k = ler_real("Coeficiente k: ")

                if k >= 0:
                    break

                print("O coeficiente k não pode ser negativo.")

            dados = {
                "H0": H0,
                "k": k
            }
            break

        print("Opção inválida.")

    print("\nDados informados:")

    for nome, valor in dados.items():
        print(f"{nome} = {valor}")

    if confirmar(
        "Deseja salvar esta curva no banco de dados?"
    ):
        salvar_curva(tipo_curva, dados)

    return dados

def selecionar_bomba():
    while True:
        print("\n========== DADOS DA BOMBA ==========")
        print("1 - Selecionar bomba cadastrada")
        print("2 - Informar curva manualmente")
        print("0 - Não utilizar curva de bomba")

        opcao = input("\nEscolha: ").strip()

        if opcao == "1":
            dados = selecionar_cadastrada()

            if dados is not None:
                return dados

        elif opcao == "2":
            dados = informar_manualmente()

            if dados is not None:
                return dados

        elif opcao == "0":
            return {}

        else:
            print("Opção inválida.")
