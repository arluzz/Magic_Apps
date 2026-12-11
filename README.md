<div align="center">

# Forces

**Mágica no celular. Wikipédia no navegador.**

Uma coleção compacta de aplicativos gratuitos para aprender mágica e uma ferramenta de pesquisa em Flask.

</div>

## ✨ Apps de mágica

| Plataforma | Aplicativo | Sobre |
|---|---|---|
| Android | [Magic Tricks: Learn Easy Magic](https://play.google.com/store/apps/details?id=com.sumberayu.magictricks) | Truques de cartas, moedas e objetos do dia a dia. |
| iPhone | [Ilusio: Learn Magic Tricks](https://apps.apple.com/us/app/ilusio-learn-magic-tricks/id6819874625) | Aulas guiadas e truques para iniciantes. |

*Os apps podem oferecer anúncios, compras internas ou conteúdo pago. A disponibilidade varia por região.*

## 🧭 Wikipedia_Force.py

Página Flask inspirada na Wikipédia mobile, com artigo em destaque, eventos atuais e pesquisa com sugestões. Ao selecionar uma sugestão, o termo é enviado à rota `/api/set`; a página `/wiki` acompanha a busca e abre o Google Imagens.

### Executar

```bash
pip install flask requests
python Wikipedia_Force.py
```

Acesse **http://127.0.0.1:5000**. Mantenha `/wiki` aberto em outra aba para usar o redirecionamento.

---

<sub>Projeto independente, sem vínculo oficial com a Wikimedia ou com os aplicativos listados.</sub>
