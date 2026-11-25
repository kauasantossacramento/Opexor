"""Popula o banco com o conteúdo inicial do site da Opexor.

    python manage.py popular_site               # conteúdo + exemplos (licitações, demandas, avisos, conteúdos)
    python manage.py popular_site --sem-exemplos
    python manage.py popular_site --resetar     # apaga o conteúdo editável antes

Só cria o que ainda não existe, então pode rodar de novo sem duplicar.
"""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from core import models as m

SECOES = [
    # chave, página, nome, campos
    ("home_hero", "home", "Banner principal", dict(
        sobretitulo="Atacado B2B · Compras públicas",
        titulo="Compras, contratos e fornecedores em um único fluxo.",
        destaque="um único fluxo.",
        texto="A Opexor fornece no atacado para empresas e órgãos públicos — material de escritório, informática, "
              "móveis, máquinas e equipamentos — e organiza todo o caminho da compra: da cotação ao contrato, "
              "do fornecedor à entrega.",
        itens="Cotação online\nPesquisa de preços para licitações\nAtas de registro de preços",
        botao_texto="Pedir cotação", botao_link="/cotacao/")),
    ("home_caminhos", "home", "Três caminhos (abaixo do banner)", dict(
        itens="Sou empresa | Envie sua lista de itens e receba preço, prazo e condições.\n"
              "Sou órgão público | Pesquisa de preços, dispensa e adesão a atas.\n"
              "Sou fornecedor | Fabricantes, distribuidores e representantes: cadastre sua empresa.")),
    ("home_linhas", "home", "Linhas de fornecimento", dict(
        sobretitulo="Soluções",
        titulo="Tudo o que a operação consome, com um só fornecedor.",
        destaque="um só fornecedor.",
        subtitulo="Linhas de fornecimento registradas no nosso CNPJ, do escritório à manutenção.")),
    ("home_fluxo", "home", "Como funciona (fluxo)", dict(
        sobretitulo="Como funciona",
        titulo="Do pedido à entrega, sem ruído.",
        destaque="sem ruído.",
        subtitulo="Um processo simples, rastreável e com um responsável em cada etapa.",
        itens="Cotação | Você envia os itens pelo catálogo, por lista livre ou por planilha.\n"
              "Proposta | Respondemos com preço, prazo, condições e alternativas equivalentes.\n"
              "Contrato | Pedido avulso, fornecimento contínuo ou ata de registro de preços.\n"
              "Entrega | Acompanhamos o pedido com os fornecedores até a entrega no seu endereço.",
        botao_texto="Começar uma cotação", botao_link="/cotacao/")),
    ("home_catalogo", "home", "Catálogo em destaque", dict(
        sobretitulo="Catálogo",
        titulo="Monte sua lista e peça cotação.",
        destaque="peça cotação.",
        subtitulo="Adicione itens com as quantidades e envie tudo em um único pedido.")),
    ("home_publico", "home", "Compras públicas", dict(
        sobretitulo="Compras públicas",
        titulo="Pronta para fornecer ao setor público.",
        destaque="setor público.",
        texto="Participamos de pregões e dispensas, mantemos as certidões de habilitação em dia e atendemos "
              "pedidos de pesquisa de preços para a instrução de processos.\n\n"
              "Quando há ata de registro de preços vigente, órgãos não participantes podem solicitar adesão "
              "diretamente por aqui.",
        botao_texto="Ver compras públicas")),
    ("home_valores", "home", "Diferenciais", dict(
        sobretitulo="Por que a Opexor",
        titulo="Gestão de compras com método.",
        destaque="com método.",
        texto="Unimos atacado, representação comercial e consultoria em gestão para simplificar compras em escala.",
        itens="Um único fornecedor | Diversas linhas em um só pedido, uma só negociação e um só faturamento.\n"
              "Pronto para licitações | Documentação organizada, propostas formais e atas de registro de preços.\n"
              "Rede de fornecedores | Fabricantes e distribuidores parceiros para preço e disponibilidade.\n"
              "Acompanhamento | Protocolo para cada cotação e um responsável do início ao fim.")),
    ("home_fornecedores", "home", "Faixa de fornecedores", dict(
        sobretitulo="Fornecedores",
        titulo="Fabrica, distribui ou representa?",
        destaque="representa?",
        texto="Conectamos fabricantes, distribuidores e representantes a empresas e órgãos públicos. "
              "Cadastre sua empresa e acompanhe as demandas abertas.",
        botao_texto="Quero ser fornecedor")),
    ("home_faq", "home", "Perguntas frequentes", dict(
        sobretitulo="Dúvidas", titulo="Perguntas frequentes", destaque="frequentes")),
    ("cta_final", "home", "Chamada final (todas as páginas)", dict(
        titulo="Tem uma lista de compras para cotar?", destaque="cotar?",
        subtitulo="Envie os itens e as quantidades. A Opexor responde com uma proposta clara, com preço, prazo e "
                  "condições.",
        botao_texto="Pedir cotação", botao_link="/cotacao/")),

    ("sobre_hero", "sobre", "Topo da página", dict(
        sobretitulo="A Opexor", titulo="Uma plataforma para comprar melhor.", destaque="comprar melhor.",
        subtitulo="Atacado, representação comercial e consultoria em gestão conectados em um único fluxo, "
                  "a partir de Vitória da Conquista, na Bahia.")),
    ("sobre_historia", "sobre", "Quem somos", dict(
        sobretitulo="Quem somos", titulo="Simplificar operações em escala.", destaque="em escala.",
        texto="A Opexor é uma empresa de comércio atacadista sediada em Vitória da Conquista (BA). Fornecemos "
              "material de escritório e papelaria, equipamentos e suprimentos de informática, móveis, máquinas, "
              "equipamentos e mercadorias em geral para empresas e órgãos públicos.\n\n"
              "Mais do que vender itens, organizamos o caminho da compra: cotação, contrato, relação com "
              "fornecedores e acompanhamento da entrega — com a consultoria em gestão de compras como apoio "
              "para quem quer reduzir custos e ganhar previsibilidade.")),
    ("sobre_conceito", "sobre", "Conceito da marca", dict(
        sobretitulo="Conceito da marca",
        texto="Uma plataforma integrada que conecta compras, contratos, fornecedores e operações em um único "
              "fluxo de gestão.",
        itens="Compras\nContratos\nFornecedores\nOperações")),
    ("sobre_valores", "sobre", "Valores", dict(
        sobretitulo="Como trabalhamos", titulo="Tecnologia, eficiência e confiança.", destaque="confiança.",
        itens="Clareza | Propostas objetivas, com preço, prazo e condições sem letras miúdas.\n"
              "Eficiência | Processos enxutos, do pedido à entrega, para quem compra em volume.\n"
              "Integridade | Conformidade em compras públicas e canal de ética aberto a todos.\n"
              "Parceria | Relação de longo prazo com clientes e fornecedores.\n"
              "Previsibilidade | Contratos de fornecimento e atas para planejar a reposição.\n"
              "Evolução contínua | Melhoria constante de processos, sortimento e atendimento.")),
    ("sobre_dados", "sobre", "Dados da empresa", dict(
        sobretitulo="Dados da empresa", titulo="Transparência para quem compra.", destaque="quem compra.",
        texto="Empresa ativa, com atividades de atacado, representação comercial e consultoria em gestão "
              "registradas no CNPJ.")),

    ("sol_hero", "solucoes", "Topo da página", dict(
        sobretitulo="Soluções", titulo="Linhas de fornecimento e serviços.", destaque="e serviços.",
        subtitulo="Escolha uma linha para ver o que fornecemos e pedir cotação.")),
    ("sol_cnae", "solucoes", "Atividades registradas (CNAE)", dict(
        sobretitulo="Atividades registradas", titulo="O que está no nosso CNPJ.", destaque="CNPJ.",
        texto="Para compras públicas, a compatibilidade entre o objeto e as atividades do fornecedor é "
              "verificada na habilitação. Estas são as atividades econômicas registradas da Opexor.",
        itens="46.93-1-00 | Comércio atacadista de mercadorias em geral (principal)\n"
              "46.47-8-01 | Comércio atacadista de artigos de escritório e de papelaria\n"
              "46.51-6-01 | Comércio atacadista de equipamentos de informática\n"
              "46.51-6-02 | Comércio atacadista de suprimentos para informática\n"
              "46.49-4-04 | Comércio atacadista de móveis e artigos de colchoaria\n"
              "46.69-9-99 | Comércio atacadista de outras máquinas e equipamentos; partes e peças\n"
              "46.49-4-99 | Comércio atacadista de outros equipamentos e artigos de uso pessoal e doméstico\n"
              "46.47-8-02 | Comércio atacadista de livros, jornais e outras publicações\n"
              "46.19-2-00 | Representantes comerciais e agentes do comércio de mercadorias em geral\n"
              "70.20-4-00 | Consultoria em gestão empresarial")),
    ("cat_hero", "catalogo", "Topo do catálogo", dict(
        sobretitulo="Catálogo", titulo="Encontre, adicione, cote.", destaque="cote.",
        subtitulo="Os preços variam com volume e prazo: monte sua lista e receba a cotação.")),
    ("cot_hero", "cotacao", "Topo da página de cotação", dict(
        sobretitulo="Cotação", titulo="Peça sua cotação em 3 passos.", destaque="3 passos.",
        subtitulo="Itens do catálogo, lista livre ou pesquisa de preços para licitação — tudo no mesmo pedido.")),
    ("cot_lado", "cotacao", "Lateral: o que acontece depois", dict(
        sobretitulo="Depois do envio", titulo="O que acontece agora",
        itens="Protocolo | Você recebe um número para acompanhar o pedido pelo site.\n"
              "Análise | Conferimos itens, quantidades e alternativas equivalentes.\n"
              "Proposta | Enviamos preço, prazo e condições pelo e-mail informado.")),
    ("pub_hero", "publico", "Topo da página", dict(
        sobretitulo="Compras públicas", titulo="Fornecimento para o setor público.", destaque="setor público.",
        subtitulo="Sessões, atas de registro de preços abertas a adesão, certidões e pesquisa de preços.")),
    ("pub_habilitacao", "publico", "Habilitação", dict(
        sobretitulo="Habilitação", titulo="Documentos sempre em dia.", destaque="em dia.",
        texto="Disponibilizamos aqui as certidões de regularidade para consulta dos setores de compras. "
              "Certidões vencidas saem do ar automaticamente.")),
    ("forn_hero", "fornecedores", "Topo da página", dict(
        sobretitulo="Fornecedores", titulo="Vamos crescer juntos.", destaque="juntos.",
        subtitulo="Fabricantes, distribuidores, importadores e representantes: conheça as demandas abertas e "
                  "cadastre sua empresa.")),
    ("forn_beneficios", "fornecedores", "Por que fornecer", dict(
        sobretitulo="Por que fornecer para a Opexor", titulo="Mais canais para o seu produto.", destaque="seu produto.",
        itens="Empresas e governo | Acesso a compradores privados e a processos de compras públicas.\n"
              "Demanda organizada | Pedidos consolidados, com especificação clara e previsão de volume.\n"
              "Relação direta | Um time de compras dedicado e condições negociadas com transparência.")),
    ("forn_form", "fornecedores", "Formulário de cadastro", dict(
        sobretitulo="Como avaliamos", titulo="Cadastro de fornecedor", destaque="fornecedor",
        texto="Preencha os dados da empresa. Catálogo e tabela de preços ajudam na análise.",
        itens="Cadastro | Dados da empresa, linhas atendidas e catálogo.\n"
              "Análise | Regularidade, condições comerciais e logística.\n"
              "Homologação | Sua empresa passa a receber nossas demandas.")),
    ("ct_hero", "conteudos", "Topo da página", dict(
        sobretitulo="Conteúdos", titulo="Compras mais inteligentes.", destaque="inteligentes.",
        subtitulo="Gestão de compras, compras públicas, produtos e novidades da Opexor.")),
    ("contato_hero", "contato", "Topo da página", dict(
        sobretitulo="Contato", titulo="Fale com a Opexor.", destaque="Opexor.",
        subtitulo="Atendimento a empresas, órgãos públicos e fornecedores.")),
    ("etica_hero", "etica", "Topo da página", dict(
        sobretitulo="Canal de ética", titulo="Integridade em cada compra.", destaque="cada compra.",
        subtitulo="Relate condutas irregulares de forma identificada ou anônima. Você acompanha pelo protocolo.")),
    ("etica_info", "etica", "Como funciona", dict(
        sobretitulo="Como funciona", titulo="Sigilo e retorno.", destaque="retorno.",
        texto="Os relatos são recebidos por uma área independente e tratados com confidencialidade.",
        itens="Relato anônimo ou identificado\nProtocolo para acompanhar\nProibição de retaliação")),
    ("priv_hero", "privacidade", "Topo da página", dict(
        sobretitulo="Privacidade", titulo="Política de privacidade (LGPD)", destaque="(LGPD)")),
    ("priv_texto", "privacidade", "Texto da política", dict(
        texto="Esta política explica como a Opexor Comércio Atacadista LTDA trata os dados pessoais recebidos "
              "por este site, nos termos da Lei nº 13.709/2018 (LGPD).\n\n"
              "Quais dados coletamos. Somente os dados informados nos formulários (pedido de cotação, pedido de "
              "adesão a ata, cadastro de fornecedor, contato e canal de ética): nome, cargo, e-mail, telefone, "
              "empresa ou órgão, CNPJ e o conteúdo da mensagem. O canal de ética aceita relatos anônimos.\n\n"
              "Para que usamos. Para responder à sua solicitação, elaborar propostas, cadastrar fornecedores e "
              "cumprir obrigações legais. Não vendemos nem compartilhamos dados para fins de marketing de terceiros.\n\n"
              "Cookies. Usamos apenas cookies essenciais ao funcionamento do site, como a sessão que guarda a sua "
              "lista de cotação e a proteção dos formulários.\n\n"
              "Por quanto tempo. Pelo período necessário ao atendimento e ao cumprimento de obrigações legais.\n\n"
              "Seus direitos. Você pode solicitar acesso, correção ou exclusão dos seus dados pelo e-mail de "
              "contato informado neste site.")),
]

LINHAS = [
    # título, tipo, ícone, cnae, resumo, descrição, entregas, público
    ("Material de escritório e papelaria", "produto", "papel", "46.47-8-01",
     "Papel, arquivo, escrita e consumo administrativo para a rotina de empresas e órgãos.",
     "Abastecemos almoxarifados com os itens de consumo que mantêm a rotina administrativa funcionando — "
     "do papel A4 às pastas de arquivo.\n\nAtendemos pedidos avulsos, reposição programada e contratos de "
     "fornecimento contínuo.",
     "Papel sulfite e formulários\nArquivo e organização\nEscrita e corretivos\nEnvelopes e etiquetas\n"
     "Materiais de expediente", "Empresas\nPrefeituras e secretarias\nEscolas\nEscritórios"),
    ("Equipamentos de informática", "produto", "computador", "46.51-6-01",
     "Computadores, notebooks, monitores, periféricos e rede para equipar equipes.",
     "Equipamos estações de trabalho e ambientes corporativos com computadores, notebooks, monitores, "
     "impressoras e periféricos, de acordo com a especificação técnica do cliente ou do edital.",
     "Desktops e notebooks\nMonitores\nImpressoras e multifuncionais\nPeriféricos\nRede e conectividade",
     "Empresas\nÓrgãos públicos\nInstituições de ensino"),
    ("Suprimentos de informática", "produto", "toner", "46.51-6-02",
     "Toners, cartuchos, mídias e acessórios para manter as impressoras rodando.",
     "Suprimentos compatíveis e originais para impressão, além de cabos, mídias e acessórios de reposição.",
     "Toners e cartuchos\nCilindros e kits\nCabos e adaptadores\nMídias e armazenamento",
     "Empresas\nÓrgãos públicos\nGráficas rápidas"),
    ("Móveis corporativos", "produto", "cadeira", "46.49-4-04",
     "Cadeiras, mesas, armários e estações de trabalho para escritórios e repartições.",
     "Mobiliário corporativo e escolar para novos ambientes ou renovação, com atenção à ergonomia e à "
     "padronização exigida em processos de compra.",
     "Cadeiras operacionais e de diretor\nMesas e estações de trabalho\nArmários e arquivos de aço\n"
     "Mobiliário escolar\nColchões e colchonetes", "Escritórios\nRepartições públicas\nEscolas"),
    ("Máquinas e equipamentos", "produto", "maquina", "46.69-9-99",
     "Máquinas, equipamentos, partes e peças para operação e manutenção.",
     "Fornecemos máquinas e equipamentos para operação e manutenção, além de partes e peças de reposição.",
     "Ferramentas e equipamentos\nPartes e peças\nEquipamentos para manutenção predial",
     "Indústrias\nPrefeituras\nSetor de manutenção"),
    ("Utilidades e mercadorias em geral", "produto", "caixa", "46.93-1-00",
     "Copa, limpeza, utilidades e itens de uso geral em um só pedido.",
     "Itens de uso pessoal e doméstico e mercadorias em geral para copa, limpeza e manutenção de ambientes.",
     "Copa e cozinha\nLimpeza e descartáveis\nUtilidades domésticas\nEletroportáteis",
     "Empresas\nÓrgãos públicos\nCondomínios"),
    ("Livros e publicações", "produto", "livro", "46.47-8-02",
     "Livros, publicações técnicas e material didático no atacado.",
     "Fornecimento de livros e publicações para bibliotecas, programas educacionais e capacitação.",
     "Livros didáticos e paradidáticos\nPublicações técnicas\nMaterial para bibliotecas",
     "Escolas e secretarias de educação\nBibliotecas\nEmpresas"),
    ("Consultoria em gestão de compras", "servico", "grafico", "70.20-4-00",
     "Diagnóstico, padronização e redução de custos em compras e suprimentos.",
     "Apoiamos empresas na organização da área de compras: mapeamento de gastos, padronização de itens, "
     "política de estoque e relacionamento com fornecedores.\n\nO objetivo é previsibilidade e economia "
     "com processos simples.",
     "Diagnóstico de gastos e fornecedores\nPadronização de itens e especificações\n"
     "Política de reposição e estoque\nIndicadores de compras", "Empresas em crescimento\nRedes e filiais"),
    ("Representação comercial", "servico", "aperto", "46.19-2-00",
     "Representação de fabricantes e distribuidores junto a empresas e governo.",
     "Representamos fabricantes e distribuidores, levando seus produtos a compradores corporativos e a "
     "processos de compras públicas na região.",
     "Prospecção de compradores\nParticipação em processos de compra\nPós-venda e relacionamento",
     "Fabricantes\nDistribuidores\nImportadores"),
]

PRODUTOS = {
    "Material de escritório e papelaria": [
        ("Papel sulfite A4 75 g/m² (resma com 500 folhas)", "resma", True, "papel a4 sulfite chamex resma",
         "Papel branco para impressão e cópia, formato A4 (210 × 297 mm).",
         "Gramatura | 75 g/m²\nFormato | A4 (210 × 297 mm)\nFolhas por resma | 500\nCor | Branca"),
        ("Caneta esferográfica azul (caixa com 50)", "cx", False, "caneta bic esferografica",
         "Caneta esferográfica de ponta média para uso diário no escritório.",
         "Ponta | 1,0 mm\nCor da tinta | Azul\nQuantidade | 50 unidades"),
        ("Pasta suspensa marmorizada", "cx", False, "pasta suspensa arquivo",
         "Pasta suspensa com haste metálica, visor e etiqueta para arquivos.",
         "Material | Cartão marmorizado\nAcompanha | Visor e etiqueta\nQuantidade | 50 unidades"),
        ("Caixa arquivo morto em polionda", "un", False, "caixa arquivo morto",
         "Caixa para arquivo permanente, resistente à umidade.", "Material | Polionda\nCor | Azul"),
        ("Grampeador de mesa 26/6", "un", False, "grampeador", "Grampeador metálico para até 25 folhas.",
         "Grampo | 26/6\nCapacidade | 25 folhas"),
        ("Envelope pardo ofício (caixa com 250)", "cx", False, "envelope kraft",
         "Envelope kraft para correspondência e arquivo.", "Formato | 229 × 324 mm\nQuantidade | 250 unidades"),
    ],
    "Equipamentos de informática": [
        ("Notebook corporativo 15,6\" Intel Core i5", "un", True, "notebook laptop computador portatil",
         "Notebook para uso corporativo com SSD e Windows.",
         "Processador | Intel Core i5 (ou equivalente)\nMemória | 16 GB\nArmazenamento | SSD 512 GB\n"
         "Tela | 15,6\" Full HD"),
        ("Computador desktop corporativo", "un", True, "desktop cpu computador",
         "Desktop compacto para estações de trabalho administrativas.",
         "Processador | Intel Core i5 (ou equivalente)\nMemória | 8 GB\nArmazenamento | SSD 256 GB"),
        ("Monitor LED 24\" Full HD", "un", False, "monitor tela", "Monitor com entrada HDMI e ajuste de inclinação.",
         "Tamanho | 24\"\nResolução | 1920 × 1080\nEntradas | HDMI e VGA"),
        ("Impressora multifuncional laser monocromática", "un", True, "impressora multifuncional laser",
         "Imprime, copia e digitaliza, com conexão de rede.", "Tecnologia | Laser\nFunções | Impressão, cópia e "
         "digitalização\nConexão | USB e rede"),
        ("Kit teclado e mouse USB", "kit", False, "teclado mouse", "Kit com teclado ABNT2 e mouse óptico.",
         "Padrão | ABNT2\nConexão | USB"),
        ("Nobreak 1200 VA", "un", False, "nobreak ups", "Proteção contra quedas de energia para estações de trabalho.",
         "Potência | 1200 VA\nTomadas | 6"),
    ],
    "Suprimentos de informática": [
        ("Toner compatível para impressoras laser", "un", True, "toner cartucho laser",
         "Toner compatível com rendimento equivalente ao original.", "Cor | Preto\nCompatibilidade | Sob consulta"),
        ("Cartucho de tinta preto", "un", False, "cartucho tinta jato",
         "Cartucho para impressoras jato de tinta.", "Cor | Preto"),
        ("Pen drive 64 GB", "un", False, "pendrive armazenamento", "Armazenamento portátil USB.",
         "Capacidade | 64 GB\nInterface | USB 3.0"),
        ("Cabo HDMI 2 metros", "un", False, "cabo hdmi", "Cabo para monitores e projetores.", "Comprimento | 2 m"),
    ],
    "Móveis corporativos": [
        ("Cadeira giratória com braços", "un", True, "cadeira escritorio giratoria",
         "Cadeira operacional com regulagem de altura e apoio para braços.",
         "Regulagem | Altura a gás\nBraços | Reguláveis\nBase | Giratória com rodízios"),
        ("Mesa de escritório 120 × 60 cm", "un", False, "mesa escrivaninha",
         "Mesa reta com tampo em MDP e estrutura metálica.", "Dimensões | 120 × 60 × 74 cm"),
        ("Armário de aço com 2 portas", "un", False, "armario aco", "Armário com prateleiras reguláveis e chave.",
         "Material | Aço\nPrateleiras | 4 reguláveis"),
        ("Conjunto escolar (mesa e cadeira)", "un", False, "carteira escolar mobiliario escolar",
         "Conjunto individual para salas de aula.", "Padrão | Conforme especificação do edital"),
    ],
    "Máquinas e equipamentos": [
        ("Furadeira de impacto 650 W", "un", False, "furadeira ferramenta", "Ferramenta para manutenção predial.",
         "Potência | 650 W"),
        ("Lavadora de alta pressão", "un", False, "lavadora", "Equipamento para limpeza de áreas externas.",
         "Uso | Profissional"),
        ("Roçadeira a gasolina", "un", False, "roçadeira", "Equipamento para manutenção de áreas verdes.",
         "Motor | 2 tempos"),
    ],
    "Utilidades e mercadorias em geral": [
        ("Copo descartável 200 ml (caixa)", "cx", False, "copo descartavel", "Copos descartáveis para copa.",
         "Capacidade | 200 ml"),
        ("Papel toalha interfolhado (fardo)", "pct", False, "papel toalha", "Papel toalha para dispensers.",
         "Folhas | 1.000 por fardo"),
        ("Café torrado e moído 500 g", "pct", False, "cafe", "Café para copa corporativa.", "Peso | 500 g"),
        ("Garrafa térmica 1 litro", "un", False, "garrafa termica", "Garrafa térmica de pressão.",
         "Capacidade | 1 L"),
    ],
}

PERGUNTAS = [
    ("clientes", "Vocês têm preço publicado no site?",
     "Não. O preço depende de volume, prazo e local de entrega. Monte a lista no catálogo ou descreva os itens e "
     "enviamos uma cotação."),
    ("clientes", "Posso pedir itens que não estão no catálogo?",
     "Sim. O catálogo mostra parte do que fornecemos. No pedido de cotação há um campo para descrever outros itens "
     "e quantidades."),
    ("clientes", "Como acompanho a minha cotação?",
     "Ao enviar, você recebe um protocolo. Na página “Acompanhar cotação”, informe o protocolo e o e-mail usado no "
     "pedido para ver a situação."),
    ("clientes", "Vocês fazem fornecimento contínuo?",
     "Sim. Além de pedidos avulsos, podemos firmar contratos de fornecimento com reposição programada."),
    ("clientes", "Atendem fora de Vitória da Conquista?",
     "Sim. Informe a cidade de entrega no pedido de cotação para considerarmos frete e prazo."),
    ("publico", "Vocês fornecem pesquisa de preços para processos?",
     "Sim. No pedido de cotação, escolha “Pesquisa de preços para licitação”. Enviamos proposta formal com dados "
     "da empresa, validade e especificações."),
    ("publico", "Como solicitar adesão a uma ata da Opexor?",
     "Na página de compras públicas, abra a ata vigente e preencha o pedido de adesão. Enviamos a anuência do "
     "fornecedor; a adesão também depende da autorização do órgão gerenciador."),
    ("publico", "Onde encontro as certidões da empresa?",
     "Na página de compras públicas, na seção de habilitação. Se precisar de outro documento, fale com a gente."),
    ("fornecedores", "Que tipo de fornecedor vocês procuram?",
     "Fabricantes, distribuidores, importadores e representantes das linhas que atendemos, com regularidade fiscal "
     "e capacidade de entrega."),
    ("fornecedores", "Quanto tempo leva a análise do cadastro?",
     "Depende da demanda e da documentação enviada. Entramos em contato pelo e-mail informado no cadastro."),
]


def exemplos(cmd):
    agora = timezone.localtime().replace(hour=9, minute=0, second=0, microsecond=0)
    hoje = timezone.localdate()
    linhas = {x.titulo: x for x in m.Linha.objects.all()}

    lics = [
        dict(titulo="Material de expediente para secretarias", orgao="Órgão público de exemplo",
             modalidade="pregao-eletronico", numero="EXEMPLO 012/2026", cidade="Vitória da Conquista",
             portal="Portal de compras do órgão",
             resumo="Registro de preços para aquisição de material de expediente.",
             objeto="Exemplo de processo publicado pelo painel. Edite ou apague em Compras públicas.",
             inicio=agora + timedelta(days=9), situacao="prevista",
             _linhas=["Material de escritório e papelaria"]),
        dict(titulo="Equipamentos de informática para escolas", orgao="Órgão público de exemplo",
             modalidade="dispensa", numero="EXEMPLO 034/2026", cidade="Vitória da Conquista",
             portal="Dispensa eletrônica", resumo="Aquisição de computadores e monitores para laboratórios.",
             inicio=agora + timedelta(days=21), situacao="prevista", _linhas=["Equipamentos de informática"]),
        dict(titulo="Mobiliário para unidades administrativas", orgao="Órgão público de exemplo",
             modalidade="pregao-eletronico", numero="EXEMPLO 007/2026", cidade="Vitória da Conquista",
             resumo="Ata de registro de preços de cadeiras, mesas e armários.",
             objeto="Exemplo de ata homologada com adesão permitida. Edite ou apague pelo painel.",
             inicio=agora - timedelta(days=60), situacao="homologada", aceita_adesao=True,
             vigencia_ata=hoje + timedelta(days=240), _linhas=["Móveis corporativos"]),
        dict(titulo="Suprimentos de impressão", orgao="Órgão público de exemplo", modalidade="cotacao",
             numero="EXEMPLO 101/2026", cidade="Vitória da Conquista", resumo="Pesquisa de preços de toners.",
             inicio=agora - timedelta(days=30), situacao="encerrada", destaque=False,
             _linhas=["Suprimentos de informática"]),
    ]
    for d in lics:
        nomes = d.pop("_linhas")
        lic, criado = m.Licitacao.objects.get_or_create(numero=d["numero"], defaults=d)
        if criado:
            lic.linhas.set([linhas[n] for n in nomes if n in linhas])

    demandas = [
        dict(titulo="Fabricante de papel A4 para fornecimento recorrente", linha=linhas.get(
            "Material de escritório e papelaria"), tipo="recorrente", abrangencia="Bahia", volume="Volume mensal sob consulta",
             resumo="Buscamos fabricantes ou distribuidores de papel A4 75 g/m² com entrega na Bahia.",
             requisitos="Regularidade fiscal\nCapacidade de entrega mensal\nLaudo de gramatura"),
        dict(titulo="Distribuidor de toners compatíveis", linha=linhas.get("Suprimentos de informática"),
             tipo="licitacao", abrangencia="Sudoeste da Bahia",
             resumo="Toners compatíveis para atender processos de compras públicas.",
             requisitos="Garantia de rendimento\nNota fiscal e certificado de garantia"),
        dict(titulo="Indústria de mobiliário escolar", linha=linhas.get("Móveis corporativos"),
             tipo="representacao", abrangencia="Bahia e Nordeste",
             resumo="Representação de fabricante de mobiliário escolar junto a secretarias de educação.",
             requisitos="Certificação de conformidade do mobiliário\nCapacidade de produção em lote"),
    ]
    for d in demandas:
        m.Demanda.objects.get_or_create(titulo=d["titulo"], defaults=d)

    conteudos = [
        ("Como organizar a reposição do almoxarifado", "compras",
         "Cinco cuidados para nunca faltar item de consumo — nem sobrar estoque parado.",
         "Um almoxarifado bem abastecido não é o que tem mais itens, e sim o que tem os itens certos.\n\n"
         "1. Conheça o consumo real. Registre as saídas por item e por setor durante alguns meses.\n\n"
         "2. Padronize. Menos variações do mesmo item facilitam a compra e a negociação.\n\n"
         "3. Defina ponto de pedido. Para cada item, a quantidade que dispara a reposição.\n\n"
         "4. Prefira contratos para itens recorrentes. Preço e prazo previsíveis reduzem urgências.\n\n"
         "5. Acompanhe indicadores. Rupturas, giro e custo por setor mostram onde ajustar."),
        ("Pesquisa de preços: o que o setor de compras precisa receber", "publico",
         "O que uma proposta para pesquisa de preços deve conter para instruir o processo.",
         "A pesquisa de preços sustenta a estimativa da contratação. Uma proposta útil para o processo traz:\n\n"
         "Identificação completa do fornecedor: razão social, CNPJ, endereço e contato.\n\n"
         "Descrição dos itens alinhada à especificação do termo de referência, com marca e modelo quando houver.\n\n"
         "Preço unitário e total, prazo de validade da proposta e prazo de entrega.\n\n"
         "Data e assinatura do responsável."),
        ("Ata de registro de preços: como funciona a adesão", "publico",
         "Entenda o que é a adesão (carona) e o que o órgão interessado precisa providenciar.",
         "A ata de registro de preços registra preços e fornecedores para contratações futuras. Órgãos que não "
         "participaram do processo podem, em certas condições, aderir à ata.\n\n"
         "O órgão interessado consulta o órgão gerenciador e o fornecedor, que manifesta concordância "
         "(anuência). É preciso demonstrar a vantagem da adesão e respeitar os limites previstos na legislação "
         "e no edital.\n\n"
         "Na Opexor, o pedido de adesão pode ser feito direto na página da ata vigente."),
    ]
    for i, (t, cat, res, corpo) in enumerate(conteudos):
        m.Conteudo.objects.get_or_create(titulo=t, defaults=dict(
            categoria=cat, resumo=res, corpo=corpo, data=agora - timedelta(days=6 * (i + 1))))

    ata = m.Licitacao.objects.filter(aceita_adesao=True).first()
    m.Aviso.objects.get_or_create(titulo="Ata de mobiliário aberta para adesão", defaults=dict(
        tipo="licitacao", formato="secao", local="home-publico", licitacao=ata, botao_texto="Solicitar adesão",
        texto="Órgãos interessados podem pedir adesão direto pela página da ata (exemplo)."))
    m.Aviso.objects.get_or_create(titulo="Novo: acompanhe sua cotação pelo protocolo", defaults=dict(
        tipo="novidade", formato="faixa", local="todas", botao_texto="Acompanhar", botao_link="/cotacao/acompanhar/",
        texto="Cada pedido recebe um número para consulta no site."))
    m.Aviso.objects.get_or_create(titulo="Fornecedores de papel A4: demanda aberta", defaults=dict(
        tipo="demanda", formato="secao", local="fornecedores",
        demanda=m.Demanda.objects.filter(tipo="recorrente").first(), botao_texto="Ver demanda",
        texto="Buscamos parceiros com entrega na Bahia (exemplo)."))
    cmd.stdout.write("  exemplos de compras públicas, demandas, conteúdos e avisos criados")


class Command(BaseCommand):
    help = "Carrega textos, linhas de fornecimento, catálogo, perguntas e exemplos do site da Opexor."

    def add_arguments(self, parser):
        parser.add_argument("--sem-exemplos", action="store_true")
        parser.add_argument("--resetar", action="store_true")

    def handle(self, *args, **o):
        if o["resetar"]:
            for model in (m.Secao, m.Aviso, m.Produto, m.Pergunta, m.Licitacao, m.Demanda, m.Conteudo, m.Linha):
                model.objects.all().delete()
        m.ConfiguracaoSite.carregar()

        for chave, pagina, nome, campos in SECOES:
            m.Secao.objects.get_or_create(chave=chave, defaults=dict(pagina=pagina, nome=nome, **campos))

        for i, (titulo, tipo, icone, cnae, resumo, descricao, entregas, publico) in enumerate(LINHAS):
            m.Linha.objects.get_or_create(titulo=titulo, defaults=dict(
                tipo=tipo, icone=icone, cnae=cnae, resumo=resumo, descricao=descricao, entregas=entregas,
                publico=publico, ordem=i,
                meta_descricao=f"{titulo} no atacado para empresas e órgãos públicos na Bahia — Opexor."))

        for linha_titulo, itens in PRODUTOS.items():
            linha = m.Linha.objects.get(titulo=linha_titulo)
            for i, (nome, unidade, destaque, chaves, resumo, specs) in enumerate(itens):
                m.Produto.objects.get_or_create(nome=nome, defaults=dict(
                    linha=linha, unidade=unidade, destaque=destaque, palavras_chave=chaves, resumo=resumo,
                    especificacoes=specs, ordem=i))

        for i, (local, p, r) in enumerate(PERGUNTAS):
            m.Pergunta.objects.get_or_create(pergunta=p, defaults=dict(local=local, resposta=r, ordem=i))

        if not o["sem_exemplos"]:
            exemplos(self)
        self.stdout.write(self.style.SUCCESS("Conteúdo da Opexor carregado."))
