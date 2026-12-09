import json
import re

from django import forms
from django.utils.translation import gettext_lazy as _

from services.models import Material, Service

from .models import Order
from .validators import ACCEPT_ATTR, validate_order_file

URL_RE = re.compile(r"(https?://|www\.)", re.I)


class OrderForm(forms.ModelForm):
    # Скрытое поле-ловушка для спам-ботов: человек его не видит и не заполняет.
    website = forms.CharField(required=False, widget=forms.TextInput(attrs={
        "tabindex": "-1", "autocomplete": "off", "class": "hp-field", "aria-hidden": "true",
    }))
    consent = forms.BooleanField(
        label=_("Согласен на обработку персональных данных"),
        required=True,
        error_messages={"required": _("Нужно согласие на обработку данных, чтобы мы могли связаться с вами.")},
    )
    service = forms.ModelChoiceField(
        queryset=Service.objects.filter(is_active=True), required=False, widget=forms.HiddenInput,
        to_field_name="slug",
    )

    class Meta:
        model = Order
        fields = ["name", "phone", "material", "quantity", "quantity_unit", "comment", "attachment", "service"]
        widgets = {
            "name": forms.TextInput(attrs={
                "placeholder": _("Как к вам обращаться"), "autocomplete": "name", "maxlength": 80,
            }),
            "phone": forms.TextInput(attrs={
                "placeholder": "+996 ___ ___ ___", "autocomplete": "tel", "inputmode": "tel",
                "type": "tel", "maxlength": 32,
            }),
            "quantity": forms.NumberInput(attrs={"placeholder": "12", "min": 1, "max": 100000}),
            "quantity_unit": forms.RadioSelect,
            "comment": forms.Textarea(attrs={
                "rows": 4, "maxlength": 2000,
                "placeholder": _("Размеры деталей, толщина и цвет материала, сроки, вопросы…"),
            }),
            "attachment": forms.FileInput(attrs={"accept": ACCEPT_ATTR}),
        }
        labels = {
            "name": _("Имя"),
            "phone": _("Номер телефона"),
            "material": _("Тип материала"),
            "quantity": _("Количество листов или деталей"),
            "comment": _("Комментарий"),
            "attachment": _("Чертёж или файл"),
        }
        error_messages = {
            "name": {"required": _("Укажите, как к вам обращаться.")},
            "phone": {"required": _("Укажите номер телефона для связи.")},
            "material": {"required": _("Выберите тип материала.")},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["material"].queryset = Material.objects.filter(is_active=True)
        self.fields["material"].required = True
        self.fields["material"].empty_label = _("Выберите материал")
        # Ключи для автоматического выбора материала по услуге (не зависят от языка)
        keys = {}
        for m in self.fields["material"].queryset:
            ru = (m.name_ru or m.name or "").lower()
            for key, needle in (("ldsp", "лдсп"), ("mdf", "мдф"), ("plit", "плит")):
                if needle in ru and key not in keys:
                    keys[key] = str(m.pk)
        self.fields["material"].widget.attrs["data-keys"] = json.dumps(keys)
        self.fields["quantity_unit"].choices = Order.Unit.choices
        self.fields["quantity_unit"].label = ""

    def clean_website(self):
        if self.cleaned_data.get("website"):
            raise forms.ValidationError(_("Заявка отклонена."))
        return ""

    def clean_name(self):
        name = " ".join(self.cleaned_data["name"].split())
        letters = [ch for ch in name if ch.isalpha()]
        if len(letters) < 2:
            raise forms.ValidationError(_("Имя должно содержать хотя бы две буквы."))
        if any(ch.isdigit() for ch in name) or URL_RE.search(name) or re.search(r"[<>{}\[\]@#$%^*=|\\/]", name):
            raise forms.ValidationError(_("Имя может содержать только буквы, пробелы, дефис и апостроф."))
        return name

    def clean_phone(self):
        phone = self.cleaned_data["phone"].strip()
        if not re.fullmatch(r"[+\d\s()\-.]+", phone):
            raise forms.ValidationError(_("Номер может содержать только цифры, пробелы, скобки, дефис и знак +."))
        digits = re.sub(r"\D", "", phone)
        if not 9 <= len(digits) <= 15:
            raise forms.ValidationError(_("Проверьте номер телефона: в нём должно быть от 9 до 15 цифр."))
        return phone

    def clean_quantity(self):
        qty = self.cleaned_data.get("quantity")
        if qty is not None and not 1 <= qty <= 100000:
            raise forms.ValidationError(_("Укажите количество от 1 до 100 000."))
        return qty

    def clean_comment(self):
        comment = self.cleaned_data.get("comment", "").strip()
        if len(comment) > 2000:
            raise forms.ValidationError(_("Комментарий слишком длинный (максимум 2000 символов)."))
        if len(URL_RE.findall(comment)) > 3:
            raise forms.ValidationError(_("Слишком много ссылок в комментарии."))
        return comment

    def clean_attachment(self):
        f = self.cleaned_data.get("attachment")
        if f and hasattr(f, "size") and not getattr(f, "_committed", False):
            validate_order_file(f)
        return f

    def save(self, commit=True):
        order = super().save(commit=False)
        f = self.cleaned_data.get("attachment")
        if f and hasattr(f, "name"):
            order.attachment_name = f.name[:255]
        if commit:
            order.save()
        return order
