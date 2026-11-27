# Sistemas Fluidomecânicos

Projeto desenvolvido em Python para a disciplina de Sistemas Fluidomecânicos. O programa resolve exercícios de hidráulica, bombas e redes de tubulações a partir dos dados informados pelo usuário, com execução pelo terminal.

## Funcionalidades

- Cálculo de vazão, velocidade, pressão, número de Reynolds e perdas de carga.
- Equações de Bernoulli e fator de atrito pelos métodos de Haaland e Colebrook.
- Cálculos de bombas: altura manométrica, potência, rendimento, curvas características e associações.
- Simulação de redes de tubulações, com verificação da conservação de massa e energia.
- Cálculos de energia específica e profundidade crítica em canais abertos.
- Geração de gráficos para redes e canais.

## Bibliotecas utilizadas

- SymPy
- NumPy
- SciPy
- Matplotlib

## Como executar

É necessário ter o Python 3 instalado.

Para baixar o projeto, use o comando `git clone https://github.com/phgferraro0809/SistemasFluidoMecanicos`

Depois, entre na pasta do projeto e instale as dependências com `pip install sympy numpy scipy matplotlib`.

Para iniciar o programa, execute `python menu.py`.

O menu possui as seguintes opções:

1. Resolver equações hidráulicas
2. Resolver problemas de bombas
3. Simular rede de tubulações
4. Escoamento em canais abertos
0. Sair

Basta escolher a opção desejada e informar os dados solicitados. Os resultados aparecem no terminal e, quando disponíveis, os gráficos podem ser exibidos e salvos na pasta `graficos/`.

## Arquivos

- `hidraulica.py` — equações de hidráulica e canais abertos.
- `bombas.py` — equações relacionadas a bombas.
- `solver.py` — resolução das equações a partir dos dados conhecidos.
- `sistemas.py` — simulação de redes e geração de gráficos.
- `menu.py` — interação com o usuário pelo terminal.

O projeto foi desenvolvido para fins acadêmicos.