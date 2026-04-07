# ventas/management/commands/seed_data.py

import random
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group
from django.utils import timezone
from usuarios.models import Empleado
from ventas.models import Cliente, Caja, MetodoPago
from inventario.models import Producto, Categoria, Proveedor


class Command(BaseCommand):
    """
    Management command para insertar datos de prueba.
    Uso: python manage.py seed_data --cajeros 4 --clientes 20 --productos 60
    """
    
    help = 'Inserta datos de prueba: cajeros, clientes, productos y métodos de pago'

    def add_arguments(self, parser):
        parser.add_argument(
            '--cajeros',
            type=int,
            default=4,
            help='Número de cajeros a crear (default: 4)',
        )
        parser.add_argument(
            '--clientes',
            type=int,
            default=20,
            help='Número de clientes a crear (default: 20)',
        )
        parser.add_argument(
            '--productos',
            type=int,
            default=60,
            help='Número de productos a crear (default: 60)',
        )
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Eliminar datos existentes antes de insertar (CUIDADO)',
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('🌱 Iniciando seed de datos de prueba...'))
        
        num_cajeros = options['cajeros']
        num_clientes = options['clientes']
        num_productos = options['productos']
        password_default = 'epa12345'
        
        # =====================================================================
        # 🔧 PREPARACIÓN: Grupos
        # =====================================================================
        self.stdout.write(self.style.NOTICE('📦 Preparando grupos...'))
        grupo_cajero, _ = Group.objects.get_or_create(name='Cajero')
        grupo_admin, _ = Group.objects.get_or_create(name='Administracion')
        self.stdout.write(self.style.SUCCESS('  ✅ Grupos verificados'))
        
        # =====================================================================
        # 🔐 CREAR CAJEROS
        # =====================================================================
        self.stdout.write(self.style.NOTICE(f'👥 Creando {num_cajeros} cajeros...'))
        
        cajeros_data = [
            {'ficha': 'CAJ001', 'username': 'cajero01', 'nombre': 'Juan', 'apellido': 'Pérez', 'ci': 'V-12345678', 'telefono': '0412-1111111'},
            {'ficha': 'CAJ002', 'username': 'cajero02', 'nombre': 'María', 'apellido': 'González', 'ci': 'V-23456789', 'telefono': '0414-2222222'},
            {'ficha': 'CAJ003', 'username': 'cajero03', 'nombre': 'Carlos', 'apellido': 'Rodríguez', 'ci': 'V-34567890', 'telefono': '0416-3333333'},
            {'ficha': 'CAJ004', 'username': 'cajero04', 'nombre': 'Ana', 'apellido': 'Martínez', 'ci': 'V-45678901', 'telefono': '0424-4444444'},
        ]
        
        for i, data in enumerate(cajeros_data[:num_cajeros]):
            try:
                empleado, created = Empleado.objects.get_or_create(
                    ficha=data['ficha'],
                    defaults={
                        'username': data['username'],
                        'ci': data['ci'],
                        'tipo_documento': data['ci'].split('-')[0],
                        'telefono': data['telefono'],
                        'first_name': data['nombre'],
                        'last_name': data['apellido'],
                        'email': f"{data['username']}@minimarket.com",
                        'activo': True,
                        'sexo': 'M' if data['nombre'] in ['Juan', 'Carlos'] else 'F',
                    }
                )
                if created:
                    empleado.set_password(password_default)
                    empleado.save()
                    empleado.groups.add(grupo_cajero)
                    self.stdout.write(self.style.SUCCESS(f'  ✅ Cajero creado: {data["ficha"]} / {password_default}'))
                else:
                    empleado.set_password(password_default)
                    empleado.save()
                    self.stdout.write(f'  ℹ️  Cajero existente: {data["ficha"]} (contraseña actualizada)')
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'  ❌ Error creando cajero {data["ficha"]}: {e}'))
        
        # =====================================================================
        # 👥 CREAR CLIENTES
        # =====================================================================
        self.stdout.write(self.style.NOTICE(f'👤 Creando {num_clientes} clientes...'))
        
        nombres_masculinos = ['José', 'Carlos', 'Luis', 'Pedro', 'Miguel', 'Antonio', 'Manuel', 'Francisco', 'Rafael', 'Alberto']
        nombres_femeninos = ['María', 'Carmen', 'Ana', 'Isabel', 'Laura', 'Sofía', 'Valeria', 'Gabriela', 'Daniela', 'Patricia']
        apellidos = ['García', 'Rodríguez', 'González', 'Martínez', 'López', 'Pérez', 'Sánchez', 'Ramírez', 'Torres', 'Flores']
        
        for i in range(1, num_clientes + 1):
            try:
                es_empresa = random.random() < 0.2
                if es_empresa:
                    tipo_doc = random.choice(['J', 'G'])
                    documento = f'{random.randint(10000000, 99999999)}'
                    nombre = f'Empresa {random.choice(["Delta", "Sigma", "Omega", "Alpha", "Beta"])} C.A.'
                    apellido = ''
                    telefono = f'0212-{random.randint(1000000, 9999999)}'
                else:
                    tipo_doc = random.choice(['V', 'E'])
                    documento = f'{random.randint(10000000, 99999999)}'
                    nombre = random.choice(nombres_masculinos + nombres_femeninos)
                    apellido = random.choice(apellidos)
                    telefono = f'0{random.choice([412, 414, 416, 424, 426])}-{random.randint(1000000, 9999999)}'
                
                email = f"cliente{i}@email.com" if random.random() < 0.7 else ''
                direccion = f'Calle {random.randint(1, 50)} # {random.randint(1, 100)}, Urbanización {random.choice(["El Paraíso", "Los Palos Grandes", "Chacao", "Altamira", "La Castellana"])}'
                
                cliente, created = Cliente.objects.get_or_create(
                    tipo_documento=tipo_doc,
                    documento=documento,
                    defaults={
                        'nombre': nombre,
                        'apellido': apellido,
                        'telefono': telefono,
                        'email': email,
                        'direccion': direccion,
                        'activo': True,
                    }
                )
                
                if created:
                    self.stdout.write(f'  ✅ Cliente: {tipo_doc}-{documento} - {nombre}')
                else:
                    self.stdout.write(f'  ℹ️  Cliente existente: {tipo_doc}-{documento}')
                    
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'  ❌ Error creando cliente {i}: {e}'))
        
        # =====================================================================
        # 📦 CREAR CATEGORÍAS
        # =====================================================================
        self.stdout.write(self.style.NOTICE('📂 Creando categorías...'))
        
        codigo_a_nombre = [
            ('BEBIDAS', 'Bebidas y Refrescos'),
            ('SNACKS', 'Snacks y Golosinas'),
            ('LACTEOS', 'Lácteos y Derivados'),
            ('LIMPIEZA', 'Limpieza y Hogar'),
            ('ABARROTES', 'Abarrotes y Despensa'),
            ('CONGELADOS', 'Congelados'),
            ('PANADERIA', 'Panadería'),
            ('FRUTAS', 'Frutas y Verduras'),
        ]
        
        categorias = {}
        for nombre in categorias:
            cat, _ = Categoria.objects.get_or_create(                
                defaults={'nombre': nombre, 'descripcion': f'Categoría {nombre}'}
            )
            categorias[nombre] = cat
            self.stdout.write(f'  ✅ Categoría: {nombre}')
        
        # =====================================================================
        # 🏭 CREAR PROVEEDORES
        # =====================================================================
        self.stdout.write(self.style.NOTICE('🏭 Creando proveedores...'))
        
        proveedores_data = [
            ('J-12345678-9', 'Distribuidora Caracas C.A.', '0212-1234567'),
            ('J-23456789-0', 'Alimentos del Zulia S.A.', '0261-9876543'),
            ('J-34567890-1', 'Importadora Valencia', '0241-5551234'),
            ('J-45678901-2', 'Productos Nacionales C.A.', '0212-7778888'),
        ]
        
        proveedores = {}
        for rif, nombre, telefono in proveedores_data:
            prov, _ = Proveedor.objects.get_or_create(
                rif=rif,
                defaults={
                    'nombre': nombre,
                    'telefono': telefono,
                    'email': f'contacto@{rif.lower().replace("-", "")}.com',
                    'direccion': 'Dirección de prueba, Venezuela'
                }
            )
            proveedores[rif] = prov
            self.stdout.write(f'  ✅ Proveedor: {nombre}')
        
        # =====================================================================
        # 🛒 CREAR PRODUCTOS
        # =====================================================================
        self.stdout.write(self.style.NOTICE(f'🛒 Creando {num_productos} productos...'))
        
        productos_data = [
            {'codigo': '7501000010010', 'desc': 'Coca-Cola 500ml', 'cat': 'BEBIDAS', 'costo': 0.80, 'venta': 1.50, 'stock': 100, 'iva': 16},
            {'codigo': '7501000010027', 'desc': 'Coca-Cola 1.5L', 'cat': 'BEBIDAS', 'costo': 1.50, 'venta': 2.80, 'stock': 50, 'iva': 16},
            {'codigo': '7501000010034', 'desc': 'Sprite 500ml', 'cat': 'BEBIDAS', 'costo': 0.75, 'venta': 1.40, 'stock': 80, 'iva': 16},
            {'codigo': '7501000010041', 'desc': 'Fanta Naranja 500ml', 'cat': 'BEBIDAS', 'costo': 0.75, 'venta': 1.40, 'stock': 60, 'iva': 16},
            {'codigo': '7501000010058', 'desc': 'Agua Mineral 500ml', 'cat': 'BEBIDAS', 'costo': 0.30, 'venta': 0.75, 'stock': 150, 'iva': 16},
            {'codigo': '7502000010010', 'desc': 'Papas Fritas Sabores 100g', 'cat': 'SNACKS', 'costo': 0.50, 'venta': 1.00, 'stock': 120, 'iva': 16},
            {'codigo': '7502000010027', 'desc': 'Papas Fritas Sal 150g', 'cat': 'SNACKS', 'costo': 0.70, 'venta': 1.40, 'stock': 90, 'iva': 16},
            {'codigo': '7502000010034', 'desc': 'Galletas Oreo 120g', 'cat': 'SNACKS', 'costo': 0.80, 'venta': 1.60, 'stock': 80, 'iva': 16},
            {'codigo': '7503000010010', 'desc': 'Leche Entera 1L', 'cat': 'LACTEOS', 'costo': 1.20, 'venta': 2.00, 'stock': 40, 'iva': 0, 'exento': True},
            {'codigo': '7503000010027', 'desc': 'Queso Blanco 500g', 'cat': 'LACTEOS', 'costo': 2.50, 'venta': 4.50, 'stock': 25, 'iva': 0, 'exento': True},
            {'codigo': '7504000010010', 'desc': 'Detergente Líquido 1L', 'cat': 'LIMPIEZA', 'costo': 2.00, 'venta': 3.50, 'stock': 40, 'iva': 16},
            {'codigo': '7504000010027', 'desc': 'Papel Higiénico 4 rollos', 'cat': 'LIMPIEZA', 'costo': 1.80, 'venta': 3.20, 'stock': 80, 'iva': 16},
            {'codigo': '7505000010010', 'desc': 'Arroz Blanco 1kg', 'cat': 'ABARROTES', 'costo': 0.90, 'venta': 1.60, 'stock': 100, 'iva': 0, 'exento': True},
            {'codigo': '7505000010027', 'desc': 'Harina de Maíz 1kg', 'cat': 'ABARROTES', 'costo': 0.60, 'venta': 1.10, 'stock': 120, 'iva': 0, 'exento': True},
            {'codigo': '7505000010034', 'desc': 'Aceite Vegetal 1L', 'cat': 'ABARROTES', 'costo': 1.50, 'venta': 2.80, 'stock': 50, 'iva': 16},
            {'codigo': '7506000010010', 'desc': 'Pollo Entero Congelado 1kg', 'cat': 'CONGELADOS', 'costo': 2.50, 'venta': 4.50, 'stock': 30, 'iva': 0, 'exento': True},
            {'codigo': '7506000010027', 'desc': 'Helado Vainilla 1L', 'cat': 'CONGELADOS', 'costo': 2.00, 'venta': 3.80, 'stock': 30, 'iva': 16},
            {'codigo': '7507000010010', 'desc': 'Pan de Barra Unidad', 'cat': 'PANADERIA', 'costo': 0.10, 'venta': 0.25, 'stock': 200, 'iva': 0, 'exento': True},
            {'codigo': '7507000010027', 'desc': 'Pan de Molde 500g', 'cat': 'PANADERIA', 'costo': 0.80, 'venta': 1.50, 'stock': 40, 'iva': 0, 'exento': True},
            {'codigo': '7508000010010', 'desc': 'Manzana Roja kg', 'cat': 'FRUTAS', 'costo': 1.50, 'venta': 2.80, 'stock': 30, 'iva': 0, 'exento': True},
            {'codigo': '7508000010027', 'desc': 'Banana kg', 'cat': 'FRUTAS', 'costo': 0.80, 'venta': 1.50, 'stock': 50, 'iva': 0, 'exento': True},
            {'codigo': '7508000010034', 'desc': 'Tomate kg', 'cat': 'FRUTAS', 'costo': 0.70, 'venta': 1.40, 'stock': 45, 'iva': 0, 'exento': True},
        ]
        
        # Si necesitas más productos, repetir el ciclo
        productos_creados = 0
        while productos_creados < num_productos:
            for data in productos_data:
                if productos_creados >= num_productos:
                    break
                    
                try:
                    categoria = categorias.get(data['cat'], categorias['ABARROTES'])
                    proveedor = random.choice(list(proveedores.values()))
                    
                    producto, created = Producto.objects.get_or_create(
                        codigo_barra=data['codigo'],
                        defaults={
                            'descripcion': data['desc'],
                            'categoria': categoria,
                            'proveedor': proveedor,
                            'costo': Decimal(str(data['costo'])),
                            'precio_venta': Decimal(str(data['venta'])),
                            'impuesto_porcentaje': Decimal(str(data['iva'])),
                            'es_exento': data.get('exento', False),
                            'stock_actual': data['stock'],
                            'stock_minimo': max(10, data['stock'] // 5),
                            'activo': True,
                            'fecha_registro': timezone.now(),
                        }
                    )
                    
                    if created:
                        self.stdout.write(f'  ✅ Producto: {data["codigo"]} - {data["desc"]}')
                        productos_creados += 1
                    else:
                        self.stdout.write(f'  ℹ️  Producto existente: {data["codigo"]}')
                        
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f'  ❌ Error creando producto: {e}'))
        
        # =====================================================================
        # 💳 CONFIGURAR MÉTODOS DE PAGO
        # =====================================================================
        self.stdout.write(self.style.NOTICE('💳 Configurando métodos de pago...'))
        
        metodos_pago_data = [
            ('EFECTIVO', 'Efectivo', False, 'bi-cash', 1),
            ('TARJETA', 'Tarjeta Crédito/Débito', True, 'bi-credit-card', 2),
            ('PAGO_MOVIL', 'Pago Móvil', True, 'bi-phone', 3),
            ('TRANSFERENCIA', 'Transferencia Bancaria', True, 'bi-arrow-left-right', 4),
            ('BIO_PAGO', 'Bio Pago', True, 'bi-fingerprint', 5),
        ]
        
        for codigo, nombre, requiere_ref, icono, orden in metodos_pago_data:
            metodo, created = MetodoPago.objects.get_or_create(
                codigo=codigo,
                defaults={
                    'nombre': nombre,
                    'descripcion': f'Método de pago {nombre}',
                    'requiere_referencia': requiere_ref,
                    'activo': True,
                    'icono': icono,
                    'orden': orden,
                }
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'  ✅ Método: {nombre}'))
            else:
                self.stdout.write(f'  ℹ️  Método existente: {nombre}')
        
        # =====================================================================
        # 📊 RESUMEN FINAL
        # =====================================================================
        self.stdout.write('\n' + '='*60)
        self.stdout.write(self.style.SUCCESS('🎉 Seed de datos completado!'))
        self.stdout.write('='*60)
        self.stdout.write(f'📊 Resumen:')
        self.stdout.write(f'  • Cajeros: {Empleado.objects.filter(groups__name="Cajero").count()}')
        self.stdout.write(f'  • Clientes: {Cliente.objects.filter(activo=True).count()}')
        self.stdout.write(f'  • Productos: {Producto.objects.filter(activo=True).count()}')
        self.stdout.write(f'  • Categorías: {Categoria.objects.count()}')
        self.stdout.write(f'  • Proveedores: {Proveedor.objects.count()}')
        self.stdout.write(f'  • Métodos de Pago: {MetodoPago.objects.filter(activo=True).count()}')
        self.stdout.write(f'\n🔐 Credenciales de cajeros:')
        for emp in Empleado.objects.filter(groups__name='Cajero')[:4]:
            self.stdout.write(f'  • {emp.ficha} / {password_default}')
        self.stdout.write('='*60 + '\n')