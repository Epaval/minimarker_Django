# ventas/forms.py
from django import forms
from django.utils import timezone
from .models import Cliente, Caja, Factura, DetalleFactura, SesionCaja, Producto


class ClienteForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = [
            'tipo_documento', 'documento', 'nombre', 'apellido',
            'telefono', 'email', 'direccion'
        ]
        widgets = {
            'tipo_documento': forms.Select(attrs={'class': 'form-select'}),
            'documento': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '12345678',
                'maxlength': '20'
            }),
            'nombre': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre o Razón Social'
            }),
            'apellido': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Apellido (opcional)'
            }),
            'telefono': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '0412-1234567',
                'pattern': '[0-9\-]{7,15}'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'email@ejemplo.com'
            }),
            'direccion': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Dirección',
                'maxlength': '100'
            }),
        }
    
    def clean_documento(self):
        documento = self.cleaned_data.get('documento')
        tipo = self.cleaned_data.get('tipo_documento')
        
        if documento and Cliente.objects.filter(
            tipo_documento=tipo,
            documento=documento,
            activo=True
        ).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError(f'Ya existe un cliente con {tipo}-{documento}')
        
        return documento

class FacturaForm(forms.ModelForm):
    """Formulario base para facturas (cabecera)"""
    
    class Meta:
        model = Factura
        fields = ['cliente', 'caja', 'numero_control', 'observaciones']
        widgets = {
            'cliente': forms.Select(attrs={'class': 'form-control'}),
            'caja': forms.Select(attrs={'class': 'form-control'}),
            'numero_control': forms.TextInput(attrs={'class': 'form-control'}),
            'observaciones': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }


class DetalleFacturaForm(forms.Form):
    """Formulario para agregar productos a una factura"""
    
    producto = forms.ModelChoiceField(
        queryset=Producto.objects.filter(activo=True),
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    cantidad = forms.IntegerField(
        min_value=1,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'value': 1})
    )
    
    # Precio se obtiene del producto, pero se puede editar con permiso
    precio_unitario = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'})
    )
    
    def clean(self):
        cleaned_data = super().clean()
        producto = cleaned_data.get('producto')
        cantidad = cleaned_data.get('cantidad')
        
        if producto and cantidad:
            if producto.stock_actual < cantidad:
                raise forms.ValidationError(
                    f"Stock insuficiente. Disponible: {producto.stock_actual}"
                )
        return cleaned_data


class SesionCajaForm(forms.ModelForm):
    """Formulario para apertura/cierre de caja"""
    
    class Meta:
        model = SesionCaja
        fields = ['caja', 'monto_inicial']
        widgets = {
            'caja': forms.Select(attrs={'class': 'form-control'}),
            'monto_inicial': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'value': '0.00'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Solo mostrar cajas activas
        self.fields['caja'].queryset = Caja.objects.filter(activa=True)


class CierreCajaForm(forms.Form):
    """Formulario para cerrar sesión de caja"""
    
    monto_final_real = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'})
    )
    
    observaciones = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3})
    )