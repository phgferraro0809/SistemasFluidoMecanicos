# Sistemas Fluidomecânicos

Projeto desenvolvido em Python para a disciplina de Sistemas Fluidomecânicos. O programa resolve exercícios de hidráulica, bombas, redes de tubulações e canais abertos a partir dos dados informados pelo usuário, com execução pelo terminal.

## Funcionalidades

- Cálculo de vazão, velocidade, pressão, número de Reynolds e perdas de carga.
- Equações de Bernoulli e fator de atrito pelos métodos de Haaland e Colebrook.
- Cálculos de bombas: altura manométrica, potência, rendimento, curvas características, associações, leis de afinidade e NPSH.
- Simulação de redes de tubulações, com verificação da conservação de massa e energia.
- Cálculos de energia específica, profundidade crítica e soluções alternativas em canais abertos.
- Geração e salvamento de gráficos para redes e canais.
- Cadastro e consulta de fluidos, propriedades físicas e bombas.
- Banco de dados SQLite para armazenamento de exercícios e resultados.
- Salvamento de resoluções realizadas pelo programa, incluindo dados informados, resultados e etapas dos cálculos.
- Consulta de exercícios cadastrados e resoluções salvas diretamente pelo terminal.

## Bibliotecas utilizadas

- SymPy
- NumPy
- SciPy
- Matplotlib
- SQLite (biblioteca padrão do Python)

## Como executar

É necessário ter o Python 3 instalado.

Para baixar o projeto, use o comando `git clone https://github.com/phgferraro0809/SistemasFluidoMecanicos`.

Depois, entre na pasta do projeto e instale as dependências com `pip install sympy numpy scipy matplotlib`.

Para iniciar o programa, execute `python menu.py`.

O menu possui as seguintes opções:

1. Resolver equações hidráulicas
2. Resolver problemas de bombas
3. Simular rede de tubulações
4. Escoamento em canais abertos
5. Cadastros
6. Consultar exercícios e resoluções
0. Sair

Basta escolher a opção desejada e informar os dados solicitados. O programa identifica as equações aplicáveis e apresenta os resultados no terminal.

Quando disponíveis, os gráficos podem ser exibidos e salvos na pasta `graficos/`. Após a resolução de um problema, o usuário também pode salvar os dados e resultados no banco de dados para consultas posteriores.

## Banco de dados

O projeto utiliza SQLite, com o banco armazenado em `database/fluidomecanica.db` e sua estrutura definida em `database/schema.sql`.

O banco permite armazenar fluidos e suas propriedades, bombas e curvas características, exercícios de referência e resoluções realizadas pelo usuário.

Os exercícios cadastrados podem ser consultados com seus dados e resultados de referência, enquanto as resoluções salvas preservam os valores e cálculos efetivamente realizados pelo programa.

## Arquivos

- `hidraulica.py` — equações de hidráulica e canais abertos.
- `bombas.py` — equações relacionadas a bombas.
- `solver.py` — identificação e resolução das equações a partir dos dados conhecidos.
- `sistemas.py` — simulação de redes de tubulações e geração de gráficos.
- `menu.py` — interação com o usuário pelo terminal.
- `database.py` — conexão e inicialização do banco de dados.
- `resolucoes.py` — salvamento e consulta de resoluções.
- `cadastros.py` — gerenciamento dos cadastros disponíveis.
- `fluidos_db.py` — operações de banco de dados relacionadas aos fluidos.
- `bombas_db.py` — operações de banco de dados relacionadas às bombas.
- `graficos_db.py` — gerenciamento de gráficos associados aos exercícios.

O projeto foi desenvolvido para fins acadêmicos.