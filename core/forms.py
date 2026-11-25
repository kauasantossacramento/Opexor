from django import forms

from .models import (CadastroFornecedor, Cotacao, Denuncia, Linha, MensagemContato, PedidoAdesao)
from .validators import cnpj_valido

MAX_ARQ = 10 * 1024 * 1024
LGPD = "Autorizo a Opexor a usar estes dados para responder a esta solicitação, conforme a LGPD."
FONE = {"placeholder": "(77) 90000-0000", "autocomplete": "tel", "inputmode": "tel"}
CNPJ = {"placeholder": "00.000.000/0000-00", "inputmode": "numeric", "data-cnpj": "", "maxlength": "18"}


class HoneypotMixin(forms.Form):
    """Campo invisível: robôs preenchem, pessoas não."""

    site_url = forms.CharField(required=False, widget=forms.TextInput(attrs={
        "tabindex": "-1", "autocomplete": "off", "class": "hp"}))

    def clean_site_url(self):
        if self.cleaned_data.get("site_url"):
            raise forms.ValidationError("Envio inválido.")
        return ""


class ContatoForm(HoneypotMixin, forms.ModelForm):
    class Meta:
        model = MensagemContato
        fields = ["nome", "email", "telefone", "assunto", "mensagem"]
        widgets = {
            "nome": forms.TextInput(attrs={"placeholder": "Seu nome", "autocomplete": "name"}),
            "email": forms.EmailInput(attrs={"placeholder": "seu@email.com", "autocomplete": "email"}),
            "telefone": forms.TextInput(attrs=FONE),
            "assunto": forms.TextInput(attrs={"placeholder": "Ex.: cotação, parceria, compras públicas"}),
            "mensagem": forms.Textarea(attrs={"placeholder": "Escreva sua mensagem…", "rows": 5}),
        }


class CotacaoForm(HoneypotMixin, forms.ModelForm):
    aceite = forms.BooleanField(label=LGPD, required=True)

    class Meta:
        model = Cotacao
        fields = ["organizacao", "cnpj", "tipo", "cidade", "uf", "linhas", "itens_livres", "modalidade", "prazo",
                  "responsavel", "cargo", "email", "telefone", "mensagem"]
        widgets = {
            "organizacao": forms.TextInput(attrs={"placeholder": "Nome da empresa ou órgão",
                                                  "autocomplete": "organization"}),
            "cnpj": forms.TextInput(attrs=CNPJ),
            "cidade": forms.TextInput(attrs={"placeholder": "Cidade de entrega", "autocomplete": "address-level2"}),
            "linhas": forms.CheckboxSelectMultiple,
            "tipo": forms.RadioSelect,
            "modalidade": forms.RadioSelect,
            "prazo": forms.RadioSelect,
            "itens_livres": forms.Textarea(attrs={"rows": 4, "placeholder": "Ex.: 40 cadeiras giratórias com braço\n"
                                                  "10 notebooks i5, 16 GB, SSD 512 GB"}),
            "responsavel": forms.TextInput(attrs={"placeholder": "Seu nome", "autocomplete": "name"}),
            "cargo": forms.TextInput(attrs={"placeholder": "Ex.: compras, almoxarifado, licitações",
                                            "autocomplete": "organization-title"}),
            "email": forms.EmailInput(attrs={"placeholder": "compras@empresa.com.br", "autocomplete": "email"}),
            "telefone": forms.TextInput(attrs=FONE),
            "mensagem": forms.Textarea(attrs={"rows": 3, "placeholder": "Endereço de entrega, condições de "
                                              "pagamento, marcas de referência… (opcional)"}),
        }

    def __init__(self, *args, tem_itens=False, **kwargs):
        self.tem_itens = tem_itens
        super().__init__(*args, **kwargs)
        self.fields["linhas"].queryset = Linha.objects.filter(ativo=True)

    def clean(self):
        data = super().clean()
        if not self.tem_itens and not (data.get("itens_livres") or "").strip() and not data.get("linhas"):
            raise forms.ValidationError("Adicione produtos do catálogo, descreva os itens ou escolha ao menos "
                                        "uma linha de interesse.")
        return data


class AcompanharForm(forms.Form):
    protocolo = forms.CharField(max_length=20, widget=forms.TextInput(attrs={"placeholder": "COT-2611-A1B2"}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={"placeholder": "E-mail usado no pedido"}))


class PedidoAdesaoForm(HoneypotMixin, forms.ModelForm):
    aceite = forms.BooleanField(label=LGPD, required=True)

    class Meta:
        model = PedidoAdesao
        fields = ["orgao", "cnpj", "cidade", "uf", "responsavel", "cargo", "email", "telefone", "itens"]
        widgets = {
            "orgao": forms.TextInput(attrs={"placeholder": "Ex.: Prefeitura Municipal de…"}),
            "cnpj": forms.TextInput(attrs=CNPJ),
            "responsavel": forms.TextInput(attrs={"placeholder": "Nome completo", "autocomplete": "name"}),
            "cargo": forms.TextInput(attrs={"placeholder": "Ex.: setor de compras"}),
            "email": forms.EmailInput(attrs={"placeholder": "compras@orgao.gov.br", "autocomplete": "email"}),
            "telefone": forms.TextInput(attrs=FONE),
            "itens": forms.Textarea(attrs={"rows": 3, "placeholder": "Itens da ata e quantidades pretendidas"}),
        }


class CadastroFornecedorForm(HoneypotMixin, forms.ModelForm):
    aceite = forms.BooleanField(
        label="Autorizo a Opexor a manter estes dados no cadastro de fornecedores (LGPD).", required=True)

    class Meta:
        model = CadastroFornecedor
        fields = ["demanda", "razao_social", "cnpj", "tipo", "linhas", "marcas", "cidade", "uf", "contato", "email",
                  "telefone", "site", "catalogo", "mensagem"]
        widgets = {
            "razao_social": forms.TextInput(attrs={"placeholder": "Razão social", "autocomplete": "organization"}),
            "cnpj": forms.TextInput(attrs=CNPJ),
            "linhas": forms.CheckboxSelectMultiple,
            "marcas": forms.TextInput(attrs={"placeholder": "Opcional"}),
            "cidade": forms.TextInput(attrs={"placeholder": "Cidade"}),
            "contato": forms.TextInput(attrs={"placeholder": "Nome de quem atende", "autocomplete": "name"}),
            "email": forms.EmailInput(attrs={"placeholder": "comercial@empresa.com.br", "autocomplete": "email"}),
            "telefone": forms.TextInput(attrs=FONE),
            "site": forms.URLInput(attrs={"placeholder": "https://"}),
            "mensagem": forms.Textarea(attrs={"rows": 3, "placeholder": "Prazos de entrega, pedido mínimo, "
                                              "condições comerciais… (opcional)"}),
            "catalogo": forms.ClearableFileInput(attrs={"accept": ".pdf,.xls,.xlsx,.ods,.csv,.doc,.docx,.zip"}),
        }

    def __init__(self, *args, demandas=None, **kwargs):
        super().__init__(*args, **kwargs)
        if demandas is not None:
            self.fields["demanda"].queryset = demandas
        self.fields["demanda"].required = False
        self.fields["demanda"].empty_label = "Cadastro geral de fornecedores"
        self.fields["linhas"].queryset = Linha.objects.filter(ativo=True, tipo="produto")

    def clean_catalogo(self):
        arq = self.cleaned_data.get("catalogo")
        if arq and arq.size > MAX_ARQ:
            raise forms.ValidationError("O arquivo deve ter no máximo 10 MB.")
        return arq

    def clean_cnpj(self):
        cnpj = self.cleaned_data["cnpj"]
        if not cnpj_valido(cnpj):
            raise forms.ValidationError("CNPJ inválido. Confira os números.")
        return cnpj


class DenunciaForm(HoneypotMixin, forms.ModelForm):
    class Meta:
        model = Denuncia
        fields = ["categoria", "relato", "anonima", "nome", "contato"]
        widgets = {
            "relato": forms.Textarea(attrs={"rows": 6, "placeholder": "Descreva o ocorrido com o máximo de "
                                            "detalhes: o quê, onde, quando e quem."}),
            "nome": forms.TextInput(attrs={"placeholder": "Seu nome (opcional)"}),
            "contato": forms.TextInput(attrs={"placeholder": "E-mail ou telefone (opcional)"}),
        }
        labels = {"anonima": "Quero fazer o relato de forma anônima"}

    def clean(self):
        data = super().clean()
        if data.get("anonima"):
            data["nome"] = ""
            data["contato"] = ""
        return data


class ProtocoloForm(forms.Form):
    protocolo = forms.CharField(max_length=20, widget=forms.TextInput(attrs={"placeholder": "Ex.: 202611-A1B2C3"}))
