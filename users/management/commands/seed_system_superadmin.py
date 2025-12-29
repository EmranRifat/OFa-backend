from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db import transaction
from django.db.utils import IntegrityError
from users.models import User, Role, UserRole
from fcc_app.models import (
    FCCDetails, PersonalDetails, ProfessionType, 
    Education, Profession, Achievement, MaritalDetails, NextGenDetails
)


class Command(BaseCommand):
    help = 'Seed System Superadmin user with empty records in all related models'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--update',
            action='store_true',
            help='Update existing System Superadmin user if exists',
        )
        parser.add_argument(
            '--password',
            type=str,
            default='system123',
            help='Password for System Superadmin (default: system123)',
        )
        parser.add_argument(
            '--check-all-users',
            action='store_true',
            help='Check and ensure all existing users have FCCDetails and other required records',
        )

    def handle(self, *args, **options):
        email = "system.superadmin@ofa.com"
        username = "system_superadmin"
        
        self.stdout.write(self.style.SUCCESS('Starting System Superadmin seeding...'))
        
        try:
            with transaction.atomic():
                # Check if user exists
                user, user_created = User.objects.get_or_create(
                    email=email,
                    defaults={
                        'username': username,
                        'cadet_name': 'System Superadmin',
                        'cadet_number': 'SYS001',
                        'batch_number': 1,
                        'email_verified': True,
                        'is_password_set': True,
                        'profile_status': 1,  # Complete
                        'is_staff': True,
                        'is_superuser': False,
                        'is_active': True,
                    }
                )
                
                if user_created:
                    user.set_password(options['password'])
                    user.save()
                    self.stdout.write(
                        self.style.SUCCESS(f'✓ Created user: {user.cadet_name} ({user.email})')
                    )
                else:
                    if options['update']:
                        user.cadet_name = 'System Superadmin'
                        user.username = username
                        user.cadet_number = 'SYS001'
                        user.batch_number = 1
                        user.email_verified = True
                        user.is_password_set = True
                        user.profile_status = 1
                        user.is_staff = True
                        user.is_superuser = True
                        user.is_active = True
                        user.updated_at = timezone.now()
                        user.save()
                        self.stdout.write(
                            self.style.WARNING(f'↻ Updated existing user: {user.cadet_name}')
                        )
                    else:
                        self.stdout.write(
                            self.style.HTTP_INFO(f'- User already exists: {user.cadet_name}')
                        )
                
                # Assign Super Admin role
                super_admin_role, role_created = Role.objects.get_or_create(
                    name="Super Admin",
                    defaults={'slug': 'super_admin'}
                )
                
                if role_created:
                    self.stdout.write(
                        self.style.SUCCESS(f'✓ Created role: {super_admin_role.name}')
                    )
                
                user_role, ur_created = UserRole.objects.get_or_create(
                    user=user,
                    role=super_admin_role
                )
                
                if ur_created:
                    self.stdout.write(
                        self.style.SUCCESS(f'✓ Assigned role: {super_admin_role.name} to {user.cadet_name}')
                    )
                else:
                    self.stdout.write(
                        self.style.HTTP_INFO(f'- Role already assigned: {super_admin_role.name}')
                    )
                
                # Create empty FCCDetails
                fcc_details, fcc_created = FCCDetails.objects.get_or_create(
                    user=user,
                    defaults={
                        'cadet_name': 'System Superadmin',
                        'cadet_number': user.cadet_number,
                        'batch_number': user.batch_number,
                        'is_alive': True,
                    }
                )
                
                if fcc_created:
                    self.stdout.write(
                        self.style.SUCCESS('✓ Created FCCDetails record')
                    )
                else:
                    self.stdout.write(
                        self.style.HTTP_INFO('- FCCDetails already exists')
                    )
                
                # Create empty PersonalDetails
                personal_details, pd_created = PersonalDetails.objects.get_or_create(
                    user=user,
                    defaults={
                        'full_name': 'System Superadmin',
                    }
                )
                
                if pd_created:
                    self.stdout.write(
                        self.style.SUCCESS('✓ Created PersonalDetails record')
                    )
                else:
                    self.stdout.write(
                        self.style.HTTP_INFO('- PersonalDetails already exists')
                    )
                
                # Create empty MaritalDetails
                marital_details, md_created = MaritalDetails.objects.get_or_create(
                    user=user,
                    defaults={}
                )
                
                if md_created:
                    self.stdout.write(
                        self.style.SUCCESS('✓ Created MaritalDetails record')
                    )
                else:
                    self.stdout.write(
                        self.style.HTTP_INFO('- MaritalDetails already exists')
                    )
                
                # Create empty Education record
                if not Education.objects.filter(user=user).exists():
                    Education.objects.create(
                        user=user,
                        college_name='System Education',
                        institution_type=6,  # others
                        current=True,
                    )
                    self.stdout.write(
                        self.style.SUCCESS('✓ Created Education record')
                    )
                else:
                    self.stdout.write(
                        self.style.HTTP_INFO('- Education record already exists')
                    )
                
                # Create empty Profession record
                if not Profession.objects.filter(user=user).exists():
                    Profession.objects.create(
                        user=user,
                        organization_name='System Organization',
                        department='System Administration',
                        designation='System Administrator',
                        from_year=2024,
                        current=True,
                    )
                    self.stdout.write(
                        self.style.SUCCESS('✓ Created Profession record')
                    )
                else:
                    self.stdout.write(
                        self.style.HTTP_INFO('- Profession record already exists')
                    )
                
                # Create empty Achievement record
                if not Achievement.objects.filter(user=user).exists():
                    Achievement.objects.create(
                        user=user,
                        title='System Administration',
                        description='System level administration and management',
                    )
                    self.stdout.write(
                        self.style.SUCCESS('✓ Created Achievement record')
                    )
                else:
                    self.stdout.write(
                        self.style.HTTP_INFO('- Achievement record already exists')
                    )
                
                # Create empty NextGenDetails record
                if not NextGenDetails.objects.filter(user=user).exists():
                    NextGenDetails.objects.create(
                        user=user,
                        name='System Next Gen',
                        dob=timezone.now().date(),
                        relationship=0,  # Children
                    )
                    self.stdout.write(
                        self.style.SUCCESS('✓ Created NextGenDetails record')
                    )
                else:
                    self.stdout.write(
                        self.style.HTTP_INFO('- NextGenDetails record already exists')
                    )
                
                # Summary
                self.stdout.write('\n' + '='*60)
                self.stdout.write(self.style.SUCCESS('System Superadmin seeding completed!'))
                self.stdout.write(f'Email: {user.email}')
                self.stdout.write(f'Username: {user.username}')
                self.stdout.write(f'Password: {options["password"]}')
                self.stdout.write(f'Role: {super_admin_role.name}')
                self.stdout.write('='*60)
                
                if user_created:
                    self.stdout.write(
                        self.style.SUCCESS('\\n🎉 System Superadmin successfully created with all empty records!')
                    )
                else:
                    self.stdout.write(
                        self.style.SUCCESS('\\n✅ System Superadmin verified and records ensured!')
                    )
                
                # Check all users for missing records if requested
                if options['check_all_users']:
                    self._ensure_all_users_have_records()
                    
        except IntegrityError as e:
            self.stdout.write(
                self.style.ERROR(f'✗ Error creating System Superadmin: {str(e)}')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'✗ Unexpected error: {str(e)}')
            )
    
    def _ensure_all_users_have_records(self):
        """Ensure all users have FCCDetails and other required model records"""
        self.stdout.write('\n' + '='*60)
        self.stdout.write(self.style.SUCCESS('Checking all users for missing records...'))
        self.stdout.write('='*60)
        
        users = User.objects.all()
        total_users = users.count()
        processed_count = 0
        created_count = 0
        error_count = 0
        
        self.stdout.write(f'Found {total_users} users to check...\n')
        
        for user in users:
            try:
                with transaction.atomic():
                    processed_count += 1
                    user_created_something = False
                    
                    self.stdout.write(f'[{processed_count}/{total_users}] Checking: {user.email}')
                    
                    # 0. Ensure User has cadet_number and batch_number
                    user_updated = False
                    if not user.cadet_number:
                        user.cadet_number = f'USR{str(user.id).zfill(4)}'
                        user_updated = True
                    if not user.batch_number:
                        user.batch_number = 1
                        user_updated = True
                    
                    if user_updated:
                        user.save()
                        self.stdout.write(f'  ✓ Updated User cadet_number/batch_number')
                        user_created_something = True
                    
                    # 1. Ensure FCCDetails exists
                    fcc_details, fcc_created = FCCDetails.objects.get_or_create(
                        user=user,
                        defaults={
                            'cadet_name': user.cadet_name or f'User {user.id}',
                            'cadet_number': user.cadet_number,
                            'batch_number': user.batch_number,
                            'is_alive': True,
                        }
                    )
                    
                    if fcc_created:
                        self.stdout.write(f'  ✓ Created FCCDetails')
                        user_created_something = True
                    
                    # 2. Ensure PersonalDetails exists
                    personal_details, pd_created = PersonalDetails.objects.get_or_create(
                        user=user,
                        defaults={
                            'full_name': user.cadet_name or f'User {user.id}',
                        }
                    )
                    
                    if pd_created:
                        self.stdout.write(f'  ✓ Created PersonalDetails')
                        user_created_something = True
                    
                    # 3. Ensure MaritalDetails exists
                    marital_details, md_created = MaritalDetails.objects.get_or_create(
                        user=user,
                        defaults={}
                    )
                    
                    if md_created:
                        self.stdout.write(f'  ✓ Created MaritalDetails')
                        user_created_something = True
                    
                    # 4. Ensure at least one Education record exists
                    if not Education.objects.filter(user=user, is_deleted=False).exists():
                        Education.objects.create(
                            user=user,
                            college_name=f'Education for {user.cadet_name or user.email}',
                            institution_type=6,  # others
                            current=True,
                        )
                        self.stdout.write(f'  ✓ Created Education record')
                        user_created_something = True
                    
                    # 5. Ensure at least one Profession record exists
                    if not Profession.objects.filter(user=user, is_deleted=False).exists():
                        Profession.objects.create(
                            user=user,
                            organization_name=f'Organization for {user.cadet_name or user.email}',
                            department='General',
                            designation='Member',
                            from_year=timezone.now().year,
                            current=True,
                        )
                        self.stdout.write(f'  ✓ Created Profession record')
                        user_created_something = True
                    
                    # 6. Ensure at least one Achievement record exists
                    if not Achievement.objects.filter(user=user, is_deleted=False).exists():
                        Achievement.objects.create(
                            user=user,
                            title=f'Achievement for {user.cadet_name or user.email}',
                            description='General achievement record',
                        )
                        self.stdout.write(f'  ✓ Created Achievement record')
                        user_created_something = True
                    
                    if user_created_something:
                        created_count += 1
                    else:
                        self.stdout.write(f'  - All records already exist')
                    
                    self.stdout.write('')  # Empty line for readability
                    
            except IntegrityError as e:
                error_count += 1
                self.stdout.write(
                    self.style.ERROR(f'  ✗ IntegrityError for {user.email}: {str(e)}')
                )
                continue
            except Exception as e:
                error_count += 1
                self.stdout.write(
                    self.style.ERROR(f'  ✗ Unexpected error for {user.email}: {str(e)}')
                )
                continue
        
        # Summary for user check
        self.stdout.write('\n' + '='*60)
        self.stdout.write(self.style.SUCCESS('User records verification completed!'))
        self.stdout.write(f'Total users checked: {processed_count}')
        self.stdout.write(f'Users with new records created: {created_count}')
        self.stdout.write(f'Users with errors: {error_count}')
        self.stdout.write('='*60)
        
        if created_count > 0:
            self.stdout.write(
                self.style.SUCCESS(f'🎉 Successfully ensured records for {created_count} users!')
            )
        if error_count > 0:
            self.stdout.write(
                self.style.WARNING(f'⚠️  {error_count} users had errors - please check above')
            )
        if created_count == 0 and error_count == 0:
            self.stdout.write(
                self.style.SUCCESS('✅ All users already have complete records!')
            )