<div align="center">

# WIKIPEDIA FORCE

### O truque de mentalismo com duas telas

**Uma busca no primeiro celular. Um resultado surpresa no segundo.**

<img src="https://img.shields.io/badge/Python-3.9.x-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.9.x">
<img src="https://img.shields.io/badge/Flask-Web_App-000000?style=flat-square&logo=flask&logoColor=white" alt="Flask">
<img src="https://img.shields.io/badge/Deploy-PythonAnywhere-1D9E75?style=flat-square" alt="PythonAnywhere">

</div>

---

## ✨ Como funciona

O **Wikipedia Force** é uma demonstração de mágica/mentalismo digital que usa dois celulares conectados ao mesmo site.

1. **Celular 2 — preparação:** abra o endereço do site terminado em `/wiki` e deixe essa página aberta.
2. **Celular 1 — participante:** abra a página principal do site e peça à pessoa para pesquisar qualquer assunto comum.
3. **A surpresa:** assim que a busca for enviada, o celular 2 detecta o novo termo e abre automaticamente o Google Imagens com aquela pesquisa.

Você pode apresentar como uma previsão de entretenimento e revelar depois como o efeito funciona.

> **O segredo técnico:** a página principal envia o termo para a rota `/api/set`. A página `/wiki` consulta `/api/last` periodicamente e, ao detectar uma busca nova, redireciona para o Google Imagens. Não existe previsão real: é uma comunicação entre os dois celulares pelo servidor.

## 🚀 Publicar no PythonAnywhere

### 1. Envie o projeto

Entre no [PythonAnywhere](https://www.pythonanywhere.com/), abra **Consoles → Bash** e execute:

```bash
git clone https://github.com/arluzz/Magic_Apps.git
```

O arquivo do aplicativo ficará em:

```text
/home/SEU_USUARIO/Magic_Apps/Python 3.9.6/wikipedia_force.py
```

Troque `SEU_USUARIO` pelo seu usuário do PythonAnywhere.

### 2. Instale as dependências

No Bash Console, crie um ambiente virtual Python 3.9 e instale os pacotes:

```bash
mkvirtualenv --python=/usr/bin/python3.9 magicapps-env
pip install flask requests
```

Na aba **Web**, crie um novo site em **Add a new web app → Manual Configuration** e selecione Python 3.9, caso essa versão esteja disponível na imagem do seu sistema. A versão escolhida no site deve ser a mesma usada no ambiente virtual.

Na seção **Virtualenv** da aba Web, informe:

```text
/home/SEU_USUARIO/.virtualenvs/magicapps-env
```

**Atenção:** o nome da pasta do projeto indica Python 3.9.6, mas o PythonAnywhere disponibiliza versões por imagem de sistema. Confira as versões disponíveis na sua conta; pode não ser possível selecionar exatamente o patch 3.9.6.

### 3. Configure o arquivo WSGI

Na aba **Web**, clique no link do arquivo WSGI e adicione o bloco abaixo na parte de configuração Flask. Substitua o usuário pelo seu:

```python
import sys

path = "/home/SEU_USUARIO/Magic_Apps/Python 3.9.6"
if path not in sys.path:
    sys.path.insert(0, path)

from wikipedia_force import app as application
```

Salve o arquivo e volte à aba **Web**. Clique em **Reload**.

O PythonAnywhere importa a variável WSGI `application`; não execute `app.run()` manualmente no arquivo WSGI. No script, a chamada `app.run()` já está protegida pelo bloco `if __name__ == '__main__':`, então ela não é executada durante a importação WSGI.

### 4. Abra seu site

O endereço público será parecido com:

```text
https://SEU_USUARIO.pythonanywhere.com/
```

Use os dois endereços:

| Celular | Endereço |
|---|---|
| **1 — busca** | `https://SEU_USUARIO.pythonanywhere.com/` |
| **2 — efeito** | `https://SEU_USUARIO.pythonanywhere.com/wiki` |

Substitua `SEU_USUARIO` pelo nome da sua conta.

## 🔗 Encurtar os links

Para deixar os endereços mais fáceis de digitar ou compartilhar:

1. Abra [TinyURL](https://tinyurl.com/app).
2. Cole o endereço principal do celular 1 e crie um link curto.
3. Repita com o endereço terminado em `/wiki), usado no celular 2.
4. Escolha um alias personalizado, se estiver disponível, ou deixe o serviço gerar um automaticamente.

Crie **dois links curtos diferentes**: um para a página principal e outro para `/wiki`. Confira cada um antes de usar.

## 🧪 Testar no computador

Com Python e as dependências instaladas:

```bash
pip install flask requests
python wikipedia_force.py
```

Abra `http://127.0.0.1:5000/` para a página principal e `http://127.0.0.1:5000/wiki` para a página que recebe o efeito.

## ⚠️ Observações importantes

- Os dois celulares precisam acessar **a mesma publicação** do aplicativo.
- Abra `/wiki` no celular 2 **antes** de fazer a busca no celular 1 e mantenha a página ativa.
- O aplicativo compartilha a busca mais recente entre as sessões. Faça uma demonstração por vez.
- O termo pesquisado fica disponível pela rota `/api/last` enquanto estiver no estado em memória do aplicativo. Não use pesquisas pessoais, sensíveis ou privadas.
- Esta versão guarda o estado em memória. Ela foi pensada para **um único worker**: contas gratuitas do PythonAnywhere têm um worker; em contas com vários workers, cada processo pode manter uma cópia diferente do estado, e o efeito pode falhar. Para vários workers, seria necessário adaptar o código para usar armazenamento compartilhado.
- Em contas gratuitas, o acesso de saída do servidor é limitado a uma lista de domínios permitidos. Como as sugestões consultam `pt.wikipedia.org`, elas podem falhar caso esse domínio não esteja liberado. Se isso acontecer, verifique a lista de permissões do PythonAnywhere; a busca digitada e enviada com Enter ainda aciona a comunicação do efeito.
- Para repetir a demonstração depois que o celular 2 for redirecionado, recarregue o aplicativo na aba **Web** do PythonAnywhere e abra novamente `/wiki` antes da próxima busca.
- Use como brincadeira de mágica com participantes; explique o mecanismo depois. Não apresente como previsão real.

## 📚 Referências

- [PythonAnywhere — configuração de aplicações Flask](https://help.pythonanywhere.com/pages/Flask/)
- [PythonAnywhere — versões de Python disponíveis](https://help.pythonanywhere.com/pages/PythonVersions/)
- [PythonAnywhere — estado global e múltiplos workers](https://help.pythonanywhere.com/pages/GlobalStateAndWebApps/)
- [PythonAnywhere — restrições de acesso externo em contas gratuitas](https://help.pythonanywhere.com/pages/403ForbiddenError/)
- [TinyURL — como criar um link curto](https://tinyurl.com/blog/how-create-tinyurl-link/)

---

<div align="center">

**WIKIPEDIA FORCE** · Demonstração de mentalismo digital

</div>
