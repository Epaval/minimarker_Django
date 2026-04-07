# usuarios/forms.py (actualizar/crear)
from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, PasswordResetForm
from django.utils.translation import gettext_lazy as _
from .models import Empleado

class EmpleadoAuthenticationForm(AuthenticationForm):
    """
    Formulario de login personalizado que acepta ficha, username o email.
    """
    
    username = forms.CharField(
        label=_("Ficha, Usuario o Email"),
        widget=forms.TextInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': 'Ej: CAJ001, julio.perez o julio@minimarket.com',
            'autofocus': True,
            'autocomplete': 'username'
        }),
        max_length=150
    )
    
    password = forms.CharField(
        label=_("Contraseña"),
        widget=forms.PasswordInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': '••••••••',
            'autocomplete': 'current-password'
        })
    )
    
    remember = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label=_("Recordar sesión")
    )
    
    def confirm_login_allowed(self, user):
        """Validaciones adicionales antes de permitir el login"""
        if not user.activo:
            raise forms.ValidationError(
                _("Esta cuenta ha sido desactivada. Contacte al administrador."),
                code='inactive',
            )
        
        # Validar que tenga al menos un rol asignado (opcional)
        if not user.groups.exists() and not user.is_superuser:
            raise forms.ValidationError(
                _("No tiene permisos asignados. Contacte al administrador."),
                code='no_permissions',
            )
        
        super().confirm_login_allowed(user)
    
    def clean(self):
        """Limpieza y validación adicional"""
        cleaned_data = super().clean()
        username = cleaned_data.get('username')
        
        # Normalizar ficha si parece ser una (ej: CAJ001)
        if username and username.isalnum() and len(username) <= 20:
            cleaned_data['username'] = username.upper().strip()
        
        return cleaned_data


class EmpleadoPasswordChangeForm(PasswordChangeForm):
    """Formulario para cambiar contraseña con validaciones extra"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Personalizar widgets
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})


class EmpleadoPasswordResetForm(PasswordResetForm):
    """Formulario para recuperación de contraseña"""
    
    email = forms.EmailField(
        label=_("Email registrado"),
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'ejemplo@minimarket.com',
            'autocomplete': 'email'
        })
    )
