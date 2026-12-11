<div align="center">

<img width="444" alt="Wikipedia — imagem de apresentação" src="https://github.com/user-attachments/assets/0b056c3c-ca50-4be0-8ec5-1d2c6869ef26" />

**Previsão impossivel: Preveja o que a pessoa irá digitar antes mesmo dela digitar 🔥**

<img src="https://img.shields.io/badge/Python-3.9.6-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.9.6">
<img src="https://img.shields.io/badge/Flask-App-000000?style=flat-square&logo=flask&logoColor=white" alt="Flask">
<img src="https://img.shields.io/badge/Deploy-PythonAnywhere-1D9E75?style=flat-square" alt="PythonAnywhere">

</div>

## Como fazer a previsão

1. **Celular da previsão:** abra `https://SEU_SITE/wiki`. Deixe a página aberta, mantenha o aparelho conectado e coloque-o virado para baixo, fora da visão da pessoa.
2. **Celular da pessoa:** abra `https://SEU_SITE/`. A página inicial reproduz a aparência da Wikipédia.
3. Peça para a pessoa digitar o nome de um famoso, de um animal ou um país na pesquisa e enviar a busca (Use sua criatividade nessa etapa, a pessoa pode digitar o que quiser).
4. Enquanto isso, o celular da previsão será redirecionado automaticamente para o Google Imagens, mostrando imagens do assunto pesquisado.
5. Vire o celular e revele o resultado, como a previsão que você anunciou antes da pesquisa.

**Importante:** deixe a tela do celular da previsão ativa e não feche a aba `/wiki`. A tela fica branca até a pessoa buscar algo, o impacto está em anunciar a previsão primeiro (sem mostrar) e só depois revelar que o outro aparelho já está mostrando o resultado que foi digitado pela pessoa, uma previsão impossivel.

⚠️ É necessário dois dispositivos para funcionar. Você pode fazer com os celulares dos espectadores, ou fazer com o seu e com o do espectador, caso seja uma só pessoa.

Celular da "Vitima" - Aquilo que o espectador verá:

[Wikipédia, a enciclopédia livre.webm](https://github.com/user-attachments/assets/d862c114-3902-459b-acae-ca8f3e46a0a3)

Celular da Previsão - Aquilo que ocorre por trás das câmeras (o espectador verá somente depois de ter buscado algo):

[127.0.0.1_5000_wiki.webm](https://github.com/user-attachments/assets/a1eafc60-06dd-41c4-8114-479227662e47)

## Apresentação

<div align="center">

[![Assistir à apresentação no YouTube](https://img.youtube.com/vi/FSgRsjt4fdM/hqdefault.jpg)](https://youtu.be/FSgRsjt4fdM?t=21)

*Clique na miniatura para assistir à apresentação.*

</div>

## Hospedar no PythonAnywhere

1. **Baixe o código:** abra o arquivo [`wikipedia_force.py`](wikipedia_force.py) e baixe-o para o seu computador.

2. **Crie sua conta:** acesse [PythonAnywhere](https://www.pythonanywhere.com/) e crie uma conta gratuita.

3. **Crie o aplicativo:** entre na aba **Web**, clique em **Add a new web app** e escolha **Flask**. Selecione **Python 3.9.6** ou outra versão compatível disponível anterior ao Python 3.9.

4. **Prepare o código para a hospedagem:** abra o arquivo `wikipedia_force.py` que você baixou e remova este trecho do final:

```python
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
```

5. **Abra o arquivo do aplicativo:** volte ao **Dashboard** do PythonAnywhere e abra o arquivo `/home/seuusuario/mysite/app.py` na área **Files**. Substitua o conteúdo dele pelo código de `wikipedia_force.py` — já sem o trecho removido — e salve.

6. **Recarregue o aplicativo:** volte à aba **Web** e clique no botão **Reload**.

Pronto! Seu aplicativo estará hospedado e pronto para usar.

## Seus endereços

Troque `SEU_USUARIO` pelo seu usuário do PythonAnywhere:

| Uso | Endereço |
|---|---|
| Celular 1 — página principal | `https://SEU_USUARIO.pythonanywhere.com/` |
| Celular 2 — página de espera | `https://SEU_USUARIO.pythonanywhere.com/wiki` |

## Encurtar os links

Para facilitar o acesso:

1. Entre em [is.gd](https://is.gd/).
2. Cole o endereço principal e gere um link curto.
3. Repita o processo com o endereço terminado em `/wiki`.

Pronto: compartilhe cada link com o celular correspondente.

Exemplo: <a href="https://is.gd/zgoogle" target="_blank" rel="noopener noreferrer">is.gd/zgoogle</a>

## Testar no computador

Dentro da pasta `Python 3.9.6`, execute:

```bash
pip install flask requests
python wikipedia_force.py
```

Abra `http://127.0.0.1:5000/` e `http://127.0.0.1:5000/wiki` em duas abas.

---

<sub>Use buscas simples e não insira informações pessoais. Os dois aparelhos precisam acessar o mesmo site.</sub>
