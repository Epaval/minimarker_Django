# usuarios/management/commands/crear_roles.py
from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission

class Command(BaseCommand):
    help = 'Crea los grupos de roles con sus permisos específicos para el mini-market'

    def handle(self, *args, **options):
        # ✅ Usar SUCCESS o NOTICE en lugar de INFO
        self.stdout.write(self.style.SUCCESS('🔄 Iniciando configuración de roles...'))
        
        # =============================================================================
        # 🔐 GRUPO: ADMINISTRACIÓN (Acceso total)
        # =============================================================================
        admin_group, created = Group.objects.get_or_create(name='Administracion')
        if created:
            all_permissions = Permission.objects.all()
            admin_group.permissions.set(all_permissions)
            self.stdout.write(self.style.SUCCESS('✅ Grupo "Administracion" creado con permisos totales'))
        else:
            self.stdout.write(self.style.WARNING('⚠️ Grupo "Administracion" ya existe'))
        
        # =============================================================================
        # 🛒 GRUPO: CAJERO (Facturación básica)
        # =============================================================================
        cajero_group, created = Group.objects.get_or_create(name='Cajero')
        if created:
            permissions = []
            
            # ✅ Productos: Solo lectura
            permissions.extend(Permission.objects.filter(
                content_type__app_label='inventario',
                codename__in=['view_producto', 'view_categoria']
            ))
            
            # ✅ Clientes: Lectura y creación
            permissions.extend(Permission.objects.filter(
                content_type__app_label='ventas',
                codename__in=['view_cliente', 'add_cliente']
            ))
            
            # ✅ Facturación: Crear y ver propias
            permissions.extend(Permission.objects.filter(
                content_type__app_label='ventas',
                codename__in=['view_factura', 'add_factura', 'view_detallefactura', 'add_detallefactura']
            ))
            
            # ✅ Caja: Ver y gestionar sesiones propias
            permissions.extend(Permission.objects.filter(
                content_type__app_label='ventas',
                codename__in=['view_caja', 'view_sesioncaja', 'add_sesioncaja', 'change_sesioncaja']
            ))
            
            # ✅ Auditoría: Ver logs propios
            permissions.extend(Permission.objects.filter(
                content_type__app_label='auditoria',
                codename__in=['view_logsesion', 'view_logcaja']
            ))
            
            cajero_group.permissions.set(permissions)
            self.stdout.write(self.style.SUCCESS('✅ Grupo "Cajero" creado con permisos de facturación'))
        else:
            self.stdout.write(self.style.WARNING('⚠️ Grupo "Cajero" ya existe'))
        
        # =============================================================================
        # 📦 GRUPO: INVENTARIO (Gestión de productos y stock)
        # =============================================================================
        inventario_group, created = Group.objects.get_or_create(name='Inventario')
        if created:
            permissions = []
            
            # ✅ Productos: CRUD completo
            permissions.extend(Permission.objects.filter(
                content_type__app_label='inventario',
                codename__in=[
                    'view_producto', 'add_producto', 'change_producto', 'delete_producto',
                    'view_categoria', 'add_categoria', 'change_categoria', 'delete_categoria'
                ]
            ))
            
            # ✅ Movimientos de inventario: CRUD
            permissions.extend(Permission.objects.filter(
                content_type__app_label='inventario',
                codename__in=[
                    'view_movimientoinventario', 'add_movimientoinventario',
                    'change_movimientoinventario', 'delete_movimientoinventario'
                ]
            ))
            
            # ✅ Proveedores y Compras: CRUD
            permissions.extend(Permission.objects.filter(
                content_type__app_label='inventario',
                codename__in=[
                    'view_proveedor', 'add_proveedor', 'change_proveedor', 'delete_proveedor',
                    'view_compra', 'add_compra', 'change_compra', 'delete_compra'
                ]
            ))
            
            # ✅ Clientes y Facturas: Solo lectura
            permissions.extend(Permission.objects.filter(
                content_type__app_label='ventas',
                codename__in=['view_cliente', 'view_factura']
            ))
            
            inventario_group.permissions.set(permissions)
            self.stdout.write(self.style.SUCCESS('✅ Grupo "Inventario" creado con permisos de gestión'))
        else:
            self.stdout.write(self.style.WARNING('⚠️ Grupo "Inventario" ya existe'))
        
        # =============================================================================
        # 📊 GRUPO: GERENTE DE ÁREA
        # =============================================================================
        gerente_group, created = Group.objects.get_or_create(name='GerenteArea')
        if created:
            permissions = []
            
            # ✅ Productos: CRUD
            permissions.extend(Permission.objects.filter(
                content_type__app_label='inventario',
                codename__in=[
                    'view_producto', 'add_producto', 'change_producto', 'delete_producto',
                    'view_categoria', 'add_categoria', 'change_categoria'
                ]
            ))
            
            # ✅ Clientes: CRUD completo
            permissions.extend(Permission.objects.filter(
                content_type__app_label='ventas',
                codename__in=['view_cliente', 'add_cliente', 'change_cliente', 'delete_cliente']
            ))
            
            # ✅ Facturas y Cajas: Solo lectura
            permissions.extend(Permission.objects.filter(
                content_type__app_label='ventas',
                codename__in=['view_factura', 'view_detallefactura', 'view_caja', 'view_sesioncaja']
            ))
            
            gerente_group.permissions.set(permissions)
            self.stdout.write(self.style.SUCCESS('✅ Grupo "GerenteArea" creado con permisos de gestión'))
        else:
            self.stdout.write(self.style.WARNING('⚠️ Grupo "GerenteArea" ya existe'))
        
        # =============================================================================
        # 👤 GRUPO: PERSONAL
        # =============================================================================
        personal_group, created = Group.objects.get_or_create(name='Personal')
        if created:
            permissions = []
            
            # ✅ Solo perfil propio y ver productos
            permissions.extend(Permission.objects.filter(
                content_type__app_label='usuarios',
                codename__in=['view_empleado', 'change_empleado']
            ))
            permissions.extend(Permission.objects.filter(
                content_type__app_label='inventario',
                codename__in=['view_producto']
            ))
            
            personal_group.permissions.set(permissions)
            self.stdout.write(self.style.SUCCESS('✅ Grupo "Personal" creado con permisos básicos'))
        else:
            self.stdout.write(self.style.WARNING('⚠️ Grupo "Personal" ya existe'))
        
        # =============================================================================
        # 📊 RESUMEN FINAL
        # =============================================================================
        self.stdout.write('\n' + self.style.SUCCESS('🎉 Configuración de roles completada!') + '\n')
        
        self.stdout.write(self.style.SUCCESS('📋 Grupos creados:'))
        for group in Group.objects.filter(name__in=['Administracion', 'Cajero', 'Inventario', 'GerenteArea', 'Personal']):
            count = group.permissions.count()
            self.stdout.write(f'   • {group.name}: {count} permisos asignados')
        
        self.stdout.write('\n' + self.style.SUCCESS('💡 Para asignar un rol a un empleado:') + '\n')
        self.stdout.write('   1. Ve a /admin/usuarios/empleado/')
        self.stdout.write('   2. Edita el empleado')
        self.stdout.write('   3. En "Grupos", selecciona el rol correspondiente')
        self.stdout.write('   4. Guarda los cambios\n')
