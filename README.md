# Opexor — site institucional e comercial em Django

Site da **Opexor Comércio Atacadista Ltda** (CNPJ 63.140.219/0001-06), construído na mesma lógica do projeto
GN Nordeste (Django + painel Jazzmin, conteúdo 100% editável), com identidade visual própria baseada no
Manual da Marca (jun/2026). Feito com ♡ por **KS Tec**.

## Rodar localmente

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py popular_site        # textos, soluções, fotos, documentos e exemplos
python manage.py createsuperuser
python manage.py runserver
```

- Site: http://localhost:8000 · Painel: http://localhost:8000/painel/
- `popular_site --sem-exemplos` não cria vagas, avisos e notícias de exemplo.
- `popular_site --resetar` apaga o conteúdo editável e recarrega o original (não apaga formulários recebidos).
- Testes: `python manage.py test core`

## O que dá para editar no painel (`/painel/`)

| Menu | Para quê |
|---|---|
| ⚙️ Configurações do site | Nome, razão social, CNPJ, logos, telefone, WhatsApp (botão flutuante), e-mail, endereço, mapa, redes, prazo de resposta, SEO (descrição, palavras-chave, Google Analytics, Search Console) |
| 📝 Textos das seções | Todos os títulos, destaques, textos, listas, **imagens** e botões de cada seção de cada página |
| 📢 Avisos | Cartão em seção, **modal** ou **faixa** no topo — com período, frequência, imagem, anexo e vínculo com vaga |
| 🧾 Cotações recebidas | Pedidos multi-itens com protocolo; status (recebida → análise → proposta → fornecimento), mensagem ao cliente, valor, notas internas, exportação CSV |
| 🚚 Fornecedores | Cadastros recebidos, linhas fornecidas, catálogo anexo, status de homologação, exportação CSV |
| 📦 Soluções | Linhas de fornecimento: ícone, foto, resumo, itens (viram botões “adicionar à cotação”), aplicações, CNAE |
| 🔄 Etapas / ⭐ Diferenciais / 🏢 Segmentos / 📈 Números | Blocos da página inicial e “Sobre” |
| 📄 Documentos | Certidões de habilitação (com validade → selo automático válido/vencendo/vencido), políticas e catálogos |
| 📰 Notícias | Conteúdos com capa, categoria; `## ` vira subtítulo e `- ` vira lista |
| 💼 Vagas / 🪪 Candidaturas | Carreiras e banco de talentos |
| ✉️ Mensagens / 🛡️ Canal de ética | Contato e relatos (anônimos, com protocolo e consulta pública) |

O topo do painel mostra um resumo: cotações a responder, fornecedores novos, mensagens não lidas,
candidaturas, relatos abertos e certidões vencendo.

## Publicar (produção)

1. Copie `.env.example` para `.env` e preencha (`DJANGO_SECRET_KEY` longa, `DJANGO_DEBUG=false`, domínios, `DJANGO_SITE_URL`).
2. `pip install -r requirements.txt && python manage.py migrate && python manage.py collectstatic --noinput`
3. `python manage.py popular_site --sem-exemplos` (se o banco for novo) e `createsuperuser`.
4. Rode `gunicorn opexor.wsgi` atrás do Nginx/Apache com HTTPS. Estáticos via WhiteNoise.
   Com Nginx, sirva `media/` direto e use `DJANGO_SERVE_MEDIA=false`. **Nunca** exponha a pasta `privado/`.
5. Exemplos prontos em `deploy/`: serviço systemd (`opexor.service`) e Nginx (`nginx-opexor.conf`).
6. Cadastre o site no Google Search Console e envie `https://seu-dominio/sitemap.xml`.

## Estrutura

```
opexor/            configurações (settings, urls, wsgi)
core/              models, views, painel (admin), formulários, validador de CNPJ, sitemap, testes
core/seed/         fotos (Unsplash — ver CREDITOS.txt) e cartão CNPJ usados pelo popular_site
templates/         base, páginas (core/), partes reutilizáveis (partials/), painel (admin/)
static/            css/site.css, js/site.js, fontes locais (Sora/Montserrat), logos SVG oficiais, textura
```

Paleta (manual): Azul profundo `#003058`, Azul elétrico `#587abc`, Turquesa `#25b6d1`, Off-white `#f0f2f2`,
Grafite `#808285`. Tipografia: Franie/Gotham quando instaladas; substitutas livres Sora (títulos) e Montserrat (textos).
