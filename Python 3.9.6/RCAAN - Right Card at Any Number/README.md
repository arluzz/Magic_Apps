# RCAAN — Right Card at Any Number

<div align="center">
  <p><strong>Uma ferramenta web para trabalhar com cartas e posições em um baralho de 52 cartas.</strong></p>
  <p>
    <img src="https://img.shields.io/badge/Python-3.9.6-3776AB?logo=python&logoColor=white" alt="Python 3.9.6">
    <img src="https://img.shields.io/badge/Flask-Web%20App-000000?logo=flask&logoColor=white" alt="Flask">
    <img src="https://img.shields.io/badge/Deck-52%20cards-555555" alt="Baralho de 52 cartas">
    <img src="https://img.shields.io/badge/Interface-PWA-6A5ACD" alt="PWA">
  </p>
</div>

O **RCAAN** é uma aplicação feita em Python e Flask com uma interface simples para sortear cartas e posições, configurar diferentes sequências de baralho e trabalhar com uma carta de referência (*face card*).

A aplicação inclui as 52 faces de cartas em SVG, pré-carregamento de imagens e suporte a recursos PWA para facilitar o uso também em dispositivos móveis.

## Funcionalidades

- **Carta aleatória:** seleciona uma carta do baralho.
- **Posição aleatória:** seleciona uma posição entre 1 e 52.
- **Controle de repetição:** acompanha as cartas/posições já utilizadas durante a rodada.
- **Sequências prontas:** inclui Mnemonica, Aronson e Stebbins.
- **Sequência personalizada:** permite editar uma sequência própria de 52 posições.
- **Configuração de força:** oferece opções relacionadas à quantidade de cliques e à carta de face.
- **Cartas em SVG:** imagens locais, leves e escaláveis.
- **Pré-carregamento e cache:** prepara as imagens para deixar as próximas trocas mais rápidas.
- **PWA:** pode ser instalado na tela inicial de dispositivos compatíveis e mantém recursos em cache para uso offline após o carregamento inicial.

## Tecnologias

| Tecnologia | Uso |
| --- | --- |
| Python 3.9.6 | Lógica da aplicação |
| Flask | Servidor web e rotas da API |
| HTML, CSS e JavaScript | Interface e interações |
| SVG | Faces das cartas |
| Service Worker | Cache e suporte offline |

## Instalação

### Requisitos

- Python **3.9.6** (ou uma versão compatível do Python 3.9).
- pip.

### Windows

Abra o terminal dentro desta pasta — a mesma que contém `RCAAN.py` — e execute:

```powershell
py -3.9 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install Flask
```

Caso o PowerShell bloqueie a ativação do ambiente virtual, você também pode executar o programa diretamente após instalar o Flask:

```powershell
python -m pip install Flask
```

## Executar

Com o ambiente preparado, inicie o servidor:

```bash
python RCAAN.py
```

Depois, abra no navegador:

```text
http://127.0.0.1:5000
```

Mantenha a pasta `cards/` ao lado de `RCAAN.py`. Ela contém as imagens utilizadas pela aplicação.

## Como usar

1. Abra o RCAAN no navegador e informe o código de acesso configurado na aplicação.
2. Use **Gerar carta aleatória** para obter uma carta ou **Gerar número aleatório** para obter uma posição.
3. Abra as configurações pelo pequeno ponto no canto superior da interface.
4. Selecione Mnemonica, Aronson, Stebbins ou uma sequência personalizada.
5. Ajuste as opções de cliques e a carta de face conforme a configuração desejada.
6. Para iniciar uma nova rodada e limpar o histórico de itens utilizados, clique na carta principal.

### Sequências disponíveis

| Sequência | Descrição |
| --- | --- |
| Mnemonica | Ordem Mnemonica incorporada ao projeto |
| Aronson | Ordem Aronson incorporada ao projeto |
| Stebbins | Ordem Stebbins incorporada ao projeto |
| Custom | Sequência definida pelo usuário |

## Estrutura do projeto

```text
RCAAN - Right Card at Any Number/
├── RCAAN.py
├── README.md
└── cards/
    ├── AS.svg
    ├── 2S.svg
    ├── ...
    └── README.txt
```

A pasta `cards/` reúne as 52 faces do baralho. Os arquivos SVG são carregados localmente pela aplicação.

## Configuração de acesso

O código de acesso é definido pela variável `PASSWORD`, no início de `RCAAN.py`. Altere esse valor antes de compartilhar sua cópia.

A tela de acesso é uma barreira simples para uso local; não deve ser considerada um sistema de autenticação robusto para disponibilizar a aplicação publicamente na internet.

## Créditos das cartas

As faces SVG incluídas em `cards/` vêm do projeto [Public-Domain-and-CC0-Playing-Cards](https://github.com/AustinGabriel/Public-Domain-and-CC0-Playing-Cards), disponibilizado sob a licença **CC0 1.0 Universal**.

O conjunto utiliza arte clássica de cartas de pôquer e **não é uma arte oficial da marca Bicycle**.

---

<div align="center">
  <sub>RCAAN — Right Card at Any Number · Python 3.9.6 + Flask</sub>
</div>
