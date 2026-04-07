# inventario/validators.py
from django.core.exceptions import ValidationError
import re

def validar_codigo_barra(value):
    """
    Valida código de barra (EAN-13, EAN-8, o código interno)
    Formatos: 1234567890123, 12345678, INT-001, etc.
    """
    if not value:
        raise ValidationError('El código de barra es obligatorio')
    
    # Permitir códigos numéricos (EAN) o alfanuméricos (internos)
    patron = r'^[A-Za-z0-9\-]{3,50}$'
    if not re.match(patron, str(value)):
        raise ValidationError(
            'Código de barra inválido. Debe tener entre 3 y 50 caracteres alfanuméricos'
        )

def validar_precio(value):
    """
    Valida que el precio sea positivo y no exceda límites razonables
    """
    if value < 0:
        raise ValidationError('El precio no puede ser negativo')
    
    if value > 9999999.99:
        raise ValidationError('El precio excede el límite máximo permitido')

def validar_porcentaje_impuesto(value):
    """
    Valida que el porcentaje de impuesto esté entre 0 y 100
    """
    if value < 0 or value > 100:
        raise ValidationError('El porcentaje de impuesto debe estar entre 0 y 100')

def validar_cantidad(value):
    """
    Valida que la cantidad sea un entero positivo
    """
    if value < 0:
        raise ValidationError('La cantidad no puede ser negativa')