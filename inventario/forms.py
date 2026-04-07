# inventario/forms.py
from django import forms
from .models import Producto, Categoria, MovimientoInventario, Proveedor, Compra

class ProductoForm(forms.ModelForm):
    """Formulario para crear/editar productos"""
    
    class Meta:
        model = Producto
        fields = [
            'codigo_barra', 'descripcion', 'categoria',
            'costo', 'precio_venta', 'impuesto_porcentaje', 'es_exento',
            'stock_actual', 'stock_minimo', 'stock_maximo',
            'ubicacion', 'activo'
        ]
        widgets = {
            'codigo_barra': forms.TextInput(attrs={'class': 'form-control', 'autofocus': True}),
            'descripcion': forms.TextInput(attrs={'class': 'form-control'}),
            'categoria': forms.Select(attrs={'class': 'form-control'}),
            'costo': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'precio_venta': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'impuesto_porcentaje': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'es_exento': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'stock_actual': forms.NumberInput(attrs={'class': 'form-control'}),
            'stock_minimo': forms.NumberInput(attrs={'class': 'form-control'}),
            'stock_maximo': forms.NumberInput(attrs={'class': 'form-control'}),
            'ubicacion': forms.TextInput(attrs={'class': 'form-control'}),
            'activo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
    
    def clean_precio_venta(self):
        precio = self.cleaned_data.get('precio_venta')
        costo = self.cleaned_data.get('costo')
        
        if costo and precio and precio < costo:
            self.add_error('precio_venta', 'El precio de venta no puede ser menor al costo')
        
        return precio


class CategoriaForm(forms.ModelForm):
    """Formulario para categorías"""
    
    class Meta:
        model = Categoria
        fields = ['nombre', 'descripcion', 'activa']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'activa': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class MovimientoInventarioForm(forms.ModelForm):
    """Formulario para registrar movimientos de inventario"""
    
    class Meta:
        model = MovimientoInventario
        fields = ['producto', 'tipo', 'cantidad', 'referencia', 'observaciones']
        widgets = {
            'producto': forms.Select(attrs={'class': 'form-control'}),
            'tipo': forms.Select(attrs={'class': 'form-control'}),
            'cantidad': forms.NumberInput(attrs={'class': 'form-control'}),
            'referencia': forms.TextInput(attrs={'class': 'form-control'}),
            'observaciones': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class ProveedorForm(forms.ModelForm):
    """Formulario para proveedores"""
    
    class Meta:
        model = Proveedor
        fields = ['nombre', 'tipo_documento', 'documento', 'telefono', 'email', 'direccion', 'activo']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'tipo_documento': forms.Select(attrs={'class': 'form-control'}),
            'documento': forms.TextInput(attrs={'class': 'form-control'}),
            'telefono': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'direccion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'activo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class BusquedaProductoForm(forms.Form):
    """Formulario para buscar productos por código o descripción"""
    
    query = forms.CharField(
        label='Buscar producto',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Código de barra o descripción...',
            'autofocus': True
        })
    )
    
    categoria = forms.ModelChoiceField(
        queryset=Categoria.objects.filter(activa=True),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )