# usuarios/validators.py
from django.core.exceptions import ValidationError
import re

def validar_ci(value):
    """
    Valida Cédula o RIF venezolano
    Formato: V-12345678, E-12345678, J-123456789, G-123456789
    """
    patron = r'^[VEJG]-?\d{8,9}$'
    if not re.match(patron, str(value).upper()):
        raise ValidationError(
            'CI/RIF inválido. Formato esperado: V-12345678, E-12345678, J-123456789 o G-123456789'
        )

def validar_ficha(value):
    """
    Valida ficha de empleado (código interno de la empresa)
    Formato: Letras y/o números, 3-20 caracteres
    """
    patron = r'^[A-Za-z0-9]{3,20}$'
    if not re.match(patron, str(value)):
        raise ValidationError(
            'Ficha inválida. Debe tener entre 3 y 20 caracteres alfanuméricos'
        )

def validar_telefono_venezuela(value):
    """
    Valida teléfono venezolano
    Formatos: 0412-1234567, 04141234567, +58-412-1234567, 0212-1234567
    """
    patron = r'^(\+58)?[- ]?0?[4|2]\d{2}[- ]?\d{7}$'
    if not re.match(patron, str(value)):
        raise ValidationError(
            'Teléfono inválido. Formato esperado: 0412-1234567, 0212-1234567 o +58-412-1234567'
        )