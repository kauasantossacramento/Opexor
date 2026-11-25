import json
import re
import shutil
import tempfile
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone

from .models import (Aviso, CadastroFornecedor, ConfiguracaoSite, Cotacao, Demanda, Denuncia, Documento,
                     Licitacao, Linha, MensagemContato, PedidoAdesao, Produto)
from .validators import cnpj_valido

MEDIA = tempfile.mkdtemp()
CNPJ_OK = "63.140.219/0001-06"


@override_settings(MEDIA_ROOT=MEDIA)
class SiteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("popular_site", verbosity=0)
        User.objects.create_superuser("admin", "a@a.com", "senha-teste-123")

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def _ata(self):
        return Licitacao.atas_abertas().first()

    def test_paginas_publicas(self):
        urls = ["/", "/a-opexor/", "/solucoes/", Linha.objects.first().get_absolute_url(), "/catalogo/",
                "/catalogo/?q=papel a4", "/catalogo/?linha=moveis-corporativos", Produto.objects.first().get_absolute_url(),
                "/cotacao/", "/cotacao/?linha=moveis-corporativos&modalidade=pesquisa", "/cotacao/acompanhar/",
                "/compras-publicas/", self._ata().get_absolute_url(), Licitacao.proximas().first().get_absolute_url(),
                "/fornecedores/", Demanda.objects.first().get_absolute_url(), "/conteudos/",
                "/conteudos/?categoria=publico", "/contato/", "/canal-de-etica/", "/privacidade/", "/sitemap.xml",
                "/robots.txt"]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.get("/nao-existe/").status_code, 404)

    def test_busca_no_catalogo(self):
        r = self.client.get("/catalogo/?q=chamex")  # palavra-chave cadastrada no produto
        self.assertContains(r, "Papel sulfite A4")
        r = self.client.get("/catalogo/?q=xyzinexistente")
        self.assertContains(r, "Nenhum produto encontrado")

    def test_dados_estruturados_validos(self):
        r = self.client.get("/").content.decode()
        blocos = re.findall(r'<script type="application/ld\+json">(.*?)</script>', r, re.S)
        tipos = [json.loads(b)["@type"] for b in blocos]
        self.assertIn(["Organization", "WholesaleStore"], tipos)
        self.assertIn("FAQPage", tipos)
        p = self.client.get(Produto.objects.first().get_absolute_url()).content.decode()
        self.assertIn('"@type": "Product"', p)
        self.assertIn('rel="canonical"', p)

    def test_sitemap_lista_paginas_dinamicas(self):
        r = self.client.get("/sitemap.xml").content.decode()
        self.assertIn(Linha.objects.first().get_absolute_url(), r)
        self.assertIn(Produto.objects.first().get_absolute_url(), r)

    def test_validador_cnpj(self):
        self.assertTrue(cnpj_valido(CNPJ_OK))
        self.assertTrue(cnpj_valido("63140219000106"))
        self.assertFalse(cnpj_valido("63.140.219/0001-07"))
        self.assertFalse(cnpj_valido("11.111.111/1111-11"))

    def test_lista_e_cotacao_completa(self):
        p1, p2 = Produto.objects.all()[:2]
        # adiciona via fetch (JSON) e via formulário comum
        r = self.client.post("/cotacao/lista/adicionar/", {"produto": p1.pk, "qtd": 3}, HTTP_X_REQUESTED_WITH="fetch")
        self.assertEqual(r.json()["total"], 1)
        self.client.post("/cotacao/lista/adicionar/", {"produto": p2.pk, "qtd": 1})
        self.client.post("/cotacao/lista/adicionar/", {"produto": p1.pk, "qtd": 2}, HTTP_X_REQUESTED_WITH="fetch")
        r = self.client.get("/cotacao/")
        self.assertContains(r, p1.nome)
        self.assertContains(r, 'name="qtd_%d" value="5"' % p1.pk)
        # remove um item
        self.client.post("/cotacao/lista/atualizar/", {"remover": p2.pk})
        self.assertNotContains(self.client.get("/cotacao/"), f'name="qtd_{p2.pk}"')
        dados = {"organizacao": "Empresa Teste", "cnpj": "63140219000106", "tipo": "empresa", "cidade": "Vitória da Conquista",
                 "uf": "BA", "modalidade": "direta", "prazo": "15", "responsavel": "Ana Souza", "email": "ana@t.com",
                 "telefone": "77999990000", "itens_livres": "10 cadeiras", f"qtd_{p1.pk}": "7", "aceite": "on"}
        r = self.client.post("/cotacao/", dados, follow=True)
        c = Cotacao.objects.get()
        self.assertContains(r, c.protocolo)
        self.assertEqual(c.cnpj, CNPJ_OK)
        item = c.itens.get()
        self.assertEqual((item.produto, item.quantidade), (p1, 7))
        self.assertEqual(c.total_itens, 2)
        self.assertNotContains(self.client.get("/cotacao/"), f'name="qtd_{p1.pk}"')  # lista esvaziada
        # acompanhamento exige protocolo + e-mail corretos
        r = self.client.get("/cotacao/acompanhar/", {"protocolo": c.protocolo.lower(), "email": "ANA@t.com"})
        self.assertContains(r, "Recebida")
        r = self.client.get("/cotacao/acompanhar/", {"protocolo": c.protocolo, "email": "outro@t.com"})
        self.assertContains(r, "Não encontramos")

    def test_cotacao_exige_itens_lgpd_e_cnpj_valido(self):
        base = {"organizacao": "X", "tipo": "empresa", "cidade": "Y", "uf": "BA", "modalidade": "direta", "prazo": "15",
                "responsavel": "Z", "email": "z@z.com", "telefone": "1", "aceite": "on"}
        self.client.post("/cotacao/", base)  # sem itens, sem linhas
        self.client.post("/cotacao/", dict(base, itens_livres="5 mesas", cnpj="11.111.111/1111-11"))  # CNPJ inválido
        self.client.post("/cotacao/", {k: v for k, v in dict(base, itens_livres="5 mesas").items() if k != "aceite"})
        self.assertEqual(Cotacao.objects.count(), 0)
        self.client.post("/cotacao/", dict(base, linhas=[Linha.objects.first().pk]))
        self.assertEqual(Cotacao.objects.count(), 1)

    def test_adesao_somente_em_ata_aberta(self):
        ata = self._ata()
        dados = {"orgao": "Prefeitura Teste", "cnpj": CNPJ_OK, "cidade": "C", "uf": "BA", "responsavel": "R",
                 "email": "r@r.gov.br", "telefone": "1", "aceite": "on"}
        self.client.post(ata.get_absolute_url(), dados)
        self.assertEqual(PedidoAdesao.objects.count(), 1)
        ata.vigencia_ata = timezone.localdate() - timedelta(days=1)
        ata.save()
        self.client.post(ata.get_absolute_url(), dados)
        self.assertEqual(PedidoAdesao.objects.count(), 1)
        self.assertNotIn(ata, Licitacao.atas_abertas())

    def test_licitacao_ics(self):
        lic = Licitacao.proximas().first()
        r = self.client.get(lic.get_absolute_url() + "sessao.ics")
        self.assertEqual(r["Content-Type"], "text/calendar; charset=utf-8")
        self.assertIn("BEGIN:VEVENT", r.content.decode())

    def test_cadastro_fornecedor_com_catalogo(self):
        d = Demanda.objects.first()
        arq = SimpleUploadedFile("catalogo.pdf", b"%PDF-1.4 teste", content_type="application/pdf")
        dados = {"razao_social": "Fábrica Teste LTDA", "cnpj": "63140219000106", "tipo": "fabricante",
                 "linhas": [Linha.objects.first().pk], "cidade": "Salvador", "uf": "BA", "contato": "Paulo",
                 "email": "p@f.com", "telefone": "71999990000", "catalogo": arq, "aceite": "on"}
        self.client.post(d.get_absolute_url(), dados)
        c = CadastroFornecedor.objects.get()
        self.assertEqual((c.demanda, c.cnpj, c.linhas.count()), (d, CNPJ_OK, 1))
        # CNPJ inválido não salva
        self.client.post("/fornecedores/", dict(dados, cnpj="12.345.678/0001-00", catalogo=""))
        self.assertEqual(CadastroFornecedor.objects.count(), 1)

    def test_certidao_vencida_sai_do_site(self):
        hoje = timezone.localdate()
        Documento.objects.create(titulo="CND Federal", categoria="habilitacao", link="https://exemplo.com/a.pdf",
                                 validade=hoje + timedelta(days=30))
        Documento.objects.create(titulo="CND Municipal vencida", categoria="habilitacao",
                                 link="https://exemplo.com/b.pdf", validade=hoje - timedelta(days=1))
        r = self.client.get("/compras-publicas/")
        self.assertContains(r, "CND Federal")
        self.assertNotContains(r, "CND Municipal vencida")
        self.assertEqual(Documento.vencendo(15).count(), 1)

    def test_compras_publicas_some_do_menu_quando_configurado(self):
        cfg = ConfiguracaoSite.carregar()
        cfg.publico_menu_auto, cfg.publico_home = True, "auto"
        cfg.save()
        self.assertContains(self.client.get("/"), 'href="/compras-publicas/" class=""')
        Licitacao.objects.update(publicado=False)
        r = self.client.get("/")
        self.assertNotContains(r, 'href="/compras-publicas/" class=""')
        self.assertNotContains(r, 'id="compras-publicas"')

    def test_catalogo_desligado(self):
        cfg = ConfiguracaoSite.carregar()
        cfg.catalogo_ativo = False
        cfg.save()
        r = self.client.get("/")
        self.assertNotContains(r, "data-add")
        self.assertNotContains(r, 'href="/catalogo/" class=""')

    def test_avisos_faixa_e_secao(self):
        r = self.client.get("/").content.decode()
        self.assertIn("data-faixa", r)
        self.assertIn("Ata de mobiliário aberta para adesão", r)
        Aviso.objects.update(fim=timezone.now() - timedelta(minutes=1))
        r = self.client.get("/").content.decode()
        self.assertNotIn("data-faixa", r)

    def test_contato_honeypot_e_etica(self):
        dados = {"nome": "A", "email": "a@a.com", "mensagem": "Olá"}
        self.client.post("/contato/", dict(dados, site_url="spam"))
        self.assertEqual(MensagemContato.objects.count(), 0)
        self.client.post("/contato/", dados)
        self.assertEqual(MensagemContato.objects.count(), 1)
        r = self.client.post("/canal-de-etica/", {"categoria": "fraude", "relato": "Teste", "anonima": "on",
                                                  "nome": "X"}, follow=True)
        d = Denuncia.objects.get()
        self.assertEqual(d.nome, "")
        self.assertContains(r, d.protocolo)

    def test_painel_e_visao_geral(self):
        self.client.login(username="admin", password="senha-teste-123")
        r = self.client.get("/painel/")
        self.assertContains(r, "Cotações novas")
        self.assertContains(r, "Alertas")
        for url in ["/painel/core/cotacao/", "/painel/core/produto/", "/painel/core/licitacao/", "/painel/core/documento/",
                    "/painel/core/linha/", "/painel/core/cadastrofornecedor/", "/painel/core/configuracaosite/1/change/",
                    "/painel/core/produto/add/", "/painel/core/licitacao/add/"]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_exportacao_csv_de_itens(self):
        p = Produto.objects.first()
        self.client.post("/cotacao/lista/adicionar/", {"produto": p.pk, "qtd": 4})
        self.client.post("/cotacao/", {"organizacao": "E", "tipo": "empresa", "cidade": "C", "uf": "BA",
                                       "modalidade": "direta", "prazo": "15", "responsavel": "R", "email": "r@r.com",
                                       "telefone": "1", "aceite": "on"})
        self.client.login(username="admin", password="senha-teste-123")
        r = self.client.post("/painel/core/cotacao/", {"action": "exportar_itens",
                                                       "_selected_action": [Cotacao.objects.get().pk]})
        self.assertEqual(r["Content-Type"], "text/csv; charset=utf-8")
        self.assertIn(p.nome, r.content.decode("utf-8-sig"))
