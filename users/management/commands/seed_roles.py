from django.core.management.base import BaseCommand
from django.utils.text import slugify
from django.utils import timezone
from users.models import Role
from django.db.utils import IntegrityError


class Command(BaseCommand):
    help = 'Seed Role model with default roles'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--update',
            action='store_true',
            help='Update existing roles if they exist',
        )

    def handle(self, *args, **options):
        # Default roles to create
        default_roles = [
            {
                'name': 'Super Admin',
                'slug': 'super_admin'
            },
            {
                'name': 'Master Admin',
                'slug': 'master_admin'
            },
            {
                'name': 'Batch Admin',
                'slug': 'batch_admin'
            },
            {
                'name': 'Representative',
                'slug': 'representative'
            },
            {
                'name': 'General User',
                'slug': 'general_user'
            },
            {
                'name': 'Superuser',
                'slug': 'superuser'
            }
        ]
        
        created_count = 0
        updated_count = 0
        skipped_count = 0
        
        self.stdout.write(self.style.SUCCESS('Starting Role seeding...'))
        
        for role_data in default_roles:
            name = role_data['name']
            slug = role_data['slug']
            
            try:
                # Check if role exists
                role, created = Role.objects.get_or_create(
                    name=name,
                    defaults={
                        'slug': slug,
                        'created_at': timezone.now()
                    }
                )
                
                if created:
                    created_count += 1
                    self.stdout.write(
                        self.style.SUCCESS(f'✓ Created role: {name}')
                    )
                else:
                    if options['update']:
                        # Update existing role
                        if role.slug != slug:
                            role.slug = slug
                            role.updated_at = timezone.now()
                            role.save()
                            updated_count += 1
                            self.stdout.write(
                                self.style.WARNING(f'↻ Updated role: {name}')
                            )
                        else:
                            skipped_count += 1
                            self.stdout.write(
                                self.style.HTTP_INFO(f'- Skipped role (no changes): {name}')
                            )
                    else:
                        skipped_count += 1
                        self.stdout.write(
                            self.style.HTTP_INFO(f'- Skipped existing role: {name}')
                        )
                        
            except IntegrityError as e:
                self.stdout.write(
                    self.style.ERROR(f'✗ Error creating role {name}: {str(e)}')
                )
        
        # Summary
        self.stdout.write('\n' + '='*50)
        self.stdout.write(self.style.SUCCESS('Role seeding completed!'))
        self.stdout.write(f'Created: {created_count}')
        self.stdout.write(f'Updated: {updated_count}')
        self.stdout.write(f'Skipped: {skipped_count}')
        self.stdout.write('='*50)
        
        if created_count > 0:
            self.stdout.write(
                self.style.SUCCESS(f'\n🎉 Successfully created {created_count} new role(s)!')
            )