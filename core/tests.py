import shutil
import tempfile

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings

from .models import Aviso, Candidatura, Cotacao, Denuncia, Fornecedor, MensagemContato, Solucao, Vaga
from .validators import cnpj_valido

MEDIA, PRIV = tempfile.mkdtemp(), tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=MEDIA, PRIVATE_ROOT=PRIV)
class SiteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("popular_site", verbosity=0)
        User.objects.create_superuser("admin", "a@a.com", "senha-teste-123")

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)
        shutil.rmtree(PRIV, ignore_errors=True)

    def _cotacao(self, **extra):
        dados = {"tipo_cliente": "empresa", "organizacao": "ACME", "cnpj": "63.140.219/0001-06", "nome": "Ana",
                 "email": "ana@acme.com", "telefone": "77999999999", "aceite": "on",
                 "itens-TOTAL_FORMS": "2", "itens-INITIAL_FORMS": "0", "itens-MIN_NUM_FORMS": "0",
                 "itens-MAX_NUM_FORMS": "80",
                 "itens-0-descricao": "Papel A4", "itens-0-quantidade": "10", "itens-0-unidade": "cx",
                 "itens-1-descricao": "", "itens-1-quantidade": "1", "itens-1-unidade": "un"}
        dados.update(extra)
        return self.client.post("/cotacao/", dados, follow=True)

    def test_cnpj(self):
        self.assertTrue(cnpj_valido("63.140.219/0001-06"))
        self.assertTrue(cnpj_valido("12.ABC.345/01DE-35"))  # exemplo oficial alfanumérico
        self.assertFalse(cnpj_valido("11.111.111/1111-11"))

    def test_paginas_publicas(self):
        urls = ["/", "/sobre/", "/solucoes/", Solucao.objects.first().get_absolute_url(), "/setor-publico/",
                "/cotacao/", "/cotacao/acompanhar/", "/seja-fornecedor/", "/carreiras/",
                Vaga.objects.first().get_absolute_url(), "/noticias/", "/noticias/?categoria=gestao", "/contato/",
                "/canal-de-etica/", "/privacidade/", "/sitemap.xml", "/robots.txt"]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.get("/nao-existe/").status_code, 404)

    def test_seo(self):
        r = self.client.get("/")
        self.assertContains(r, 'application/ld+json')
        self.assertContains(r, '<link rel="canonical"')
        self.assertContains(r, "63.140.219/0001-06")
        self.assertContains(self.client.get("/sitemap.xml"), "/solucoes/")
        self.assertContains(r, "KS Tec")

    def test_cotacao_completa_e_acompanhamento(self):
        r = self._cotacao()
        c = Cotacao.objects.get()
        self.assertEqual(c.itens.count(), 1)
        self.assertContains(r, c.protocolo)
        r = self.client.get(f"/cotacao/acompanhar/?protocolo={c.protocolo}")
        self.assertContains(r, "Recebida")
        self.assertNotContains(r, "Papel A4")  # itens só com o e-mail
        r = self.client.get(f"/cotacao/acompanhar/?protocolo={c.protocolo}&email=ana@acme.com")
        self.assertContains(r, "Papel A4")

    def test_cotacao_sem_itens_ou_cnpj_invalido(self):
        self._cotacao(**{"itens-0-descricao": ""})
        self._cotacao(cnpj="11.222.333/0001-00")
        self.assertEqual(Cotacao.objects.count(), 0)

    def test_fornecedor_e_anexo_privado(self):
        cat = SimpleUploadedFile("tabela.pdf", b"%PDF-1.4 x", content_type="application/pdf")
        self.client.post("/seja-fornecedor/", {
            "cnpj": "12.ABC.345/01DE-35", "razao_social": "Forn", "tipo": "distribuidor", "contato": "Zé",
            "email": "z@f.com", "telefone": "7733333333", "cidade": "VCA", "uf": "BA", "aceite": "on",
            "linhas": [Solucao.objects.first().pk], "catalogo": cat})
        f = Fornecedor.objects.get()
        url = f.catalogo.url
        self.assertTrue(url.startswith("/painel/arquivos/"))
        self.assertEqual(self.client.get(url).status_code, 302)  # anônimo → login
        self.client.login(username="admin", password="senha-teste-123")
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_contato_honeypot_e_lgpd(self):
        base = {"nome": "Ana", "email": "a@a.com", "assunto": "comercial", "mensagem": "Olá"}
        self.client.post("/contato/", base)  # sem aceite
        self.client.post("/contato/", dict(base, aceite="on", site_url="spam"))
        self.assertEqual(MensagemContato.objects.count(), 0)
        self.client.post("/contato/", dict(base, aceite="on"))
        self.assertEqual(MensagemContato.objects.count(), 1)

    def test_candidatura(self):
        v = Vaga.objects.first()
        cv = SimpleUploadedFile("cv.pdf", b"%PDF-1.4 teste", content_type="application/pdf")
        r = self.client.post(v.get_absolute_url(), {"vaga": v.pk, "nome": "Maria", "email": "m@m.com",
                                                    "telefone": "77999999999", "curriculo": cv, "aceite": "on"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Candidatura.objects.get().vaga, v)

    def test_avisos(self):
        self.assertContains(self.client.get("/"), "data-modal=")
        self.assertContains(self.client.get("/setor-publico/"), "Precisa de um documento atualizado?")
        self.assertNotContains(self.client.get("/contato/"), "Precisa de um documento atualizado?")
        Aviso.objects.filter(formato="modal").update(ativo=False)
        self.assertNotContains(self.client.get("/"), "data-modal=")

    def test_etica_anonima(self):
        r = self.client.post("/canal-de-etica/", {"categoria": "conduta", "relato": "Relato", "anonima": "on",
                                                  "nome": "Não salvar"}, follow=True)
        d = Denuncia.objects.get()
        self.assertEqual(d.nome, "")
        self.assertContains(r, d.protocolo)

    def test_painel(self):
        self.client.login(username="admin", password="senha-teste-123")
        for url in ["/painel/", "/painel/core/cotacao/", "/painel/core/fornecedor/", "/painel/core/solucao/",
                    "/painel/core/solucao/1/change/", "/painel/core/secao/", "/painel/core/secao/1/change/",
                    "/painel/core/aviso/add/", "/painel/core/documento/", "/painel/core/configuracaosite/1/change/",
                    "/painel/core/noticia/add/", "/painel/core/vaga/", "/painel/core/etapa/", "/painel/core/denuncia/"]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)
        self.assertContains(self.client.get("/painel/"), "KS Tec")
