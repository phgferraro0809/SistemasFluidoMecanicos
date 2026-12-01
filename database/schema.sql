
PRAGMA foreign_keys = ON;

-- ==========================================
-- FLUIDOS
-- ==========================================

CREATE TABLE IF NOT EXISTS fluidos (
    id INTEGER PRIMARY KEY,
    nome TEXT NOT NULL COLLATE NOCASE UNIQUE,
    categoria TEXT,
    descricao TEXT
);

-- Propriedades em diferentes temperaturas
-- rho: kg/m³
-- mu: Pa.s
-- temperatura: °C
-- pressão: Pa

CREATE TABLE IF NOT EXISTS propriedades_fluidos (
    id INTEGER PRIMARY KEY,
    fluido_id INTEGER NOT NULL,
    temperatura_c REAL NOT NULL DEFAULT 20,
    rho REAL NOT NULL CHECK (rho > 0),
    mu REAL NOT NULL CHECK (mu > 0),
    fonte TEXT,
    observacoes TEXT,

    FOREIGN KEY (fluido_id)
        REFERENCES fluidos(id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,

    UNIQUE (fluido_id, temperatura_c)
);

CREATE INDEX IF NOT EXISTS idx_propriedades_fluido_temperatura
ON propriedades_fluidos (fluido_id, temperatura_c);


-- ==========================================
-- BOMBAS
-- ==========================================

CREATE TABLE IF NOT EXISTS tipos_bombas (
    id INTEGER PRIMARY KEY,
    nome TEXT NOT NULL COLLATE NOCASE UNIQUE,
    descricao TEXT
);

CREATE TABLE IF NOT EXISTS bombas (
    id INTEGER PRIMARY KEY,
    tipo_id INTEGER NOT NULL,
    fabricante TEXT,
    modelo TEXT NOT NULL,
    descricao TEXT,
    fonte TEXT,

    FOREIGN KEY (tipo_id)
        REFERENCES tipos_bombas(id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_bombas_tipo
ON bombas (tipo_id);


-- Curvas características:
-- Simplificada: HB = H0 - k * Q²
-- Polinomial: HB = a + b*Q + c*Q²

CREATE TABLE IF NOT EXISTS curvas_bombas (
    id INTEGER PRIMARY KEY,
    bomba_id INTEGER NOT NULL,

    tipo_curva TEXT NOT NULL
        CHECK (
            tipo_curva IN (
                'simplificada',
                'polinomial'
            )
        ),

    H0 REAL,
    k REAL,
    a REAL,
    b REAL,
    c REAL,

    rotacao_rpm REAL
        CHECK (
            rotacao_rpm IS NULL
            OR rotacao_rpm > 0
        ),

    observacoes TEXT,

    FOREIGN KEY (bomba_id)
        REFERENCES bombas(id)
        ON UPDATE CASCADE
        ON DELETE CASCADE,

    CHECK (
        (
            tipo_curva = 'simplificada'
            AND H0 IS NOT NULL AND H0 >= 0
            AND k IS NOT NULL AND k >= 0
            AND a IS NULL AND b IS NULL
            AND c IS NULL
        )
        OR
        (
            tipo_curva = 'polinomial'
            AND a IS NOT NULL
            AND b IS NOT NULL
            AND c IS NOT NULL
            AND H0 IS NULL
            AND k IS NULL
        )
    )
);

CREATE INDEX IF NOT EXISTS idx_curvas_bomba
ON curvas_bombas (bomba_id);


-- ==========================================
-- EXERCÍCIOS DO FOX
-- ==========================================

CREATE TABLE IF NOT EXISTS exercicios (
    id INTEGER PRIMARY KEY,

    livro TEXT NOT NULL,
    edicao TEXT NOT NULL,
    capitulo TEXT NOT NULL,
    numero TEXT NOT NULL,
    item TEXT NOT NULL DEFAULT '',

    assunto TEXT,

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

    resultados_esperados_json TEXT NOT NULL
        CHECK (json_valid(resultados_esperados_json)),

    observacoes TEXT,

    UNIQUE (
        livro,
        edicao,
        capitulo,
        numero,
        item
    )
);

-- ==========================================
-- GRÁFICOS ASSOCIADOS A EXERCÍCIOS
-- ==========================================

CREATE TABLE IF NOT EXISTS graficos_exercicios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    exercicio_id INTEGER NOT NULL,

    titulo TEXT NOT NULL,

    caminho TEXT NOT NULL,

    FOREIGN KEY (exercicio_id)
        REFERENCES exercicios(id)
        ON DELETE CASCADE,

    UNIQUE(exercicio_id, caminho)
);

CREATE INDEX IF NOT EXISTS idx_exercicios_capitulo
ON exercicios (livro, edicao, capitulo);


CREATE TABLE IF NOT EXISTS resolucoes_salvas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    titulo TEXT NOT NULL,

    tipo TEXT NOT NULL CHECK (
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
        DEFAULT (datetime('now', 'localtime'))
);
