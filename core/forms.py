from django import forms
from django.forms import inlineformset_factory

from .models import Candidatura, Cotacao, Denuncia, Fornecedor, ItemCotacao, MensagemContato, Solucao

MAX_ARQUIVO = 8 * 1024 * 1024
MAX_CV = 5 * 1024 * 1024


class HoneypotMixin(forms.Form):
    """Campo invisível: robôs preenchem, pessoas não."""

    site_url = forms.CharField(required=False, widget=forms.TextInput(attrs={
        "tabindex": "-1", "autocomplete": "off", "class": "hp", "aria-hidden": "true"}))

    def clean_site_url(self):
        if self.cleaned_data.get("site_url"):
            raise forms.ValidationError("Envio inválido.")
        return ""


def _limite(arquivo, maximo, rotulo):
    if arquivo and getattr(arquivo, "size", 0) > maximo:
        raise forms.ValidationError(f"O arquivo deve ter no máximo {maximo // (1024 * 1024)} MB ({rotulo}).")
    return arquivo


class LGPDMixin(forms.Form):
    aceite = forms.BooleanField(
        label="Concordo com o uso dos meus dados para retorno deste contato, conforme a Política de Privacidade (LGPD).",
        required=True)


class ContatoForm(HoneypotMixin, LGPDMixin, forms.ModelForm):
    class Meta:
        model = MensagemContato
        fields = ["nome", "email", "telefone", "empresa", "assunto", "mensagem"]
        widgets = {
            "nome": forms.TextInput(attrs={"placeholder": "Seu nome", "autocomplete": "name"}),
            "email": forms.EmailInput(attrs={"placeholder": "voce@empresa.com.br", "autocomplete": "email"}),
            "telefone": forms.TextInput(attrs={"placeholder": "(00) 00000-0000", "autocomplete": "tel",
                                               "data-mask": "tel", "inputmode": "tel"}),
            "empresa": forms.TextInput(attrs={"placeholder": "Empresa ou órgão", "autocomplete": "organization"}),
            "mensagem": forms.Textarea(attrs={"placeholder": "Como podemos ajudar?", "rows": 5}),
        }


class CotacaoForm(HoneypotMixin, LGPDMixin, forms.ModelForm):
    class Meta:
        model = Cotacao
        fields = ["tipo_cliente", "cnpj", "organizacao", "nome", "email", "telefone", "cidade", "uf",
                  "prazo_desejado", "processo", "observacoes", "anexo"]
        widgets = {
            "tipo_cliente": forms.RadioSelect,
            "cnpj": forms.TextInput(attrs={"placeholder": "00.000.000/0000-00", "data-mask": "cnpj",
                                           "data-cnpj-lookup": "1", "autocomplete": "off"}),
            "organizacao": forms.TextInput(attrs={"placeholder": "Razão social ou nome do órgão",
                                                  "autocomplete": "organization", "data-cnpj-fill": "razao"}),
            "nome": forms.TextInput(attrs={"placeholder": "Quem devemos procurar", "autocomplete": "name"}),
            "email": forms.EmailInput(attrs={"placeholder": "voce@empresa.com.br", "autocomplete": "email"}),
            "telefone": forms.TextInput(attrs={"placeholder": "(00) 00000-0000", "autocomplete": "tel",
                                               "data-mask": "tel", "inputmode": "tel"}),
            "cidade": forms.TextInput(attrs={"placeholder": "Cidade de entrega", "data-cnpj-fill": "cidade"}),
            "uf": forms.Select(attrs={"data-cnpj-fill": "uf"}),
            "prazo_desejado": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "processo": forms.TextInput(attrs={"placeholder": "Ex.: Pregão Eletrônico 12/2026"}),
            "observacoes": forms.Textarea(attrs={"rows": 4, "placeholder": "Marcas de referência, local de entrega, "
                                                                          "condições de pagamento, dúvidas…"}),
            "anexo": forms.ClearableFileInput(attrs={"accept": ".pdf,.doc,.docx,.odt,.xls,.xlsx,.ods,.csv,.jpg,.jpeg,.png"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["uf"].choices = [("", "UF")] + list(self.fields["uf"].choices)[1:]

    def clean_anexo(self):
        return _limite(self.cleaned_data.get("anexo"), MAX_ARQUIVO, "anexo")

    def clean(self):
        data = super().clean()
        if data.get("tipo_cliente") in ("orgao", "empresa") and not data.get("organizacao"):
            self.add_error("organizacao", "Informe o nome da empresa ou do órgão.")
        return data


class ItemCotacaoForm(forms.ModelForm):
    class Meta:
        model = ItemCotacao
        fields = ["descricao", "quantidade", "unidade", "solucao"]
        widgets = {
            "descricao": forms.TextInput(attrs={"placeholder": "Ex.: Papel A4 75g, caixa com 10 resmas"}),
            "quantidade": forms.NumberInput(attrs={"min": "0.01", "step": "any", "inputmode": "decimal"}),
            "solucao": forms.HiddenInput,
        }


class BaseItensFormSet(forms.BaseInlineFormSet):
    def clean(self):
        super().clean()
        validos = [f for f in self.forms if f.cleaned_data and not f.cleaned_data.get("DELETE")
                   and f.cleaned_data.get("descricao")]
        if not validos:
            raise forms.ValidationError("Adicione pelo menos um item à cotação.")


ItensFormSet = inlineformset_factory(
    Cotacao, ItemCotacao, form=ItemCotacaoForm, formset=BaseItensFormSet,
    extra=1, max_num=80, validate_max=True, can_delete=True)


class ProtocoloForm(forms.Form):
    protocolo = forms.CharField(max_length=20, widget=forms.TextInput(
        attrs={"placeholder": "Ex.: OPX-2611-A1B2C3", "autocomplete": "off"}))
    email = forms.EmailField(required=False, widget=forms.EmailInput(
        attrs={"placeholder": "E-mail usado na cotação"}))


class FornecedorForm(HoneypotMixin, LGPDMixin, forms.ModelForm):
    class Meta:
        model = Fornecedor
        fields = ["cnpj", "razao_social", "tipo", "contato", "cargo", "email", "telefone", "cidade", "uf",
                  "site", "linhas", "catalogo", "mensagem"]
        widgets = {
            "cnpj": forms.TextInput(attrs={"placeholder": "00.000.000/0000-00", "data-mask": "cnpj",
                                           "data-cnpj-lookup": "1", "autocomplete": "off"}),
            "razao_social": forms.TextInput(attrs={"placeholder": "Razão social", "data-cnpj-fill": "razao"}),
            "contato": forms.TextInput(attrs={"placeholder": "Nome completo", "autocomplete": "name"}),
            "cargo": forms.TextInput(attrs={"placeholder": "Ex.: Gerente comercial"}),
            "email": forms.EmailInput(attrs={"placeholder": "comercial@empresa.com.br", "autocomplete": "email"}),
            "telefone": forms.TextInput(attrs={"placeholder": "(00) 00000-0000", "data-mask": "tel",
                                               "inputmode": "tel", "autocomplete": "tel"}),
            "cidade": forms.TextInput(attrs={"data-cnpj-fill": "cidade"}),
            "uf": forms.Select(attrs={"data-cnpj-fill": "uf"}),
            "site": forms.URLInput(attrs={"placeholder": "https://"}),
            "linhas": forms.CheckboxSelectMultiple,
            "catalogo": forms.ClearableFileInput(attrs={"accept": ".pdf,.xls,.xlsx,.ods,.csv,.doc,.docx,.jpg,.png"}),
            "mensagem": forms.Textarea(attrs={"rows": 4, "placeholder": "Marcas que representa, prazos, "
                                                                        "regiões atendidas, diferenciais…"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["linhas"].queryset = Solucao.objects.filter(ativo=True)
        self.fields["uf"].choices = [("", "UF")] + list(self.fields["uf"].choices)[1:]

    def clean_catalogo(self):
        return _limite(self.cleaned_data.get("catalogo"), MAX_ARQUIVO, "catálogo")


class CandidaturaForm(HoneypotMixin, forms.ModelForm):
    aceite = forms.BooleanField(
        label="Autorizo o uso dos meus dados para fins de recrutamento (LGPD).", required=True)

    class Meta:
        model = Candidatura
        fields = ["vaga", "nome", "email", "telefone", "cidade", "linkedin", "curriculo", "mensagem"]
        widgets = {
            "nome": forms.TextInput(attrs={"placeholder": "Nome completo", "autocomplete": "name"}),
            "email": forms.EmailInput(attrs={"placeholder": "E-mail", "autocomplete": "email"}),
            "telefone": forms.TextInput(attrs={"placeholder": "(00) 00000-0000", "autocomplete": "tel",
                                               "data-mask": "tel", "inputmode": "tel"}),
            "cidade": forms.TextInput(attrs={"placeholder": "Cidade onde mora"}),
            "linkedin": forms.URLInput(attrs={"placeholder": "https://linkedin.com/in/…"}),
            "mensagem": forms.Textarea(attrs={"placeholder": "Conte um pouco sobre sua experiência (opcional)",
                                              "rows": 4}),
            "curriculo": forms.ClearableFileInput(attrs={"accept": ".pdf,.doc,.docx,.odt"}),
        }

    def __init__(self, *args, vagas=None, **kwargs):
        super().__init__(*args, **kwargs)
        if vagas is not None:
            self.fields["vaga"].queryset = vagas
        self.fields["vaga"].required = False
        self.fields["vaga"].empty_label = "Banco de talentos (qualquer vaga)"

    def clean_curriculo(self):
        return _limite(self.cleaned_data.get("curriculo"), MAX_CV, "currículo")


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


class ConsultaEticaForm(forms.Form):
    protocolo = forms.CharField(max_length=20, widget=forms.TextInput(attrs={"placeholder": "Ex.: ET-2611-A1B2C3"}))
