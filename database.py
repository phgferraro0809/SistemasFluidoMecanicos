import sqlite3
from pathlib import Path

PASTA_PROJETO = Path(__file__).resolve().parent

PASTA_BANCO = PASTA_PROJETO / "database"

CAMINHO_BANCO = PASTA_BANCO / "fluidomecanica.db"

CAMINHO_SCHEMA = PASTA_BANCO / "schema.sql"

def conectar():

    PASTA_BANCO.mkdir(
        parents=True,
        exist_ok=True
    )

    conexao = sqlite3.connect(CAMINHO_BANCO)

    conexao.row_factory = sqlite3.Row

    conexao.execute(
        "PRAGMA foreign_keys = ON"
    )

    return conexao

def inicializar_banco():

    sql = CAMINHO_SCHEMA.read_text(
        encoding="utf-8"
    )

    conexao = conectar()

    try:
        conexao.executescript(sql)
        conexao.commit()

    finally:
        conexao.close()

    print("Banco de dados inicializado com sucesso!")

if __name__ == "__main__":
    inicializar_banco()
