# Opexor — status do projeto

> Atualizado em 27/11/2026 · Feito com ♡ por **KS Tec**

## Ponto atual: versão 1.0 concluída ✅

O site está completo e funcional, com todo o conteúdo editável pelo painel administrativo (`/painel/`).
Os 11 testes automáticos (`python manage.py test core`) passam: páginas públicas, SEO, cotação com itens e
protocolo, cadastro de fornecedor com anexo privado, contato com LGPD e anti-spam, candidatura, avisos,
canal de ética e telas do painel. Revisei o visual em desktop e celular, nos temas claro e escuro.

### O que já está pronto

| Área | Situação |
|---|---|
| Identidade visual (manual da marca) | ✅ Logos SVG oficiais extraídos do PDF, paleta, textura institucional e anéis do símbolo |
| Páginas | ✅ Início, Sobre, Soluções (+9 páginas de linha), Setor público, Cotação online, Acompanhar cotação, Seja fornecedor, Carreiras (+vagas), Conteúdos (+artigos), Contato, Canal de ética, Privacidade, 404/500 |
| Painel administrativo | ✅ Jazzmin nas cores da marca, resumo no topo (cotações, fornecedores, mensagens, certidões), exportação CSV, crédito KS Tec no login e no rodapé |
| Publicação | ✅ Exemplos de systemd + Nginx em `deploy/`; capturas do site e do painel em `prints/` (no zip) |
| Imagens | ✅ 18 fotos livres do Unsplash (sem atribuição obrigatória), todas substituíveis pelo painel |
| SEO | ✅ Title/description por página, canonical, Open Graph + imagem 1200×630, JSON-LD (Organization, LocalBusiness, BreadcrumbList, Service, Article, JobPosting), sitemap.xml, robots.txt, campo para Google Analytics e Search Console |
| Segurança e LGPD | ✅ Anexos privados (só a equipe logada baixa), honeypot anti-spam, aceite LGPD, cookies seguros em produção |

### Recursos diferenciados (além do projeto GN Nordeste)

1. **Cotação online com lista**: o visitante adiciona itens em qualquer linha de produto (botão **+**); a lista
   fica guardada no navegador e vai para o formulário de cotação. Gera protocolo `OPX-AAMM-XXXXXX`.
2. **Acompanhamento público da cotação**: linha do tempo de status; os itens só aparecem para quem informa o e-mail.
3. **Validação de CNPJ numérico e alfanumérico** (novo formato de jul/2026), com preenchimento automático da
   razão social, cidade e UF pela BrasilAPI (consulta feita no navegador do visitante).
4. **Área do setor público**: certidões com selo automático de validade, dados cadastrais com botão copiar, CNAEs.
5. **Cadastro de fornecedores** com linhas fornecidas, catálogo anexo e fluxo de homologação.
6. **Tema claro/escuro**, mega-menu de soluções, painel animado do "fluxo" no topo, contadores e busca de itens.

## Pendências — conferir antes de publicar ⚠️

- [ ] **Telefone**: usei `(77) 8101-9708`, que está no cartão CNPJ — parece faltar o 9 do celular. Corrigir no painel.
- [ ] **E-mail**: `contato@opexor.com.br` é provisório (o do cartão CNPJ é da contabilidade). Corrigir no painel.
- [ ] **WhatsApp**: vazio — ao preencher, o botão flutuante aparece.
- [ ] **Certidões**: só o cartão CNPJ tem arquivo. Enviar as demais (com data de validade) em *Documentos*.
- [ ] **Exemplos**: revisar ou apagar vagas, avisos e notícias de exemplo.
- [ ] **Números em destaque**: os valores atuais são verdadeiros (10 CNAEs, 7 linhas, 4 etapas, 100% com protocolo); ajustar quando houver números comerciais.
- [ ] **Senha do painel**: trocar `Opexor@2026` antes de publicar.
- [ ] **Fontes oficiais**: Franie e Gotham são pagas. Com a licença em mãos, os arquivos podem substituir Sora/Montserrat.
- [ ] **Domínio**: ver abaixo.

## Domínio (consulta RDAP — o "whois" do registro.br e da Verisign — em 27/11/2026)

| Domínio | Situação |
|---|---|
| opexor.com.br | **Registrado** em 14/07/2026 (expira 14/07/2028) — titular exibido: "Erich TI". Confirmar se é da Opexor. |
| opexor.com | Registrado (2024) |
| opexor.net | Registrado (2025) |
| opexor.net.br | Disponível |
| opexor.tec.br | Disponível |
| grupoopexor.com.br | Disponível |
| opexoratacado.com.br | Disponível |
| opexorsolucoes.com.br | Disponível |
| opexor.app.br | Disponível |

**Recomendação:** se `opexor.com.br` for da empresa (o registro é posterior ao manual da marca e o titular parece
ser um prestador de TI), use-o. Se não for, a melhor alternativa disponível é **opexor.net.br** (mantém o nome
exato) e, para proteger a marca, registrar também **grupoopexor.com.br**. A disponibilidade só é garantida no
momento do registro em registro.br.

## Estrutura

```
Opexor/
├── manage.py · requirements.txt · .env.example · README.md · LEIA-ME-PRIMEIRO.txt · STATUS-DO-PROJETO.md
├── opexor/                 settings.py (Jazzmin, segurança, SEO), urls.py (sitemap, robots, arquivos privados)
├── core/
│   ├── models.py           ConfiguracaoSite, Secao, Aviso, Solucao, Etapa, Diferencial, Segmento, Numero,
│   │                       Documento, Noticia, Vaga, Cotacao (+ItemCotacao), Fornecedor, Candidatura,
│   │                       MensagemContato, Denuncia
│   ├── admin.py            painel: filtros, edição em lista, CSV, links de anexos privados, selo de validade
│   ├── views.py · forms.py · urls.py · sitemaps.py · context_processors.py
│   ├── validators.py       CNPJ numérico + alfanumérico
│   ├── storage.py          armazenamento privado (fora de /media/)
│   ├── templatetags/       site_tags (destaque, ícones, JSON-LD, breadcrumbs) · painel_tags (resumo)
│   ├── management/commands/popular_site.py   conteúdo inicial completo
│   ├── seed/               fotos (img/ + CREDITOS.txt) e cartão CNPJ (docs/)
│   └── tests.py
├── templates/              base.html · 404/500 · core/ (páginas) · partials/ (blocos) · admin/ (resumo do painel)
└── static/                 css/site.css · css/painel.css · js/site.js · fonts/ · img/ (logos, textura, ícones, og)
```

## Próximos passos sugeridos

1. Corrigir os dados de contato no painel e enviar as certidões.
2. Definir o domínio e publicar (passo a passo no README).
3. Cadastrar o site no Google Search Console e no Google Perfil da Empresa (Vitória da Conquista/BA).
4. Publicar 1 conteúdo por mês em *Notícias* para ganhar posições nas buscas sobre compras públicas.
