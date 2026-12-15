<div align="center">

# A Quarta Carta — Force

**Faça uma previsão e revele a Dama de Ouros na posição escolhida. 🂭**

<img src="https://img.shields.io/badge/Python-3.9.6-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.9.6">
<img src="https://img.shields.io/badge/Flask-Web_App-000000?style=flat-square&logo=flask&logoColor=white" alt="Flask">
<img src="https://img.shields.io/badge/Deck-SVG%20CC0-2E8B57?style=flat-square" alt="Cartas SVG CC0">
<img src="https://img.shields.io/badge/Interface-Fullscreen-333333?style=flat-square" alt="Interface fullscreen">

</div>

## Como fazer a mágica

1. **Abra o gerador:** inicie o aplicativo e deixe as cartas terminarem de carregar. Na primeira abertura, é necessário ter conexão com a internet para baixar as imagens do baralho.
2. **Prepare a previsão em segredo:** sobre a área das cartas, faça **quatro arrastos horizontais para a direita**, um por vez. O painel de configuração será aberto.
3. **Defina o momento da previsão:** informe quantas sequências completas de quatro cartas deverão ser aleatórias antes da carta especial aparecer.
4. **Salve a configuração:** pressione o botão **✓**. O tabuleiro será preparado novamente.
5. **Entregue a escolha ao espectador:** peça para a pessoa clicar em cartas diferentes e revele cada uma individualmente.
6. **Faça a revelação:** quando chegar à quarta carta do grupo programado, será revelada a **Dama de Ouros (Q♦)**.

**Importante:** o espectador não precisa conhecer o gesto usado para abrir as configurações. Faça a preparação antes de entregar o dispositivo e mantenha a página aberta durante a apresentação.

## Configurar a previsão

O campo de configuração indica quantos grupos completos de quatro cartas serão aleatórios antes da força.

| Configuração | O que acontece |
|:---:|---|
| `0` | A 4ª carta revelada será a Q♦. |
| `1` | As primeiras 4 serão aleatórias; a 8ª será a Q♦. |
| `2` | As primeiras 8 serão aleatórias; a 12ª será a Q♦. |
| `3` | As primeiras 12 serão aleatórias; a 16ª será a Q♦. |

É possível usar qualquer número inteiro entre **0 e 999**.

**Exemplo:** configure `2` para que as primeiras duas sequências de quatro cartas sejam aleatórias. A previsão acontece na quarta carta da terceira sequência — ou seja, na 12ª escolha.

As cartas continuam clicáveis depois da quarta escolha. O tabuleiro permite revelar até 16 cartas sem reiniciar a apresentação.

## O que acontece depois da revelação

O navegador usa um cookie assinado para guardar o estado da apresentação.

- Depois que a Q♦ é forçada, uma nova força fica bloqueada por **5 minutos** naquele navegador.
- Durante esse intervalo, a rotina não força outra Q♦; as escolhas seguem o sorteio normal.
- Quando o intervalo termina, a contagem é reiniciada para uma nova apresentação.
- Atualizar a página depois de pelo menos quatro escolhas prepara uma nova mesa, mantendo o intervalo de cinco minutos.
- Se atualizar antes da quarta escolha, as cartas já reveladas são restauradas.

O estado pertence ao perfil do navegador. Outro navegador ou uma janela anônima terá um cookie separado.

## Instalação e execução

O projeto inteiro está em um único arquivo Python: [`QuartaCarta.py`](QuartaCarta.py). A interface HTML, CSS e JavaScript já estão incorporadas nele.

1. **Instale as dependências:**

   ```bash
   python -m pip install Flask itsdangerous
   ```

2. **Execute o aplicativo:**

   ```bash
   python QuartaCarta.py
   ```

3. **Abra no navegador:**

   ```
   http://127.0.0.1:5000
   ```

## Hospedar no PythonAnywhere

1. **Baixe o código:** abra [`QuartaCarta.py`](QuartaCarta.py) e baixe o arquivo para o computador.
2. **Crie sua conta:** acesse [PythonAnywhere](https://www.pythonanywhere.com/).
3. **Crie o aplicativo web:** na aba **Web**, clique em **Add a new web app** e escolha **Manual Configuration**. Selecione uma versão Python compatível com o código.
4. **Envie o arquivo:** coloque `QuartaCarta.py` em uma pasta do seu projeto, por exemplo `/home/SEU_USUARIO/mysite/`.
5. **Instale as dependências:** abra um console Bash e instale Flask e ItsDangerous no ambiente Python usado pelo aplicativo:

   ```bash
   pip install Flask itsdangerous
   ```

6. **Configure o WSGI:** na aba **Web**, abra o link do arquivo WSGI e configure o caminho e a importação do aplicativo. Exemplo:

   ```python
   import os
   import sys

   path = '/home/SEU_USUARIO/mysite'
   if path not in sys.path:
       sys.path.insert(0, path)

   # Use uma chave longa e mantenha o mesmo valor entre reinicializações.
   os.environ['FLASK_SECRET_KEY'] = 'COLOQUE_UMA_CHAVE_LONGA_E_ALEATORIA'

   from QuartaCarta import app as application
   ```

   Troque `SEU_USUARIO` pelo seu usuário do PythonAnywhere. Gere uma chave aleatória longa e mantenha o mesmo valor no WSGI. Isso permite que o Flask continue validando os cookies assinados.

7. **Recarregue o site:** volte à aba **Web** e clique em **Reload**.

O PythonAnywhere carrega o Flask pelo WSGI. Não é necessário executar o servidor de desenvolvimento com `app.run()` na hospedagem. Consulte também o [guia oficial de aplicações Flask do PythonAnywhere](https://help.pythonanywhere.com/pages/Flask/).

## Seu endereço

Depois da publicação, substitua `SEU_USUARIO` pelo usuário da sua conta:

| Uso | Endereço |
|---|---|
| Gerador de cartas | `https://SEU_USUARIO.pythonanywhere.com/` |

Você pode criar um link curto em [is.gd](https://is.gd/) para facilitar o acesso durante a apresentação.

## Créditos

As faces e o verso das cartas são imagens SVG do projeto [Public-Domain-and-CC0-Playing-Cards](https://github.com/AustinGabriel/Public-Domain-and-CC0-Playing-Cards), disponibilizadas sob licença **CC0**.

<div align="center">

**A Quarta Carta — Force**

*Prepare a previsão. Deixe o espectador escolher. Revele a carta.*

</div>
