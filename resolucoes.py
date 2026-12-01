import json
import math
from datetime import datetime
from contextlib import closing

from database import conectar

def normalizar_json(valor):

    if isinstance(valor, dict):
        return {
            str(chave): normalizar_json(item)
            for chave, item in valor.items()
        }

    if isinstance(valor, (list, tuple)):
        return [
            normalizar_json(item)
            for item in valor
        ]

    if hasattr(valor, "tolist"):
        return normalizar_json(valor.tolist())

    if isinstance(valor, float):
        if not math.isfinite(valor):
            raise ValueError(
                "Não é possível salvar NaN "
                "ou valores infinitos."
            )

    if valor is None or isinstance(
        valor, (str, int, float, bool)
    ):
        return valor

    raise TypeError(
        "Tipo não suportado no salvamento: "
        f"{type(valor).__name__}"
    )

def salvar_resolucao(
    tipo,
    titulo,
    dados,
    resultados,
    historico=None,
    configuracao=None
):

    tipos_permitidos = {
        "hidraulica",
        "bomba",
        "rede",
        "canal"
    }

    if tipo not in tipos_permitidos:
        raise ValueError(
            "Tipo de resolução inválido."
        )

    titulo = titulo.strip()

    if not titulo:
        titulo = (
            f"{tipo.capitalize()} - "
            f"{datetime.now():%d/%m/%Y %H:%M}"
        )

    if not resultados:
        raise ValueError(
            "Não existem resultados para salvar."
        )

    campos = [
        json.dumps(
            normalizar_json(conteudo),
            ensure_ascii=False,
            allow_nan=False
        )
        for conteudo in (
            dados,
            resultados,
            historico or [],
            configuracao or {}
        )
    ]

    with closing(conectar()) as conexao:

        with conexao:

            conexao.execute("""
                CREATE TABLE IF NOT EXISTS
                resolucoes_salvas
                (
                    id INTEGER PRIMARY KEY
                       AUTOINCREMENT,

                    titulo TEXT NOT NULL,

                    tipo TEXT NOT NULL
                    CHECK (
                        tipo IN (
                            'hidraulica',
                            'bomba',
                            'rede',
                            'canal'
                        )
                    ),

                    dados_json TEXT NOT NULL
                    CHECK (json_valid(dados_json)),

                    resultados_json TEXT NOT NULL
                    CHECK (json_valid(resultados_json)),

                    historico_json TEXT NOT NULL
                    CHECK (json_valid(historico_json)),

                    configuracao_json TEXT NOT NULL
                    CHECK (json_valid(configuracao_json)),

                    criado_em TEXT NOT NULL
                    DEFAULT (
                        datetime('now', 'localtime')
                    )
                )
            """)

            cursor = conexao.execute("""
                INSERT INTO resolucoes_salvas
                (
                    titulo,
                    tipo,
                    dados_json,
                    resultados_json,
                    historico_json,
                    configuracao_json
                )

                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                titulo,
                tipo,
                *campos
            ))

            return cursor.lastrowid


def listar_resolucoes():

    with closing(conectar()) as conexao:

        tabela = conexao.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name = 'resolucoes_salvas'
        """).fetchone()

        if tabela is None:
            return []

        registros = conexao.execute("""
            SELECT
                id,
                titulo,
                tipo,
                criado_em
            FROM resolucoes_salvas
            ORDER BY id DESC
        """).fetchall()

        return [dict(r) for r in registros]


def buscar_resolucao(id_resolucao):

    with closing(conectar()) as conexao:

        registro = conexao.execute("""
            SELECT *
            FROM resolucoes_salvas
            WHERE id = ?
        """, (id_resolucao,)).fetchone()

        if registro is None:
            return None

        registro = dict(registro)

        for campo in (
            "dados",
            "resultados",
            "historico",
            "configuracao"
        ):
            registro[campo] = json.loads(
                registro.pop(f"{campo}_json")
            )

        return registro
