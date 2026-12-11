<div align="center">

# WIKIPEDIA PREVISÃO

**Faça uma busca em um celular. Veja o resultado aparecer no outro.**

<img src="https://img.shields.io/badge/Python-3.9.6-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.9.6">
<img src="https://img.shields.io/badge/Flask-App-000000?style=flat-square&logo=flask&logoColor=white" alt="Flask">
<img src="https://img.shields.io/badge/Deploy-PythonAnywhere-1D9E75?style=flat-square" alt="PythonAnywhere">

</div>

## Como fazer a previsão

1. **Celular da previsão:** abra `https://SEU_SITE/wiki`. Deixe a página aberta, mantenha o aparelho conectado e coloque-o virado para baixo, fora da visão da pessoa.
2. **Celular da pessoa:** abra `https://SEU_SITE/`. A página inicial reproduz a aparência da Wikipédia.
3. Peça para a pessoa digitar o que quiser na pesquisa e enviar a busca.
4. Enquanto isso, o celular da previsão será redirecionado automaticamente para o Google Imagens, mostrando imagens do assunto pesquisado.
5. Vire o celular e revele o resultado, como a previsão que você anunciou antes da pesquisa.

**Dica:** deixe a tela do celular da previsão ativa e não feche a aba `/wiki`. A tela fica branca antes da pessoa buscar, o impacto está em anunciar a previsão primeiro e só depois revelar que o outro aparelho já está mostrando o resultado escolhido pela pessoa.

Celular da "Vitima" - Aquilo que o espectador verá:

[Wikipédia, a enciclopédia livre.webm](https://github.com/user-attachments/assets/d862c114-3902-459b-acae-ca8f3e46a0a3)

Celular da Previsão - Aquilo que acontece por trás das câmeras (o espectador verá depois de ter buscado algo):

[127.0.0.1_5000_wiki.webm](https://github.com/user-attachments/assets/a1eafc60-06dd-41c4-8114-479227662e47)

# Apresentação

<iframe width="1490" height="498" src="https://www.youtube.com/embed/FSgRsjt4fdM" title="Hacked by Appmazing - Magic App Review" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

## Hospedar no PythonAnywhere

### 1. Enviar o projeto

Acesse [PythonAnywhere](https://www.pythonanywhere.com/), abra **Consoles → Bash** e execute:

```bash
git clone https://github.com/arluzz/Magic_Apps.git
```

### 2. Instalar os pacotes

Ainda no Bash Console:

```bash
mkvirtualenv --python=/usr/bin/python3.9 magicapps-env
pip install flask requests
```

### 3. Criar o site

Na aba **Web**:

1. Clique em **Add a new web app**.
2. Escolha **Manual Configuration** e **Python 3.9.6**.
3. Em **Virtualenv**, informe:

```text
/home/SEU_USUARIO/.virtualenvs/magicapps-env
```

Troque `SEU_USUARIO` pelo seu nome de usuário do PythonAnywhere.

### 4. Configurar o WSGI

Na mesma aba **Web**, abra o arquivo WSGI. Apague o conteúdo de exemplo e cole:

```python
import sys

path = "/home/SEU_USUARIO/Magic_Apps/Python 3.9.6"
if path not in sys.path:
    sys.path.insert(0, path)

from wikipedia_force import app as application
```

Salve e clique em **Reload** na aba Web.

## Seus endereços

Troque `SEU_USUARIO` pelo seu usuário do PythonAnywhere:

| Uso | Endereço |
|---|---|
| Celular 1 — página principal | `https://SEU_USUARIO.pythonanywhere.com/` |
| Celular 2 — página de espera | `https://SEU_USUARIO.pythonanywhere.com/wiki` |

## Encurtar os links

Para facilitar o acesso:

1. Entre em [TinyURL](https://tinyurl.com/app).
2. Cole o endereço principal e crie um link curto.
3. Repita com o endereço terminado em `/wiki`.

Pronto: compartilhe cada link com o celular correspondente.

## Testar no computador

Dentro da pasta `Python 3.9.6`, execute:

```bash
pip install flask requests
python wikipedia_force.py
```

Abra `http://127.0.0.1:5000/` e `http://127.0.0.1:5000/wiki` em duas abas.

---

<sub>Use buscas simples e não insira informações pessoais. Os dois aparelhos precisam acessar o mesmo site.</sub>
