# ventas/validators.py
from django.core.exceptions import ValidationError
import re

def validar_documento_cliente(value):
    """
    Valida CI o RIF de cliente venezolano
    Formato: V-12345678, E-12345678, J-123456789, G-123456789
    """
    patron = r'^[VEJG]-?\d{8,9}$'
    if not re.match(patron, str(value).upper()):
        raise ValidationError(
            'Documento inválido. Formato: V-12345678, E-12345678, J-123456789 o G-123456789'
        )

def validar_telefono_venezuela(value):
    """Valida teléfono venezolano"""
    patron = r'^(\+58)?[- ]?0?[4|2]\d{2}[- ]?\d{7}$'
    if not re.match(patron, str(value)):
        raise ValidationError(
            'Teléfono inválido. Formato: 0412-1234567, 0212-1234567 o +58-412-1234567'
        )

def validar_numero_fiscal(value):
    """
    Valida número de factura fiscal venezolano
    Formato: T00-00000001 (Tipo-Serie-Número)
    """
    patron = r'^[A-Z]{1,2}-\d{8}$'
    if not re.match(patron, str(value).upper()):
        raise ValidationError(
            'Número fiscal inválido. Formato: T00-00000001'
        )

def validar_numero_control(value):
    """Valida número de control fiscal (8-12 dígitos)"""
    if not str(value).isdigit() or len(str(value)) < 8 or len(str(value)) > 12:
        raise ValidationError('Número de control debe tener entre 8 y 12 dígitos')

def validar_monto_monetario(value):
    """Valida que los montos sean positivos y dentro de límites razonables"""
    if value < 0:
        raise ValidationError('El monto no puede ser negativo')
    if value > 99999999.99:
        raise ValidationError('El monto excede el límite permitido')