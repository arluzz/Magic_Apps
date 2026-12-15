# Gerador de cartas aleatórias — A Quarta Carta

Aplicação de mágica com baralho virtual, feita em **Python 3.9.6 + Flask**. O arquivo principal é `QuartaCarta.py`; a interface HTML, CSS e JavaScript já ficam dentro dele.

## 1. Instalação

Abra o terminal na pasta deste projeto e instale as dependências:

```bash
python -m pip install Flask itsdangerous
```

Inicie o aplicativo:

```bash
python QuartaCarta.py
```

Abra no navegador:

```
http://127.0.0.1:5000
```

As imagens das cartas são carregadas de um baralho SVG publicado sob licença **CC0**. Por isso, é necessária uma conexão com a internet na primeira abertura. O navegador faz o pré-carregamento das faces para acelerar as revelações seguintes.

## 2. Preparar a mágica

Faça esta preparação antes de mostrar a tela ao espectador:

1. Abra o gerador e deixe as cartas carregarem.
2. Na área das cartas, faça **quatro arrastos horizontais para a direita**, um de cada vez, sobre uma carta virada para baixo.
3. O painel discreto de configuração será aberto.
4. Digite quantas tentativas completas devem ser aleatórias antes da carta especial.
5. Pressione o botão **✓** para salvar. O tabuleiro será preparado novamente.

O gesto de configuração é destinado somente a quem apresenta a mágica. Não é necessário explicar esse gesto ao espectador.

## 3. Escolher a quantidade de tentativas

O número configurado representa **tentativas de quatro cartas**, não a quantidade individual de cliques.

| Valor | Resultado |
|---:|---|
| `0` | A quarta carta da próxima sequência será a **Q♦**. |
| `1` | A primeira sequência de quatro será aleatória; na sequência seguinte, a quarta será **Q♦**. |
| `2` | Duas sequências completas serão aleatórias; na terceira, a quarta será **Q♦**. |
| `3` | Três sequências completas serão aleatórias; na quarta, a quarta será **Q♦**. |

Exemplo: com o valor `2`, as primeiras oito escolhas formam duas sequências aleatórias. A **12ª escolha**, que é a quarta carta da terceira sequência, será a Q♦.

É possível configurar qualquer valor inteiro de **0 a 999**.

## 4. Apresentar o efeito

1. Mostre o tabuleiro com as cartas espalhadas.
2. Peça ao espectador para escolher quatro cartas viradas para baixo, em posições diferentes.
3. Revele cada escolha individualmente, sem apressar a animação.
4. Quando chegar à quarta escolha da sequência preparada, a carta revelada será a **Dama de Ouros (Q♦)**.
5. Faça uma pausa e deixe o espectador observar a carta.

As cartas restantes continuam clicáveis depois da quarta escolha. O tabuleiro permite revelar até 16 posições antes de precisar de uma nova página.

**Dica de apresentação:** mantenha o foco na liberdade de escolha das posições e revele as cartas uma por vez. Evite abrir o painel de configuração durante a apresentação.

## 5. Atualização da página e intervalo de cinco minutos

Depois de uma sequência completa, atualizar a página prepara uma nova mesa. O estado é mantido por um cookie assinado no navegador:

- Depois que a Q♦ é forçada, ela não será forçada novamente naquele navegador durante **cinco minutos**.
- Durante esse intervalo, as novas escolhas seguem aleatórias.
- Ao terminar o intervalo, o ciclo de tentativas começa novamente de acordo com o valor configurado.
- O cookie pertence ao perfil do navegador utilizado. Outro navegador ou uma janela anônima terá um estado separado.

Se a página for atualizada antes de completar quatro escolhas, as escolhas já feitas são restauradas.

## 6. Observações

- **Python:** 3.9.6.
- **Servidor:** Flask.
- **Arquivo principal:** `QuartaCarta.py`.
- **Porta padrão:** `5000`.
- **Imagens:** baralho SVG CC0 de [AustinGabriel/Public-Domain-and-CC0-Playing-Cards](https://github.com/AustinGabriel/Public-Domain-and-CC0-Playing-Cards).
- **Conexão:** necessária para baixar as imagens do baralho na primeira utilização.

---

<div align="center">

**A Quarta Carta — Force**

</div>
