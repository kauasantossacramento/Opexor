"""Popula o banco com o conteúdo inicial do site da Opexor.

    python manage.py popular_site               # conteúdo + exemplos de vagas, avisos e notícias
    python manage.py popular_site --sem-exemplos
    python manage.py popular_site --resetar     # apaga o conteúdo editável antes

Só cria o que ainda não existe, então pode rodar de novo sem duplicar.
Fonte: manual da marca (jun/2026) e cartão CNPJ 63.140.219/0001-06.
"""
from datetime import date, timedelta
from pathlib import Path

from django.core.files import File
from django.core.management.base import BaseCommand
from django.utils import timezone

from core import models as m

SEED = Path(__file__).resolve().parents[2] / "seed"


def com_arquivo(obj, campo, rel):
    p = SEED / rel
    if p.exists():
        with p.open("rb") as f:
            getattr(obj, campo).save(p.name, File(f, name=p.name), save=False)
    return obj


CNAES = """46.93-1-00 — Comércio atacadista de mercadorias em geral, sem predominância de alimentos ou de insumos agropecuários (principal)
46.19-2-00 — Representantes comerciais e agentes do comércio de mercadorias em geral não especializado
46.47-8-01 — Comércio atacadista de artigos de escritório e de papelaria
46.47-8-02 — Comércio atacadista de livros, jornais e outras publicações
46.49-4-04 — Comércio atacadista de móveis e artigos de colchoaria
46.49-4-99 — Comércio atacadista de outros equipamentos e artigos de uso pessoal e doméstico
46.51-6-01 — Comércio atacadista de equipamentos de informática
46.51-6-02 — Comércio atacadista de suprimentos para informática
46.69-9-99 — Comércio atacadista de outras máquinas e equipamentos; partes e peças
70.20-4-00 — Atividades de consultoria em gestão empresarial"""

SECOES = [
    # ------------------------------------------------------------------ início
    ("home_hero", "home", "Banner principal", dict(
        imagem="img/hero-predios.jpg",
        sobretitulo="Fornecimento atacadista · Gestão integrada",
        titulo="Compras, contratos e fornecedores em um único fluxo.",
        destaque="um único fluxo",
        texto="A Opexor abastece empresas e órgãos públicos com informática, suprimentos, papelaria, "
              "mobiliário, livros e equipamentos — e cuida do caminho inteiro: da cotação ao contrato, "
              "da escolha do fornecedor à entrega na sua operação.",
        itens="Cotação online com protocolo\nAtendimento a licitações\nUm ponto de contato",
        botao_texto="Solicitar cotação", botao_link="/cotacao/")),
    ("home_fluxo", "home", "O fluxo Opexor", dict(
        sobretitulo="Como trabalhamos",
        titulo="Quatro etapas conectadas. Nenhuma ponta solta.",
        destaque="Nenhuma ponta solta.",
        subtitulo="O mesmo time acompanha seu pedido do início ao fim — por isso cada etapa sabe o que a "
                  "anterior prometeu.")),
    ("home_solucoes", "home", "Soluções (prévia)", dict(
        sobretitulo="Linhas de fornecimento",
        titulo="Tudo o que a sua operação consome, em um só fornecedor.",
        destaque="em um só fornecedor",
        subtitulo="Monte sua lista em qualquer linha e envie tudo em uma única cotação.",
        botao_texto="Ver todas as soluções", botao_link="/solucoes/")),
    ("home_publico", "home", "Setor público (chamada)", dict(
        imagem="img/assinatura-contrato.jpg",
        sobretitulo="Compras públicas",
        titulo="Pronta para licitações, dispensas e atas de registro de preços.",
        destaque="licitações",
        texto="Atendemos prefeituras, câmaras, autarquias, escolas e hospitais com documentação de "
              "habilitação organizada, propostas aderentes ao termo de referência e entrega conforme o "
              "empenho.",
        itens="Propostas no padrão do edital\nCertidões de habilitação em dia\nEntrega e nota fiscal por empenho\n"
              "Acompanhamento de atas e contratos",
        botao_texto="Área do setor público", botao_link="/setor-publico/")),
    ("home_segmentos", "home", "Quem atendemos", dict(
        sobretitulo="Quem atendemos",
        titulo="Feita para quem compra com responsabilidade.",
        destaque="com responsabilidade")),
    ("home_diferenciais", "home", "Diferenciais", dict(
        sobretitulo="Por que a Opexor",
        titulo="Menos fornecedores para gerenciar. Mais controle sobre cada compra.",
        destaque="Mais controle")),
    ("home_cta", "home", "Chamada para cotação", dict(
        titulo="Tem uma lista de compras? Transforme em proposta.",
        destaque="proposta",
        texto="Envie os itens, a quantidade e o prazo. Você recebe um protocolo na hora e acompanha cada "
              "etapa pelo site.",
        botao_texto="Montar minha cotação", botao_link="/cotacao/")),
    ("home_fornecedor", "home", "Seja fornecedor (chamada)", dict(
        imagem="img/centro-distribuicao.jpg",
        sobretitulo="Para fabricantes e distribuidores",
        titulo="Leve seus produtos a novos contratos.",
        destaque="novos contratos",
        texto="Estamos ampliando nossa rede de fornecedores homologados. Cadastre sua empresa e as linhas "
              "que você atende.",
        botao_texto="Cadastrar minha empresa", botao_link="/seja-fornecedor/")),
    ("home_noticias", "home", "Notícias (prévia)", dict(
        sobretitulo="Conteúdos", titulo="Compras inteligentes, na prática.", destaque="na prática",
        botao_texto="Todos os conteúdos", botao_link="/noticias/")),
    ("home_contato", "home", "Contato", dict(
        sobretitulo="Fale com a Opexor",
        titulo="Uma conversa resolve mais que dez e-mails.",
        destaque="dez e-mails",
        texto="Conte o que você precisa comprar ou organizar. Nosso time comercial responde rápido e "
              "indica o melhor caminho — cotação, ata, contrato ou consultoria.")),
    # ------------------------------------------------------------------ sobre
    ("sobre_hero", "sobre", "Topo", dict(
        imagem="img/escritorio-moderno.jpg",
        sobretitulo="Sobre a Opexor",
        titulo="Uma plataforma de abastecimento, não só um catálogo.",
        destaque="não só um catálogo",
        subtitulo="Conectamos compras, contratos, fornecedores e operações em um único fluxo de gestão.")),
    ("sobre_quem", "sobre", "Quem somos", dict(
        imagem="img/parceria-negocio.jpg",
        sobretitulo="Quem somos",
        titulo="Nascemos para simplificar operações em escala.",
        destaque="simplificar",
        texto="A Opexor Comércio Atacadista é uma empresa de Vitória da Conquista, na Bahia, criada para "
              "resolver um problema comum a empresas e órgãos públicos: comprar bem dá trabalho. São muitos "
              "fornecedores, muitas cotações, contratos espalhados e entregas difíceis de acompanhar.\n\n"
              "Nossa resposta é reunir tudo em um só fluxo. Fornecemos as principais linhas de consumo de "
              "uma operação — tecnologia, suprimentos, papelaria, mobiliário, livros e equipamentos — e "
              "oferecemos representação comercial e consultoria em gestão para quem quer comprar com mais "
              "inteligência.",
        itens="Tecnologia aplicada às compras\nFluidez operacional\nSolidez institucional")),
    ("sobre_proposito", "sobre", "Missão, visão e valores", dict(
        sobretitulo="Nosso norte",
        titulo="O que nos move",
        destaque="nos move",
        itens="Missão | Simplificar o abastecimento de empresas e instituições, conectando compras, contratos, "
              "fornecedores e operações com eficiência e transparência.\n"
              "Visão | Ser referência em fornecimento integrado e gestão de suprimentos no Nordeste, "
              "preparada para operar em escala nacional.\n"
              "Valores | Integridade em cada contrato · Eficiência operacional · Clareza na comunicação · "
              "Compromisso com prazos · Evolução contínua")),
    ("sobre_dados", "sobre", "Dados cadastrais", dict(
        sobretitulo="Transparência", titulo="Dados cadastrais", destaque="cadastrais",
        texto="Empresa ativa na Receita Federal desde 10/10/2025.", itens=CNAES)),
    # ------------------------------------------------------------------ soluções
    ("solucoes_hero", "solucoes", "Topo", dict(
        imagem="img/estoque-prateleiras.jpg",
        sobretitulo="Soluções",
        titulo="Linhas de fornecimento e serviços para toda a operação.",
        destaque="toda a operação",
        subtitulo="Escolha os itens, adicione à sua lista e envie uma cotação única — sem precisar falar com "
                  "dez fornecedores.")),
    ("solucoes_servicos", "solucoes", "Serviços", dict(
        sobretitulo="Além do produto", titulo="Serviços que organizam a compra.", destaque="organizam")),
    # ------------------------------------------------------------------ setor público
    ("publico_hero", "setor-publico", "Topo", dict(
        imagem="img/escritorio-aberto.jpg",
        sobretitulo="Setor público",
        titulo="Fornecedora preparada para compras públicas.",
        destaque="compras públicas",
        subtitulo="Atendimento a pregões, dispensas, inexigibilidades e adesões a atas de registro de preços, "
                  "conforme a Lei nº 14.133/2021.")),
    ("publico_como", "setor-publico", "Como atendemos", dict(
        sobretitulo="Passo a passo", titulo="Do edital à entrega", destaque="à entrega",
        itens="Análise do edital | Lemos o termo de referência e conferimos especificações, prazos e "
              "exigências de habilitação.\n"
              "Proposta aderente | Enviamos proposta com marca, modelo e especificação item a item.\n"
              "Habilitação | Documentação jurídica, fiscal, trabalhista e econômico-financeira organizada.\n"
              "Empenho e entrega | Separação, faturamento por empenho e entrega no local indicado.\n"
              "Gestão do contrato | Acompanhamento de saldos de ata, aditivos e prazos de vigência.")),
    ("publico_docs", "setor-publico", "Documentos de habilitação", dict(
        sobretitulo="Habilitação", titulo="Documentação para pregoeiros e comissões", destaque="pregoeiros",
        texto="Os documentos abaixo podem ser baixados ou solicitados à nossa equipe. A situação de cada "
              "certidão é atualizada automaticamente pela data de validade.")),
    ("publico_dados", "setor-publico", "Dados para cadastro", dict(
        sobretitulo="Cadastro de fornecedor", titulo="Dados para cadastro no seu órgão", destaque="cadastro",
        itens=CNAES)),
    # ------------------------------------------------------------------ cotação
    ("cotacao_hero", "cotacao", "Topo", dict(
        imagem="img/dashboard-notebook.jpg",
        sobretitulo="Cotação online",
        titulo="Monte sua lista. Receba a proposta.",
        destaque="Receba a proposta.",
        subtitulo="Informe os itens e quantidades — ou anexe sua planilha ou termo de referência. Você recebe "
                  "um protocolo para acompanhar cada etapa.")),
    ("cotacao_passos", "cotacao", "Etapas da cotação", dict(
        itens="Envio | Você recebe um protocolo na hora.\n"
              "Análise | Conferimos especificações e disponibilidade.\n"
              "Proposta | Enviamos preços, prazos e condições.\n"
              "Fornecimento | Pedido aprovado, entrega acompanhada.")),
    # ------------------------------------------------------------------ fornecedores
    ("fornecedores_hero", "fornecedores", "Topo", dict(
        imagem="img/centro-distribuicao.jpg",
        sobretitulo="Seja fornecedor",
        titulo="Cresça com a rede de fornecedores da Opexor.",
        destaque="rede de fornecedores",
        subtitulo="Fabricantes, distribuidores e importadores: cadastre sua empresa e leve seus produtos a "
                  "empresas e órgãos públicos.")),
    ("fornecedores_beneficios", "fornecedores", "Por que fornecer", dict(
        sobretitulo="Vantagens", titulo="Por que fornecer para a Opexor", destaque="fornecer",
        itens="Novos canais | Acesso a demandas de empresas e do setor público.\n"
              "Volume e recorrência | Pedidos planejados, com previsibilidade.\n"
              "Relação transparente | Critérios claros de homologação e pagamento.\n"
              "Representação | Possibilidade de representação comercial da sua marca.")),
    ("fornecedores_criterios", "fornecedores", "Critérios de homologação", dict(
        sobretitulo="Homologação", titulo="O que avaliamos", destaque="avaliamos",
        itens="CNPJ ativo e regularidade fiscal\nQualidade e procedência dos produtos\nCapacidade de entrega "
              "e prazos\nPolítica comercial e de garantia\nAderência ao nosso Código de Conduta")),
    # ------------------------------------------------------------------ carreiras
    ("carreiras_hero", "carreiras", "Topo", dict(
        imagem="img/reuniao-equipe.jpg",
        sobretitulo="Carreiras",
        titulo="Venha construir o fluxo com a gente.",
        destaque="construir o fluxo",
        subtitulo="Procuramos pessoas organizadas, curiosas e que gostam de resolver problemas de verdade.")),
    ("carreiras_cultura", "carreiras", "Como trabalhamos", dict(
        sobretitulo="Nossa cultura", titulo="Como é trabalhar aqui", destaque="trabalhar aqui",
        itens="Autonomia com responsabilidade\nProcessos claros e ferramentas digitais\nAprendizado sobre "
              "comércio, logística e compras públicas\nAmbiente respeitoso e íntegro")),
    # ------------------------------------------------------------------ outras
    ("noticias_hero", "noticias", "Topo", dict(
        imagem="img/operacao-escritorio.jpg",
        sobretitulo="Conteúdos", titulo="Notícias e guias sobre compras e gestão", destaque="compras e gestão",
        subtitulo="Novidades da Opexor e conteúdos práticos sobre compras públicas, suprimentos e eficiência.")),
    ("contato_hero", "contato", "Topo", dict(
        imagem="img/escritorio-equipe.jpg",
        sobretitulo="Contato", titulo="Vamos conversar?", destaque="conversar",
        subtitulo="Comercial, licitações, consultoria ou pós-venda: escolha o assunto e fale direto com o time "
                  "certo.")),
    ("etica_hero", "etica", "Topo", dict(
        sobretitulo="Integridade", titulo="Canal de ética", destaque="ética",
        subtitulo="Relate, com segurança e sigilo, qualquer conduta que viole a lei, nossos valores ou nosso "
                  "Código de Conduta.")),
    ("etica_texto", "etica", "Compromissos", dict(
        itens="Sigilo | O relato pode ser anônimo e é tratado por pessoas autorizadas.\n"
              "Não retaliação | Ninguém será punido por relatar de boa-fé.\n"
              "Acompanhamento | Use o protocolo para consultar o andamento.")),
    ("privacidade", "privacidade", "Política de privacidade", dict(
        sobretitulo="LGPD", titulo="Política de privacidade", destaque="privacidade",
        texto="Esta política explica como a Opexor Comércio Atacadista Ltda (CNPJ 63.140.219/0001-06) trata "
              "os dados pessoais coletados neste site, conforme a Lei nº 13.709/2018 (LGPD).\n\n"
              "Quais dados coletamos: nome, e-mail, telefone, empresa ou órgão, CNPJ, cidade e as informações "
              "que você escreve ou anexa nos formulários de contato, cotação, cadastro de fornecedor, "
              "candidatura e canal de ética.\n\n"
              "Para que usamos: responder a contatos, elaborar propostas comerciais, avaliar fornecedores, "
              "conduzir processos seletivos e apurar relatos de ética. Não vendemos nem compartilhamos seus "
              "dados para fins de marketing de terceiros.\n\n"
              "Base legal: execução de procedimentos preliminares a contrato, legítimo interesse e "
              "cumprimento de obrigação legal, conforme o caso.\n\n"
              "Armazenamento e segurança: os dados ficam em ambiente protegido, com acesso restrito à equipe "
              "autorizada. Anexos como currículos e planilhas não ficam públicos.\n\n"
              "Seus direitos: você pode pedir acesso, correção ou exclusão dos seus dados a qualquer momento "
              "pelo nosso e-mail de contato.\n\n"
              "Cookies: usamos apenas armazenamento local do navegador para lembrar sua lista de cotação, "
              "preferência de tema e avisos já vistos. Se a ferramenta de estatísticas do Google estiver "
              "ativa, ela também poderá usar cookies de medição.")),
]

SOLUCOES = [
    dict(titulo="Informática e tecnologia", imagem="img/dashboard-notebook.jpg", icone="informatica",
         resumo="Computadores, notebooks, monitores, impressoras, periféricos e equipamentos de rede.",
         descricao="Equipamentos para escritórios, escolas, laboratórios e órgãos públicos, com especificação "
                   "alinhada ao seu termo de referência e opções de marcas reconhecidas no mercado.",
         itens="Desktops e all-in-one\nNotebooks e chromebooks\nMonitores\nImpressoras e multifuncionais\n"
               "Nobreaks e estabilizadores\nRoteadores, switches e access points\nTeclados, mouses e headsets\n"
               "Projetores e telas de projeção\nTablets\nHDs, SSDs e memórias",
         aplicacoes="Renovação de parque de máquinas\nLaboratórios de informática escolares\nAmpliação de rede "
                    "e Wi-Fi\nPostos de atendimento",
         cnae="46.51-6-01 — Comércio atacadista de equipamentos de informática"),
    dict(titulo="Suprimentos de informática", imagem="img/mesa-perifericos.jpg", icone="suprimentos",
         resumo="Toners, cartuchos, cilindros, cabos, mídias e acessórios para manter tudo funcionando.",
         descricao="Reposição programada de suprimentos para evitar parada de impressão e de equipamentos.",
         itens="Toners e cartuchos\nCilindros e fusores\nCabos HDMI, VGA e de rede\nPen drives e cartões de "
               "memória\nFilmes e etiquetas térmicas\nFontes, carregadores e adaptadores\nKits de limpeza de "
               "equipamentos",
         aplicacoes="Contratos de reposição mensal\nAtas de registro de preços\nEstoque de segurança",
         cnae="46.51-6-02 — Comércio atacadista de suprimentos para informática"),
    dict(titulo="Escritório e papelaria", imagem="img/papelaria-documentos.jpg", icone="escritorio",
         resumo="Papel, material de expediente, arquivo e organização para o dia a dia administrativo.",
         descricao="Do papel A4 ao material de arquivo morto: abastecimento de expediente para setores "
                   "administrativos, escolas e unidades de atendimento.",
         itens="Papel A4 (resma)\nCanetas, lápis e marcadores\nPastas, envelopes e arquivos\nCaixas de arquivo "
               "morto\nGrampeadores, perfuradores e clipes\nCadernos e blocos\nEtiquetas e rotuladores\n"
               "Fitas adesivas e colas\nMaterial escolar",
         aplicacoes="Kits de material escolar\nAbastecimento de almoxarifado\nMaterial de expediente",
         cnae="46.47-8-01 — Comércio atacadista de artigos de escritório e de papelaria"),
    dict(titulo="Mobiliário corporativo e escolar", imagem="img/mobiliario.jpg", icone="moveis",
         resumo="Cadeiras, mesas, estações de trabalho, armários, arquivos e colchões.",
         descricao="Móveis ergonômicos e duráveis para escritórios, salas de aula, recepções e alojamentos, "
                   "com opção de montagem no local.",
         itens="Cadeiras ergonômicas e de espera\nMesas e estações de trabalho\nArmários e arquivos de aço\n"
               "Estantes e roupeiros\nConjuntos escolares (carteira e cadeira)\nMesas de reunião\nColchões e "
               "camas para alojamentos",
         aplicacoes="Montagem de novas unidades\nReforma de salas de aula\nAlojamentos e abrigos",
         cnae="46.49-4-04 — Comércio atacadista de móveis e artigos de colchoaria"),
    dict(titulo="Livros e publicações", imagem="img/biblioteca.jpg", icone="livros",
         resumo="Livros didáticos, paradidáticos, técnicos e publicações para escolas e bibliotecas.",
         descricao="Composição de acervos e fornecimento de títulos para programas educacionais, bibliotecas e "
                   "formação profissional.",
         itens="Livros didáticos\nParadidáticos e literatura\nLivros técnicos e profissionais\nDicionários e "
               "atlas\nAssinaturas de jornais e revistas\nAcervo para bibliotecas",
         aplicacoes="Bibliotecas escolares e municipais\nProgramas de leitura\nCapacitação de equipes",
         cnae="46.47-8-02 — Comércio atacadista de livros, jornais e outras publicações"),
    dict(titulo="Máquinas, equipamentos e peças", imagem="img/maquinas-equipamentos.jpg", icone="maquinas",
         resumo="Equipamentos para manutenção, oficinas e operação, além de partes e peças de reposição.",
         descricao="Fornecimento de máquinas e equipamentos não especializados e de peças de reposição para "
                   "manter a operação rodando.",
         itens="Ferramentas elétricas\nGeradores e compressores\nLavadoras de alta pressão\nEquipamentos de "
               "climatização\nPeças e componentes de reposição\nEquipamentos de medição",
         aplicacoes="Manutenção predial\nOficinas e garagens\nObras e serviços urbanos",
         cnae="46.69-9-99 — Comércio atacadista de outras máquinas e equipamentos; partes e peças"),
    dict(titulo="Utilidades e uso geral", imagem="img/estoque-prateleiras.jpg", icone="utilidades",
         resumo="Eletroportáteis, copa e cozinha, utensílios e artigos de uso pessoal e doméstico.",
         descricao="Itens de uso geral para copas, refeitórios, recepções e unidades de atendimento.",
         itens="Eletroportáteis (cafeteiras, micro-ondas, ventiladores)\nBebedouros e purificadores\nUtensílios "
               "de copa e cozinha\nGarrafas térmicas e jarras\nArtigos de cama, mesa e banho\nUtilidades "
               "domésticas em geral",
         aplicacoes="Copas e refeitórios\nAbrigos e unidades de acolhimento\nEventos",
         cnae="46.49-4-99 e 46.93-1-00 — Comércio atacadista de mercadorias em geral"),
    dict(titulo="Representação comercial", imagem="img/reuniao-equipe.jpg", icone="representacao", servico=True,
         resumo="Representamos fabricantes e distribuidores junto a empresas e ao setor público.",
         descricao="Atuamos como ponte entre indústrias e compradores, levando marcas a novos mercados com "
                   "atendimento consultivo e conhecimento de compras públicas.",
         itens="Representação de marcas\nProspecção de clientes corporativos\nParticipação em licitações\n"
               "Apoio pós-venda",
         aplicacoes="Fabricantes que querem entrar no setor público\nMarcas sem equipe comercial na Bahia",
         cnae="46.19-2-00 — Representantes comerciais e agentes do comércio de mercadorias em geral"),
    dict(titulo="Consultoria em gestão de compras", imagem="img/consultoria-apresentacao.jpg", icone="consultoria", servico=True,
         resumo="Organizamos processos de compras, contratos e fornecedores para ganhar eficiência.",
         descricao="Diagnóstico e reorganização do ciclo de suprimentos: planejamento de demanda, padronização "
                   "de especificações, gestão de contratos e indicadores.",
         itens="Diagnóstico do processo de compras\nPadronização de especificações\nPlanejamento anual de "
               "compras\nGestão de contratos e atas\nIndicadores de suprimentos",
         aplicacoes="Empresas em crescimento\nSecretarias e órgãos que querem planejar compras",
         cnae="70.20-4-00 — Atividades de consultoria em gestão empresarial"),
]

ETAPAS = [
    ("Compras", "compras", "Entendemos a necessidade, especificamos e cotamos com transparência.",
     "Cotação online com protocolo\nEspecificação técnica\nComparativo de marcas"),
    ("Contratos", "contratos", "Formalizamos condições, prazos e garantias — e acompanhamos a vigência.",
     "Propostas e contratos\nAtas de registro de preços\nControle de saldos e prazos"),
    ("Fornecedores", "fornecedores", "Acionamos a rede homologada certa para cada item.",
     "Rede homologada\nNegociação de volume\nProcedência garantida"),
    ("Operações", "operacoes", "Entregamos, faturamos e damos suporte até o item estar em uso.",
     "Entrega programada\nNota fiscal por pedido ou empenho\nPós-venda e garantia"),
]

DIFERENCIAIS = [
    ("Um ponto de contato", "Uma só equipe para várias linhas de produto: menos fornecedores para cadastrar, "
                            "cobrar e acompanhar.", "rede"),
    ("Cotação rastreável", "Cada pedido recebe protocolo e pode ser acompanhado online, etapa por etapa.", "alvo"),
    ("Pronta para licitar", "Documentação de habilitação organizada e propostas no padrão do edital.", "governo"),
    ("Resposta ágil", "Retorno rápido nas cotações e prazos de entrega combinados antes do pedido.", "relogio"),
    ("Procedência garantida", "Produtos de fornecedores homologados, com nota fiscal e garantia.", "selo"),
    ("Integridade", "Código de conduta, canal de ética e tratamento de dados conforme a LGPD.", "escudo"),
]

SEGMENTOS = [
    ("Órgãos públicos", "Prefeituras, secretarias, câmaras, autarquias e consórcios.", "governo"),
    ("Empresas", "Escritórios, indústrias, comércio e prestadores de serviço.", "empresa"),
    ("Educação", "Escolas, faculdades, bibliotecas e programas educacionais.", "educacao"),
    ("Saúde", "Hospitais, clínicas, UBS e unidades de atendimento.", "saude"),
    ("Terceiro setor", "Associações, fundações e instituições sociais.", "rede"),
]

NUMEROS = [
    (10, "", "", "atividades econômicas registradas (CNAE)"),
    (7, "", "", "linhas de produtos para abastecer sua operação"),
    (4, "", "", "etapas integradas, da compra à operação"),
    (100, "", "%", "das cotações com protocolo rastreável"),
]

DOCUMENTOS = [
    ("Comprovante de inscrição — Cartão CNPJ", "Receita Federal · situação cadastral ativa", "docs/cartao-cnpj-opexor.pdf",
     date(2026, 6, 26)),
    ("Certidão Negativa de Débitos Federais (Receita/PGFN)", "Tributos federais e dívida ativa da União", None, None),
    ("Certificado de Regularidade do FGTS (CRF)", "Caixa Econômica Federal", None, None),
    ("Certidão Negativa de Débitos Trabalhistas (CNDT)", "Tribunal Superior do Trabalho", None, None),
    ("Certidão de Regularidade Fiscal Estadual", "Secretaria da Fazenda do Estado da Bahia", None, None),
    ("Certidão de Regularidade Fiscal Municipal", "Prefeitura de Vitória da Conquista", None, None),
    ("Certidão Negativa de Falência e Recuperação Judicial", "Tribunal de Justiça da Bahia", None, None),
]

NOTICIAS = [
    dict(capa="img/operacao-escritorio.jpg", titulo="Opexor lança cotação online com acompanhamento por protocolo", categoria="novidades",
         resumo="Agora você monta sua lista em qualquer linha de produto, envia em uma única cotação e "
                "acompanha cada etapa pelo site.",
         conteudo="Comprar para uma empresa ou para um órgão público costuma significar dezenas de e-mails, "
                  "planilhas que vão e voltam e pouca visibilidade sobre o andamento do pedido. A cotação "
                  "online da Opexor foi criada para mudar isso.\n\n"
                  "## Como funciona\n\n"
                  "- Navegue pelas linhas de fornecimento e adicione itens à sua lista\n"
                  "- Ajuste quantidades e unidades, ou anexe sua própria planilha\n"
                  "- Envie e receba um protocolo na hora\n"
                  "- Acompanhe o status: recebida, em análise, proposta enviada e fornecimento\n\n"
                  "## Por que isso importa\n\n"
                  "Uma única cotação para várias linhas reduz o número de fornecedores que você precisa "
                  "cadastrar e acompanhar. E o protocolo dá a quem compra — e a quem fiscaliza — um registro "
                  "claro de cada etapa.\n\n"
                  "Experimente pelo menu Cotação online."),
    dict(capa="img/assinatura-contrato.jpg", titulo="Nova Lei de Licitações: o checklist de habilitação do fornecedor", categoria="compras-publicas",
         resumo="Os grupos de documentos que a Lei nº 14.133/2021 exige e como mantê-los em dia para não perder "
                "uma disputa por detalhe.",
         conteudo="Na Lei nº 14.133/2021, a habilitação verifica se o fornecedor tem condições de cumprir o "
                  "contrato. Perder um pregão por uma certidão vencida é mais comum do que parece — e "
                  "totalmente evitável.\n\n"
                  "## Os grupos de habilitação\n\n"
                  "- Jurídica: atos constitutivos e documentos dos sócios\n"
                  "- Fiscal, social e trabalhista: CNPJ, certidões federal, estadual e municipal, FGTS e CNDT\n"
                  "- Econômico-financeira: balanço e certidão negativa de falência, quando exigidos\n"
                  "- Técnica: atestados de capacidade, quando o objeto exige\n\n"
                  "## Como a Opexor organiza\n\n"
                  "Mantemos um painel interno com a validade de cada certidão e um alerta quando alguma está "
                  "perto de vencer. Na nossa página Setor público, pregoeiros e comissões podem ver a situação "
                  "dos documentos e solicitar cópias atualizadas.\n\n"
                  "Este conteúdo é informativo e não substitui a leitura do edital de cada certame."),
    dict(capa="img/notebook-sistema.jpg", titulo="CNPJ alfanumérico: o que muda nos cadastros a partir de julho de 2026", categoria="gestao",
         resumo="Novos CNPJs passam a combinar letras e números. Veja por que seus sistemas e formulários "
                "precisam estar preparados.",
         conteudo="A Receita Federal passou a emitir, para novas inscrições a partir de julho de 2026, o CNPJ "
                  "alfanumérico: as oito primeiras posições (raiz) e as quatro da ordem podem conter letras, "
                  "enquanto os dois dígitos verificadores continuam numéricos. Os CNPJs já existentes não "
                  "mudam.\n\n"
                  "## O que isso significa na prática\n\n"
                  "- Formulários que aceitam só números vão recusar fornecedores e clientes novos\n"
                  "- Validações de dígito verificador precisam usar a nova regra de cálculo\n"
                  "- Planilhas e sistemas que tratam o CNPJ como número podem corromper o dado\n\n"
                  "## No site da Opexor\n\n"
                  "Nossos formulários de cotação e de cadastro de fornecedores já validam os dois formatos — "
                  "o numérico tradicional e o alfanumérico.\n\n"
                  "Confira sempre as orientações oficiais da Receita Federal para detalhes da implantação."),
]

VAGAS = [
    dict(titulo="Analista comercial — licitações", area="Comercial", regime="clt", quantidade=1,
         resumo="Acompanhar editais, montar propostas e cuidar da documentação de habilitação.",
         descricao="Monitorar portais de compras públicas\nAnalisar editais e termos de referência\nElaborar "
                   "propostas e planilhas de preços\nOrganizar certidões e documentos de habilitação\nAcompanhar "
                   "atas, empenhos e contratos",
         requisitos="Ensino superior completo ou em curso (Administração, Direito ou áreas afins)\nExperiência "
                    "com pregão eletrônico é um diferencial\nDomínio de planilhas\nOrganização e atenção a prazos"),
    dict(titulo="Assistente de logística e expedição", area="Operações", regime="cadastro-reserva", quantidade=2,
         resumo="Separar, conferir e expedir pedidos, garantindo a entrega certa no prazo combinado.",
         descricao="Recebimento e conferência de mercadorias\nSeparação e embalagem de pedidos\nEmissão de "
                   "documentos de entrega\nControle de estoque",
         requisitos="Ensino médio completo\nCNH categoria B é um diferencial\nDisponibilidade de horário"),
]


class Command(BaseCommand):
    help = "Cria o conteúdo inicial do site da Opexor (textos, soluções, etapas e exemplos)."

    def add_arguments(self, parser):
        parser.add_argument("--sem-exemplos", action="store_true",
                            help="Não cria vagas, avisos e notícias de exemplo.")
        parser.add_argument("--resetar", action="store_true",
                            help="Apaga o conteúdo editável antes de popular (não apaga formulários recebidos).")

    def handle(self, *args, **opts):
        if opts["resetar"]:
            for model in (m.Secao, m.Solucao, m.Etapa, m.Diferencial, m.Segmento, m.Numero, m.Documento,
                          m.Aviso, m.Noticia, m.Vaga):
                model.objects.all().delete()

        m.ConfiguracaoSite.carregar()

        for chave, pagina, nome, campos in SECOES:
            campos = dict(campos)
            img = campos.pop("imagem", None)
            if not m.Secao.objects.filter(chave=chave).exists():
                sec = m.Secao(chave=chave, pagina=pagina, nome=nome, **campos)
                if img:
                    com_arquivo(sec, "imagem", img)
                sec.save()

        for i, dados in enumerate(SOLUCOES):
            dados = dict(dados)
            img = dados.pop("imagem", None)
            if not m.Solucao.objects.filter(titulo=dados["titulo"]).exists():
                sol = m.Solucao(ordem=i, **dados)
                if img:
                    com_arquivo(sol, "imagem", img)
                sol.save()

        if not m.Etapa.objects.exists():
            for i, (t, ic, r, it) in enumerate(ETAPAS):
                m.Etapa.objects.create(titulo=t, icone=ic, resumo=r, itens=it, ordem=i)
        if not m.Diferencial.objects.exists():
            for i, (t, r, ic) in enumerate(DIFERENCIAIS):
                m.Diferencial.objects.create(titulo=t, resumo=r, icone=ic, ordem=i)
        if not m.Segmento.objects.exists():
            for i, (t, r, ic) in enumerate(SEGMENTOS):
                m.Segmento.objects.create(titulo=t, resumo=r, icone=ic, ordem=i)
        if not m.Numero.objects.exists():
            for i, (v, p, s, r) in enumerate(NUMEROS):
                m.Numero.objects.create(valor=v, prefixo=p, sufixo=s, rotulo=r, ordem=i)
        if not m.Documento.objects.exists():
            for i, (t, d, arq, emissao) in enumerate(DOCUMENTOS):
                doc = m.Documento(titulo=t, descricao=d, categoria="habilitacao", ordem=i, emissao=emissao,
                                  publico=bool(arq))
                if arq:
                    com_arquivo(doc, "arquivo", arq)
                doc.save()

        if not opts["sem_exemplos"]:
            self._exemplos()

        self.stdout.write(self.style.SUCCESS("Conteúdo da Opexor carregado."))

    def _exemplos(self):
        agora = timezone.now()
        for i, dados in enumerate(NOTICIAS):
            dados = dict(dados)
            capa = dados.pop("capa", None)
            if not m.Noticia.objects.filter(titulo=dados["titulo"]).exists():
                n = m.Noticia(data=agora - timedelta(days=3 + i * 9), **dados)
                if capa:
                    com_arquivo(n, "capa", capa)
                n.save()
        for i, dados in enumerate(VAGAS):
            m.Vaga.objects.get_or_create(titulo=dados["titulo"], defaults=dict(ordem=i, **dados))
        if not m.Aviso.objects.exists():
            m.Aviso.objects.create(
                tipo="comercial", formato="faixa", local="todas",
                titulo="Cotação online:", texto="monte sua lista, envie e acompanhe pelo protocolo.",
                botao_texto="Cotar agora", botao_link="/cotacao/")
            m.Aviso.objects.create(
                tipo="fornecedor", formato="modal", local="home", frequencia="sessao",
                titulo="Cadastro de fornecedores aberto",
                texto="Fabricantes, distribuidores e importadores de informática, papelaria, mobiliário e "
                      "equipamentos: cadastre sua empresa e faça parte da nossa rede homologada.",
                botao_texto="Quero me cadastrar", botao_link="/seja-fornecedor/")
            m.Aviso.objects.create(
                tipo="licitacao", formato="secao", local="setor-publico",
                titulo="Precisa de um documento atualizado?",
                texto="Pregoeiros e comissões podem solicitar qualquer certidão de habilitação pelo nosso "
                      "contato de licitações. Respondemos no mesmo dia útil.",
                botao_texto="Solicitar documento", botao_link="/contato/?assunto=licitacao")
            m.Aviso.objects.create(
                tipo="informativo", formato="secao", local="home-solucoes",
                titulo="Novo CNPJ alfanumérico",
                texto="Nossos formulários de cotação e de fornecedores já aceitam o novo formato de CNPJ.",
                botao_texto="Entenda a mudança",
                botao_link=m.Noticia.objects.filter(titulo__startswith="CNPJ alfanumérico").first()
                .get_absolute_url() if m.Noticia.objects.filter(titulo__startswith="CNPJ alfanumérico").exists()
                else "/noticias/")
