from pathlib import Path
from contextlib import closing
from database import conectar

BASE_PROJETO = Path(__file__).resolve().parent

LIVRO_PADRAO = "Fox - Introdução à Mecânica dos Fluidos"
EDICAO_PADRAO = "8ª"

SQL_CRIACAO = """
CREATE TABLE IF NOT EXISTS graficos_exercicios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    exercicio_id INTEGER NOT NULL,
    titulo TEXT NOT NULL,
    caminho TEXT NOT NULL,

    FOREIGN KEY (exercicio_id)
        REFERENCES exercicios(id)
        ON DELETE CASCADE,

    UNIQUE(exercicio_id, caminho)
)
"""

def abrir_conexao():

    conexao = conectar()

    conexao.execute("PRAGMA foreign_keys = ON")

    return conexao

def inicializar_tabela_graficos():

    with closing(abrir_conexao()) as conexao:

        with conexao:

            conexao.execute(SQL_CRIACAO)

def normalizar_caminho(caminho):

    arquivo = Path(caminho)

    if not arquivo.is_absolute():
        arquivo = BASE_PROJETO / arquivo

    arquivo = arquivo.resolve()

    try:
        relativo = arquivo.relative_to(
            BASE_PROJETO
        )

    except ValueError:
        raise ValueError(
            "O gráfico deve estar dentro "
            "da pasta do projeto."
        )

    if not arquivo.is_file():
        raise FileNotFoundError(
            f"Gráfico não encontrado: {arquivo}"
        )

    return relativo.as_posix()

def localizar_exercicio(
    conexao,
    capitulo,
    numero,
    item="",
    livro=LIVRO_PADRAO,
    edicao=EDICAO_PADRAO
):

    resultado = conexao.execute("""
        SELECT id
        FROM exercicios
        WHERE livro = ?
          AND edicao = ?
          AND capitulo = ?
          AND numero = ?
          AND COALESCE(item, '') = ?
        LIMIT 1
    """, (
        livro,
        edicao,
        str(capitulo),
        str(numero),
        item
    )).fetchone()

    if resultado is None:
        raise ValueError(
            f"Exercício {numero} do capítulo "
            f"{capitulo} não está cadastrado."
        )

    return resultado[0]

def registrar_grafico(
    capitulo,
    numero,
    titulo,
    caminho,
    item="",
    livro=LIVRO_PADRAO,
    edicao=EDICAO_PADRAO
):

    if not titulo or not titulo.strip():
        raise ValueError(
            "O gráfico deve possuir um título."
        )

    caminho_relativo = normalizar_caminho(
        caminho
    )

    inicializar_tabela_graficos()

    with closing(abrir_conexao()) as conexao:

        with conexao:

            exercicio_id = localizar_exercicio(
                conexao,
                capitulo=capitulo,
                numero=numero,
                item=item,
                livro=livro,
                edicao=edicao
            )

            conexao.execute("""
                INSERT INTO graficos_exercicios
                (
                    exercicio_id,
                    titulo,
                    caminho
                )
                VALUES (?, ?, ?)

                ON CONFLICT(exercicio_id, caminho)
                DO UPDATE SET
                    titulo = excluded.titulo
            """, (
                exercicio_id,
                titulo,
                caminho_relativo
            ))

            resultado = conexao.execute("""
                SELECT id
                FROM graficos_exercicios
                WHERE exercicio_id = ?
                  AND caminho = ?
            """, (
                exercicio_id,
                caminho_relativo
            )).fetchone()

            grafico_id = resultado[0]

    return grafico_id

def listar_graficos(
    capitulo,
    numero,
    item="",
    livro=LIVRO_PADRAO,
    edicao=EDICAO_PADRAO
):

    inicializar_tabela_graficos()

    with closing(abrir_conexao()) as conexao:

        exercicio_id = localizar_exercicio(
            conexao,
            capitulo=capitulo,
            numero=numero,
            item=item,
            livro=livro,
            edicao=edicao
        )

        resultados = conexao.execute("""
            SELECT
                id,
                titulo,
                caminho
            FROM graficos_exercicios
            WHERE exercicio_id = ?
            ORDER BY id
        """, (
            exercicio_id,
        )).fetchall()

    return [
        {
            "id": registro[0],
            "titulo": registro[1],
            "caminho": registro[2]
        }
        for registro in resultados
    ]

if __name__ == "__main__":

    inicializar_tabela_graficos()

    print(
        "Tabela graficos_exercicios "
        "inicializada com sucesso."
    )
