# Opexor — site em Django

Site institucional e de vendas B2B da **Opexor Comércio Atacadista LTDA** (CNPJ 63.140.219/0001-06,
Vitória da Conquista/BA): atacado de material de escritório, informática, móveis, máquinas e equipamentos,
representação comercial e consultoria em gestão — para **empresas e órgãos públicos**.

Construído sobre a mesma lógica do site Nordserv (Django 5.2 + painel Jazzmin + WhiteNoise, tudo editável pelo
painel, SEO completo), com **design próprio** a partir do **Manual da Marca Opexor**:

- Cores: azul profundo `#003058`, azul elétrico `#587abc`, turquesa `#25b6d1`, off-white `#f0f2f2`, grafite `#808285`.
- Tipografia: **Franie** (títulos) e **Gotham** (textos) — como são fontes pagas, o site usa as equivalentes livres
  **Outfit** e **Montserrat** (hospedadas localmente). Se a empresa tiver licença web das originais, basta adicionar os
  arquivos `.woff2` em `static/fonts/` e declará-los no topo de `static/css/site.css`: o CSS já tenta usar
  “Franie” e “Gotham” primeiro.
- Logo vetorial extraída do PDF oficial (sem redesenho): `logo.svg` (positiva), `logo-negativa.svg`, `logo-branca.svg`,
  `logo-preta.svg`, `simbolo.svg`, `simbolo-branco.svg`.
- Textura institucional derivada do símbolo, aplicada em baixa intensidade (`textura.svg` / `textura-azul.svg`).
- Elementos de interface baseados nos anéis e na seta do símbolo (“alvo”, órbitas e fluxo).

## Rodar localmente

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py popular_site        # textos, linhas, catálogo inicial, FAQ e exemplos
python manage.py createsuperuser
python manage.py runserver
```

Site: http://localhost:8000 · Painel: http://localhost:8000/painel/ · Testes: `python manage.py test core`

`popular_site --sem-exemplos` não cria licitações, demandas, avisos e conteúdos de exemplo;
`popular_site --resetar` apaga o conteúdo editável e recarrega.

## Como a lógica do Nordserv foi adaptada

| Nordserv (saúde) | Opexor (atacado B2B) |
|---|---|
| Soluções + especialidades | **Linhas de fornecimento** (das atividades do CNPJ) + **catálogo de produtos** com busca |
| Pedido de proposta em 3 passos | **Pedido de cotação em 3 passos**, com **lista de itens** montada no catálogo (sem preços) |
| — | **Protocolo** por cotação e página **Acompanhar cotação** (status + mensagem da empresa) |
| Eventos e feiras + inscrição | **Compras públicas**: sessões com contagem regressiva e “Adicionar à agenda”, **atas abertas a adesão** com pedido de adesão (carona) |
| Documentos | Documentos com **validade**: certidões vencidas saem do site e aparecem como alerta no painel |
| Oportunidades + cadastro de médicos (CRM) | **Demandas para fornecedores** + cadastro de fornecedor (CNPJ validado, catálogo anexo) |
| Conteúdos, FAQ, avisos (seção/faixa/modal), canal de ética, LGPD | Mantidos e adaptados |

## Páginas

| URL | Conteúdo |
|---|---|
| `/` | Herói com busca no catálogo e painel animado do fluxo (cotação → contrato → fornecedor → entrega), 3 caminhos, linhas, como funciona, destaques do catálogo, compras públicas, diferenciais, fornecedores, FAQ, conteúdos |
| `/solucoes/` e `/solucoes/<slug>/` | Linhas de fornecimento e serviços (landing pages para o Google) + atividades registradas (CNAE) |
| `/catalogo/` e `/catalogo/<slug>/` | Catálogo com busca (inclui palavras-chave/sinônimos), filtro por linha e “Adicionar à cotação” sem recarregar a página |
| `/cotacao/` | Assistente em 3 passos: itens (lista editável + itens livres) → empresa/órgão (CNPJ, modalidade, prazo) → contato |
| `/cotacao/acompanhar/` | Consulta por protocolo + e-mail, com linha do tempo |
| `/compras-publicas/` e `/<slug>/` | Atalhos (pesquisa de preços, adesão, certidões, dispensa), sessões, atas, certidões, histórico |
| `/fornecedores/` e `/<slug>/` | Demandas abertas com filtro por linha e cadastro de fornecedor |
| `/a-opexor/`, `/conteudos/`, `/contato/`, `/canal-de-etica/`, `/privacidade/` | Institucional |

## Painel (`/painel/`)

- **Visão geral** própria: cotações novas, em análise e aprovadas no mês, fornecedores novos, pedidos de adesão,
  mensagens não lidas; **alertas** de certidões vencidas/vencendo e de sessões nos próximos 10 dias; últimas cotações;
  **itens mais cotados**.
- **Cotações**: itens do pedido na mesma tela, status, valor da proposta, mensagem ao cliente (aparece no
  acompanhamento), exportação CSV das cotações e **dos itens**.
- Catálogo (linhas e produtos, com contagem de vezes cotado), compras públicas (com pedidos de adesão na mesma tela),
  demandas, cadastros de fornecedores, documentos/certidões com situação de validade, conteúdos, FAQ, galeria,
  avisos, mensagens, canal de ética e **Configurações** (dados da empresa, contatos, catálogo ligado/desligado,
  comportamento de compras públicas sem sessões, prazo de alerta das certidões).

## Antes de publicar (checklist)

- **Contatos**: o e-mail e o telefone que constam no comprovante do CNPJ são do escritório de contabilidade, por isso
  o site começa **sem telefone e sem e-mail**. Preencha em Painel → Configurações (e-mail, WhatsApp, telefone,
  e-mail para órgãos públicos, e-mail que recebe formulários).
- Apague os **exemplos** (licitações “EXEMPLO …”, demandas, avisos e conteúdos) ou rode `popular_site --sem-exemplos`
  num banco novo.
- O **catálogo inicial** é genérico e sem marcas, baseado nas atividades do CNPJ: revise itens, especificações e fotos.
- Envie as **certidões** em Documentos (categoria “Habilitação / certidões”) com a data de validade.
- Confira inscrição estadual, endereço e o texto da política de privacidade.
- Domínio: verifique no Registro.br a disponibilidade de `opexor.com.br` (ou variações como `opexorbrasil.com.br`)
  e ajuste `.env` e `.env.example`.

## Publicar (produção)

1. Copie `.env.example` para `.env` e preencha (`DJANGO_SECRET_KEY` longa, `DJANGO_DEBUG=false`, domínios, `DJANGO_SITE_URL`).
2. `pip install -r requirements.txt && python manage.py migrate && python manage.py collectstatic --noinput`
3. Rode `gunicorn opexor.wsgi` atrás do Nginx/Apache com HTTPS. Estáticos via WhiteNoise; para `/media/` use o
   Nginx e `DJANGO_SERVE_MEDIA=false`.
4. Para receber formulários por e-mail, configure o SMTP no `.env` e o “e-mail que recebe formulários” no painel.
5. Cadastre o domínio no Google Search Console (código no painel), envie o `sitemap.xml` e crie o Perfil da Empresa
   no Google com o mesmo endereço.

## Estrutura

```
opexor/       configurações do projeto
core/         models, views, painel (admin + visão geral), formulários, lista de cotação, validador de CNPJ,
              sitemap, tags de SEO (schema.org), popular_site, testes
templates/    base, páginas, partes reutilizáveis e painel (admin/index.html, admin/_resumo.html)
static/       CSS, JS (sem dependências), fontes (Outfit/Montserrat, licença OFL), logos e textura
```
