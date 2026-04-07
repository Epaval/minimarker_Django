# inventario/management/commands/seed_productos.py

import random
from decimal import Decimal
from django.core.management.base import BaseCommand
from inventario.models import Producto, Categoria, Proveedor


class Command(BaseCommand):
    help = 'Inserta 60 productos de prueba con categorías y proveedores'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('📦 Iniciando carga de 60 productos...'))
        
        # =====================================================================
        # 📂 CREAR CATEGORÍAS
        # =====================================================================
        self.stdout.write('📂 Creando categorías...')
        
        categorias_nombres = [
            'Bebidas y Refrescos',
            'Snacks y Golosinas',
            'Lácteos y Derivados',
            'Limpieza y Hogar',
            'Abarrotes y Despensa',
            'Congelados',
            'Panadería',
            'Frutas y Verduras',
        ]
        
        categorias = {}
        for nombre in categorias_nombres:
            cat, _ = Categoria.objects.get_or_create(
                nombre=nombre,
                defaults={'descripcion': f'Categoría {nombre}', 'activa': True}
            )
            categorias[nombre] = cat
            self.stdout.write(f'  ✅ {nombre}')
        
        # =====================================================================
        # 🏭 CREAR PROVEEDORES (Solo si el modelo Proveedor existe)
        # =====================================================================
        self.stdout.write('🏭 Creando proveedores...')
        
        proveedores_data = [
            ('J-12345678-9', 'Distribuidora Caracas C.A.', '0212-1234567'),
            ('J-23456789-0', 'Alimentos del Zulia S.A.', '0261-9876543'),
            ('J-34567890-1', 'Importadora Valencia', '0241-5551234'),
            ('J-45678901-2', 'Productos Nacionales C.A.', '0212-7778888'),
        ]
        
        proveedores = []
        for documento, nombre, telefono in proveedores_data:
            try:
                prov, _ = Proveedor.objects.get_or_create(
                    documento=documento,
                    defaults={
                        'nombre': nombre,
                        'telefono': telefono,
                        'email': f'contacto@{documento.lower().replace("-", "")}.com',
                        'direccion': 'Dirección de prueba, Venezuela',
                        'tipo_documento': documento.split('-')[0] if '-' in documento else 'J',
                        'activo': True,
                    }
                )
                proveedores.append(prov)
                self.stdout.write(f'  ✅ {nombre}')
            except Exception as e:
                self.stdout.write(self.style.WARNING(f'  ⚠️  Proveedor (omitido): {e}'))
        
        # =====================================================================
        # 🛒 LISTA DE 60 PRODUCTOS
        # =====================================================================
        self.stdout.write('🛒 Creando 60 productos...')
        
        productos_data = [
            # BEBIDAS (10)
            {'codigo': '7501000010010', 'desc': 'Coca-Cola 500ml', 'cat': 'Bebidas y Refrescos', 'costo': 0.80, 'venta': 1.50, 'stock': 100, 'iva': 16},
            {'codigo': '7501000010027', 'desc': 'Coca-Cola 1.5L', 'cat': 'Bebidas y Refrescos', 'costo': 1.50, 'venta': 2.80, 'stock': 50, 'iva': 16},
            {'codigo': '7501000010034', 'desc': 'Sprite 500ml', 'cat': 'Bebidas y Refrescos', 'costo': 0.75, 'venta': 1.40, 'stock': 80, 'iva': 16},
            {'codigo': '7501000010041', 'desc': 'Fanta Naranja 500ml', 'cat': 'Bebidas y Refrescos', 'costo': 0.75, 'venta': 1.40, 'stock': 60, 'iva': 16},
            {'codigo': '7501000010058', 'desc': 'Agua Mineral 500ml', 'cat': 'Bebidas y Refrescos', 'costo': 0.30, 'venta': 0.75, 'stock': 150, 'iva': 16},
            {'codigo': '7501000010065', 'desc': 'Agua Mineral 1L', 'cat': 'Bebidas y Refrescos', 'costo': 0.50, 'venta': 1.20, 'stock': 100, 'iva': 16},
            {'codigo': '7501000010072', 'desc': 'Pepsi 500ml', 'cat': 'Bebidas y Refrescos', 'costo': 0.75, 'venta': 1.40, 'stock': 70, 'iva': 16},
            {'codigo': '7501000010089', 'desc': 'Mountain Dew 500ml', 'cat': 'Bebidas y Refrescos', 'costo': 0.80, 'venta': 1.50, 'stock': 40, 'iva': 16},
            {'codigo': '7501000010096', 'desc': 'Jugo Hit Mango 500ml', 'cat': 'Bebidas y Refrescos', 'costo': 0.90, 'venta': 1.80, 'stock': 50, 'iva': 16},
            {'codigo': '7501000010102', 'desc': 'Jugo Hit Piña 500ml', 'cat': 'Bebidas y Refrescos', 'costo': 0.90, 'venta': 1.80, 'stock': 45, 'iva': 16},
            
            # SNACKS (10)
            {'codigo': '7502000010010', 'desc': 'Papas Fritas Sabores 100g', 'cat': 'Snacks y Golosinas', 'costo': 0.50, 'venta': 1.00, 'stock': 120, 'iva': 16},
            {'codigo': '7502000010027', 'desc': 'Papas Fritas Sal 150g', 'cat': 'Snacks y Golosinas', 'costo': 0.70, 'venta': 1.40, 'stock': 90, 'iva': 16},
            {'codigo': '7502000010034', 'desc': 'Tortitas de Maíz 80g', 'cat': 'Snacks y Golosinas', 'costo': 0.40, 'venta': 0.90, 'stock': 100, 'iva': 16},
            {'codigo': '7502000010041', 'desc': 'Galletas Oreo 120g', 'cat': 'Snacks y Golosinas', 'costo': 0.80, 'venta': 1.60, 'stock': 80, 'iva': 16},
            {'codigo': '7502000010058', 'desc': 'Galletas Chips Ahoy 150g', 'cat': 'Snacks y Golosinas', 'costo': 1.00, 'venta': 2.00, 'stock': 60, 'iva': 16},
            {'codigo': '7502000010065', 'desc': 'Chocolate Kinder 25g', 'cat': 'Snacks y Golosinas', 'costo': 0.60, 'venta': 1.20, 'stock': 100, 'iva': 16},
            {'codigo': '7502000010072', 'desc': 'Chocolate Savoy 50g', 'cat': 'Snacks y Golosinas', 'costo': 0.90, 'venta': 1.80, 'stock': 70, 'iva': 16},
            {'codigo': '7502000010089', 'desc': 'Caramelos Mentos 30g', 'cat': 'Snacks y Golosinas', 'costo': 0.30, 'venta': 0.70, 'stock': 150, 'iva': 16},
            {'codigo': '7502000010096', 'desc': 'Chicles Trident 15g', 'cat': 'Snacks y Golosinas', 'costo': 0.40, 'venta': 0.90, 'stock': 120, 'iva': 16},
            {'codigo': '7502000010102', 'desc': 'Maní Salado 100g', 'cat': 'Snacks y Golosinas', 'costo': 0.60, 'venta': 1.30, 'stock': 80, 'iva': 16},
            
            # LÁCTEOS (10)
            {'codigo': '7503000010010', 'desc': 'Leche Entera 1L', 'cat': 'Lácteos y Derivados', 'costo': 1.20, 'venta': 2.00, 'stock': 40, 'iva': 0, 'exento': True},
            {'codigo': '7503000010027', 'desc': 'Leche Deslactosada 1L', 'cat': 'Lácteos y Derivados', 'costo': 1.40, 'venta': 2.30, 'stock': 30, 'iva': 0, 'exento': True},
            {'codigo': '7503000010034', 'desc': 'Queso Blanco 500g', 'cat': 'Lácteos y Derivados', 'costo': 2.50, 'venta': 4.50, 'stock': 25, 'iva': 0, 'exento': True},
            {'codigo': '7503000010041', 'desc': 'Queso Guayanés 250g', 'cat': 'Lácteos y Derivados', 'costo': 1.80, 'venta': 3.20, 'stock': 30, 'iva': 0, 'exento': True},
            {'codigo': '7503000010058', 'desc': 'Mantequilla 250g', 'cat': 'Lácteos y Derivados', 'costo': 1.50, 'venta': 2.80, 'stock': 35, 'iva': 0, 'exento': True},
            {'codigo': '7503000010065', 'desc': 'Yogurt Natural 125g', 'cat': 'Lácteos y Derivados', 'costo': 0.70, 'venta': 1.40, 'stock': 60, 'iva': 0, 'exento': True},
            {'codigo': '7503000010072', 'desc': 'Yogurt Fresa 125g', 'cat': 'Lácteos y Derivados', 'costo': 0.75, 'venta': 1.50, 'stock': 55, 'iva': 0, 'exento': True},
            {'codigo': '7503000010089', 'desc': 'Crema de Leche 200ml', 'cat': 'Lácteos y Derivados', 'costo': 1.00, 'venta': 1.90, 'stock': 40, 'iva': 0, 'exento': True},
            {'codigo': '7503000010096', 'desc': 'Queso Procesado 200g', 'cat': 'Lácteos y Derivados', 'costo': 1.60, 'venta': 2.90, 'stock': 45, 'iva': 16},
            {'codigo': '7503000010102', 'desc': 'Leche Condensada 380g', 'cat': 'Lácteos y Derivados', 'costo': 1.10, 'venta': 2.10, 'stock': 50, 'iva': 16},
            
            # LIMPIEZA (10)
            {'codigo': '7504000010010', 'desc': 'Detergente Líquido 1L', 'cat': 'Limpieza y Hogar', 'costo': 2.00, 'venta': 3.50, 'stock': 40, 'iva': 16},
            {'codigo': '7504000010027', 'desc': 'Suavizante 500ml', 'cat': 'Limpieza y Hogar', 'costo': 1.50, 'venta': 2.80, 'stock': 50, 'iva': 16},
            {'codigo': '7504000010034', 'desc': 'Cloro 1L', 'cat': 'Limpieza y Hogar', 'costo': 0.80, 'venta': 1.50, 'stock': 60, 'iva': 16},
            {'codigo': '7504000010041', 'desc': 'Desinfectante 500ml', 'cat': 'Limpieza y Hogar', 'costo': 1.20, 'venta': 2.20, 'stock': 45, 'iva': 16},
            {'codigo': '7504000010058', 'desc': 'Jabón Líquido Manos 300ml', 'cat': 'Limpieza y Hogar', 'costo': 1.00, 'venta': 1.90, 'stock': 70, 'iva': 16},
            {'codigo': '7504000010065', 'desc': 'Papel Higiénico 4 rollos', 'cat': 'Limpieza y Hogar', 'costo': 1.80, 'venta': 3.20, 'stock': 80, 'iva': 16},
            {'codigo': '7504000010072', 'desc': 'Toallas de Papel 200 hojas', 'cat': 'Limpieza y Hogar', 'costo': 1.20, 'venta': 2.30, 'stock': 50, 'iva': 16},
            {'codigo': '7504000010089', 'desc': 'Bolsas de Basura 30L', 'cat': 'Limpieza y Hogar', 'costo': 1.50, 'venta': 2.80, 'stock': 60, 'iva': 16},
            {'codigo': '7504000010096', 'desc': 'Esponja Multiusos', 'cat': 'Limpieza y Hogar', 'costo': 0.40, 'venta': 0.90, 'stock': 100, 'iva': 16},
            {'codigo': '7504000010102', 'desc': 'Guantes de Limpieza', 'cat': 'Limpieza y Hogar', 'costo': 0.60, 'venta': 1.30, 'stock': 80, 'iva': 16},
            
            # ABARROTES (10)
            {'codigo': '7505000010010', 'desc': 'Arroz Blanco 1kg', 'cat': 'Abarrotes y Despensa', 'costo': 0.90, 'venta': 1.60, 'stock': 100, 'iva': 0, 'exento': True},
            {'codigo': '7505000010027', 'desc': 'Caraotas Negras 500g', 'cat': 'Abarrotes y Despensa', 'costo': 0.70, 'venta': 1.30, 'stock': 80, 'iva': 0, 'exento': True},
            {'codigo': '7505000010034', 'desc': 'Lentejas 500g', 'cat': 'Abarrotes y Despensa', 'costo': 0.80, 'venta': 1.50, 'stock': 70, 'iva': 0, 'exento': True},
            {'codigo': '7505000010041', 'desc': 'Harina de Maíz 1kg', 'cat': 'Abarrotes y Despensa', 'costo': 0.60, 'venta': 1.10, 'stock': 120, 'iva': 0, 'exento': True},
            {'codigo': '7505000010058', 'desc': 'Aceite Vegetal 1L', 'cat': 'Abarrotes y Despensa', 'costo': 1.50, 'venta': 2.80, 'stock': 50, 'iva': 16},
            {'codigo': '7505000010065', 'desc': 'Sal de Mesa 500g', 'cat': 'Abarrotes y Despensa', 'costo': 0.20, 'venta': 0.50, 'stock': 150, 'iva': 0, 'exento': True},
            {'codigo': '7505000010072', 'desc': 'Azúcar Blanca 1kg', 'cat': 'Abarrotes y Despensa', 'costo': 0.70, 'venta': 1.30, 'stock': 90, 'iva': 0, 'exento': True},
            {'codigo': '7505000010089', 'desc': 'Café Molido 250g', 'cat': 'Abarrotes y Despensa', 'costo': 1.20, 'venta': 2.20, 'stock': 60, 'iva': 16},
            {'codigo': '7505000010096', 'desc': 'Pasta Spaghetti 500g', 'cat': 'Abarrotes y Despensa', 'costo': 0.50, 'venta': 1.00, 'stock': 100, 'iva': 16},
            {'codigo': '7505000010102', 'desc': 'Salsa de Tomate 400g', 'cat': 'Abarrotes y Despensa', 'costo': 0.80, 'venta': 1.50, 'stock': 70, 'iva': 16},
            
            # CONGELADOS (5)
            {'codigo': '7506000010010', 'desc': 'Pollo Entero Congelado 1kg', 'cat': 'Congelados', 'costo': 2.50, 'venta': 4.50, 'stock': 30, 'iva': 0, 'exento': True},
            {'codigo': '7506000010027', 'desc': 'Pechuga de Pollo 500g', 'cat': 'Congelados', 'costo': 2.00, 'venta': 3.80, 'stock': 40, 'iva': 0, 'exento': True},
            {'codigo': '7506000010034', 'desc': 'Carne Molida 500g', 'cat': 'Congelados', 'costo': 2.80, 'venta': 5.00, 'stock': 25, 'iva': 0, 'exento': True},
            {'codigo': '7506000010041', 'desc': 'Pescado Filete 300g', 'cat': 'Congelados', 'costo': 2.20, 'venta': 4.00, 'stock': 20, 'iva': 0, 'exento': True},
            {'codigo': '7506000010058', 'desc': 'Helado Vainilla 1L', 'cat': 'Congelados', 'costo': 2.00, 'venta': 3.80, 'stock': 30, 'iva': 16},
            
            # PANADERÍA (5)
            {'codigo': '7507000010010', 'desc': 'Pan de Barra Unidad', 'cat': 'Panadería', 'costo': 0.10, 'venta': 0.25, 'stock': 200, 'iva': 0, 'exento': True},
            {'codigo': '7507000010027', 'desc': 'Pan de Molde 500g', 'cat': 'Panadería', 'costo': 0.80, 'venta': 1.50, 'stock': 40, 'iva': 0, 'exento': True},
            {'codigo': '7507000010034', 'desc': 'Galletas de Agua 200g', 'cat': 'Panadería', 'costo': 0.50, 'venta': 1.00, 'stock': 80, 'iva': 0, 'exento': True},
            {'codigo': '7507000010041', 'desc': 'Croissant Unidad', 'cat': 'Panadería', 'costo': 0.40, 'venta': 0.90, 'stock': 50, 'iva': 16},
            {'codigo': '7507000010058', 'desc': 'Donas Chocolate Unidad', 'cat': 'Panadería', 'costo': 0.50, 'venta': 1.10, 'stock': 40, 'iva': 16},
        ]
        
        # =====================================================================
        # 🛒 INSERTAR PRODUCTOS (SOLO CAMPOS QUE EXISTEN)
        # =====================================================================
        productos_creados = 0
        for i, data in enumerate(productos_data, 1):
            try:
                categoria = categorias.get(data['cat'], categorias['Abarrotes y Despensa'])
                
                # ✅ CAMPOS CORREGIDOS - Solo los que existen en el modelo Producto
                producto_defaults = {
                    'descripcion': data['desc'],
                    'categoria': categoria,
                    'costo': Decimal(str(data['costo'])),
                    'precio_venta': Decimal(str(data['venta'])),
                    'impuesto_porcentaje': Decimal(str(data['iva'])),
                    'es_exento': data.get('exento', False),
                    'stock_actual': data['stock'],
                    'stock_minimo': max(10, data['stock'] // 5),
                    'activo': True,
                }
                
                # ✅ Agregar proveedor SOLO si el campo existe en el modelo
                if proveedores and hasattr(Producto, 'proveedor'):
                    producto_defaults['proveedor'] = random.choice(proveedores)
                
                producto, created = Producto.objects.get_or_create(
                    codigo_barra=data['codigo'],
                    defaults=producto_defaults
                )
                
                if created:
                    self.stdout.write(f'  ✅ [{i:2d}] {data["codigo"]} - {data["desc"]}')
                    productos_creados += 1
                else:
                    self.stdout.write(f'  ℹ️  [{i:2d}] Existente: {data["codigo"]}')
                    
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'  ❌ Error con producto {i}: {e}'))
        
        # =====================================================================
        # 📊 RESUMEN FINAL
        # =====================================================================
        total_productos = Producto.objects.filter(activo=True).count()
        self.stdout.write('\n' + '='*60)
        self.stdout.write(self.style.SUCCESS('🎉 Carga de productos completada!'))
        self.stdout.write('='*60)
        self.stdout.write(f'📊 Total de productos activos: {total_productos}')
        self.stdout.write(f'📂 Categorías: {Categoria.objects.count()}')
        self.stdout.write(f'🏭 Proveedores: {Proveedor.objects.count()}')
        self.stdout.write('='*60 + '\n')