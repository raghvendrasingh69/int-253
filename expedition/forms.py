"""
Unit IV: Forms in Django.

ModelForm builds a form straight from a model, while ordinary Forms are used
for GET searches, contact messages and authentication. Every POST form in this
project is rendered with {% csrf_token %} and follows POST -> Redirect -> GET.
"""

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from .models import Asset, Cargo, Expedition


class DateInput(forms.DateInput):
    input_type = 'date'


class SearchForm(forms.Form):
    """Used with request.GET - no CSRF token is needed for a GET form."""

    q = forms.CharField(
        label='Search', required=False,
        widget=forms.TextInput(attrs={'placeholder': 'Name, tag or reference...', 'class': 'form-control'}),
    )
    status = forms.ChoiceField(label='Status', required=False, choices=[('', 'All statuses')])

    def __init__(self, *args, status_choices=None, **kwargs):
        super().__init__(*args, **kwargs)
        if status_choices is not None:
            self.fields['status'].choices = [('', 'All statuses'), *status_choices]


class AssetForm(forms.ModelForm):
    """Create and update an asset with custom field validation."""

    class Meta:
        model = Asset
        fields = [
            'name', 'tag', 'category', 'base_camp', 'expedition', 'assigned_to',
            'status', 'condition', 'purchase_date', 'value_usd', 'notes',
        ]
        widgets = {
            'purchase_date': DateInput(),
            'notes': forms.Textarea(attrs={'rows': 3}),
        }

    def clean_tag(self):
        tag = self.cleaned_data['tag'].strip().upper()
        if not tag.startswith('PX-'):
            raise forms.ValidationError('Asset tags must start with "PX-".')
        return tag

    def clean_value_usd(self):
        value = self.cleaned_data['value_usd']
        if value < 0:
            raise forms.ValidationError('Value cannot be negative.')
        return value


class ExpeditionForm(forms.ModelForm):
    class Meta:
        model = Expedition
        fields = [
            'name', 'code', 'destination', 'base_camp', 'start_date', 'end_date',
            'status', 'leader', 'description',
        ]
        widgets = {
            'start_date': DateInput(),
            'end_date': DateInput(),
            'description': forms.Textarea(attrs={'rows': 3}),
        }

    def clean_code(self):
        return self.cleaned_data['code'].strip().upper()


class CargoForm(forms.ModelForm):
    class Meta:
        model = Cargo
        fields = [
            'reference', 'expedition', 'description', 'origin', 'destination',
            'weight_kg', 'sender_name', 'status', 'eta',
        ]
        widgets = {'eta': DateInput()}

    def clean_weight_kg(self):
        weight = self.cleaned_data['weight_kg']
        if weight <= 0:
            raise forms.ValidationError('Weight must be greater than zero.')
        return weight


class ContactForm(forms.Form):
    name = forms.CharField(max_length=100)
    email = forms.EmailField()
    subject = forms.CharField(max_length=120)
    message = forms.CharField(widget=forms.Textarea(attrs={'rows': 5}))

    def clean_message(self):
        message = self.cleaned_data['message'].strip()
        if len(message) < 20:
            raise forms.ValidationError('Please write at least 20 characters.')
        return message


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name', 'password1', 'password2']

    def clean_email(self):
        email = self.cleaned_data['email']
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('That email address is already registered.')
        return email


class RememberLoginForm(AuthenticationForm):
    """Adds an optional "remember me" browser cookie to the normal login form."""

    remember_me = forms.BooleanField(required=False, label='Remember me on this device')
