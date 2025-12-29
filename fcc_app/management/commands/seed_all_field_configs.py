from django.core.management.base import BaseCommand
from django.db import models
from fcc_app.models import FieldConfiguration
from phonenumber_field.modelfields import PhoneNumberField


class Command(BaseCommand):
    help = 'Initialize field configurations for all models with their actual fields from Django models'
    
    def handle(self, *args, **options):
        # Model field mappings with their configurations
        model_configs = {
            'FCCDetails': {
                'user': {'type': 'foreign_key', 'required': True, 'help': 'User associated with FCC details'},
                'cadet_name': {'type': 'char', 'required': True, 'max_length': 100, 'help': 'Full name of the cadet'},
                'cadet_number': {'type': 'char', 'required': False, 'max_length': 100, 'help': 'Unique cadet identification number'},
                'batch_number': {'type': 'integer', 'required': False, 'help': 'Batch number of the cadet'},
                'house': {'type': 'char', 'required': False, 'max_length': 50, 'help': 'House name of the cadet'},
                'is_alive': {'type': 'boolean', 'required': True, 'help': 'Is the cadet alive?'},
                'from_year': {'type': 'integer', 'required': False, 'help': 'Starting year in FCC'},
                'to_year': {'type': 'integer', 'required': False, 'help': 'Ending year in FCC'},
            },
            
            'PersonalDetails': {
                'user': {'type': 'foreign_key', 'required': True, 'help': 'User associated with personal details'},
                'full_name': {'type': 'char', 'required': True, 'max_length': 100, 'help': 'Full name of the person'},
                'date_of_birth': {'type': 'date', 'required': False, 'help': 'Date of birth'},
                'cell': {'type': 'phone', 'required': False, 'help': 'Cell phone number'},
                'whatsapp': {'type': 'phone', 'required': False, 'help': 'WhatsApp number'},
                'facebook': {'type': 'url', 'required': False, 'help': 'Facebook profile URL'},
                'linkedin': {'type': 'url', 'required': False, 'help': 'LinkedIn profile URL'},
                'instagram': {'type': 'url', 'required': False, 'help': 'Instagram profile URL'},
                'twitter': {'type': 'url', 'required': False, 'help': 'Twitter profile URL'},
                'telegram': {'type': 'url', 'required': False, 'help': 'Telegram profile URL'},
                'website': {'type': 'url', 'required': False, 'help': 'Personal website URL'},
                'present_address': {'type': 'text', 'required': False, 'help': 'Current address'},
                'permanent_address': {'type': 'text', 'required': False, 'help': 'Permanent address'},
                'blood_group': {'type': 'integer', 'required': False, 'help': 'Blood group (0-7 choices)'},
            },
            
            'Education': {
                'user': {'type': 'foreign_key', 'required': True, 'help': 'User associated with education'},
                'grade': {'type': 'char', 'required': False, 'max_length': 100, 'help': 'Grade or GPA'},
                'institution_type': {'type': 'integer', 'required': True, 'help': 'Type of institution (0-6 choices)'},
                'college_name': {'type': 'char', 'required': True, 'max_length': 100, 'help': 'Name of the institution'},
                'qualification': {'type': 'char', 'required': False, 'max_length': 100, 'help': 'Degree/Qualification obtained'},
                'subject': {'type': 'char', 'required': False, 'max_length': 100, 'help': 'Subject/Major'},
                'passing_year': {'type': 'integer', 'required': False, 'help': 'Year of completion'},
                'current': {'type': 'boolean', 'required': False, 'help': 'Is this current education?'},
                'description': {'type': 'text', 'required': False, 'max_length': 250, 'help': 'Additional description'},
            },
            
            'Profession': {
                'user': {'type': 'foreign_key', 'required': True, 'help': 'User associated with profession'},
                'organization_name': {'type': 'char', 'required': True, 'max_length': 100, 'help': 'Name of the organization'},
                'profession_type': {'type': 'foreign_key', 'required': False, 'help': 'Type of profession'},
                'profession_subtype': {'type': 'foreign_key', 'required': False, 'help': 'Subtype of profession'},
                'custom_profession_type': {'type': 'char', 'required': False, 'max_length': 100, 'help': 'Custom profession type if not in list'},
                'custom_profession_subtype': {'type': 'char', 'required': False, 'max_length': 100, 'help': 'Custom profession subtype'},
                'department': {'type': 'char', 'required': True, 'max_length': 100, 'help': 'Department name'},
                'designation': {'type': 'char', 'required': True, 'max_length': 100, 'help': 'Job designation'},
                'from_year': {'type': 'integer', 'required': True, 'help': 'Starting year'},
                'to_year': {'type': 'integer', 'required': False, 'help': 'Ending year (null if current)'},
                'current': {'type': 'boolean', 'required': False, 'help': 'Is this current profession?'},
                'location': {'type': 'char', 'required': False, 'max_length': 100, 'help': 'Work location'},
            },
            
            'Achievement': {
                'user': {'type': 'foreign_key', 'required': True, 'help': 'User associated with achievement'},
                'title': {'type': 'char', 'required': True, 'max_length': 100, 'help': 'Achievement title'},
                'description': {'type': 'text', 'required': True, 'help': 'Achievement description'},
                'awards': {'type': 'text', 'required': False, 'max_length': 250, 'help': 'Awards received'},
            },
            
            'MaritalDetails': {
                'user': {'type': 'foreign_key', 'required': True, 'help': 'User associated with marital details'},
                'marital_status': {'type': 'integer', 'required': False, 'help': 'Marital status (0-4 choices)'},
                'spouse_name': {'type': 'char', 'required': False, 'max_length': 100, 'help': 'Spouse name'},
                'spouse_dob': {'type': 'date', 'required': False, 'help': 'Spouse date of birth'},
                'profession_type': {'type': 'foreign_key', 'required': False, 'help': 'Spouse profession type'},
                'profession_subtype': {'type': 'foreign_key', 'required': False, 'help': 'Spouse profession subtype'},
                'location': {'type': 'char', 'required': False, 'max_length': 100, 'help': 'Location'},
                'custom_profession_type': {'type': 'char', 'required': False, 'max_length': 100, 'help': 'Custom profession type for spouse'},
                'custom_profession_subtype': {'type': 'char', 'required': False, 'max_length': 100, 'help': 'Custom profession subtype for spouse'},
                'spouse_blood_group': {'type': 'integer', 'required': False, 'help': 'Spouse blood group (0-7 choices)'},
                'date_of_marriage': {'type': 'date', 'required': False, 'help': 'Date of marriage'},
            },
            
            'NextGenDetails': {
                'user': {'type': 'foreign_key', 'required': True, 'help': 'User associated with next gen details'},
                'relationship': {'type': 'integer', 'required': False, 'help': 'Relationship type (0-1 choices)'},
                'name': {'type': 'char', 'required': True, 'max_length': 100, 'help': 'Name of the person'},
                'sex': {'type': 'integer', 'required': False, 'help': 'Gender (0-2 choices)'},
                'dob': {'type': 'date', 'required': True, 'help': 'Date of birth'},
                'profession_type': {'type': 'foreign_key', 'required': False, 'help': 'Profession type'},
                'profession_subtype': {'type': 'foreign_key', 'required': False, 'help': 'Profession subtype'},
                'location': {'type': 'char', 'required': False, 'max_length': 100, 'help': 'Location'},
                'custom_profession_type': {'type': 'char', 'required': False, 'max_length': 100, 'help': 'Custom profession type'},
                'custom_profession_subtype': {'type': 'char', 'required': False, 'max_length': 100, 'help': 'Custom profession subtype'},
                'blood_group': {'type': 'integer', 'required': False, 'help': 'Blood group (0-7 choices)'},
            },
            
            'Images': {
                'user': {'type': 'foreign_key', 'required': True, 'help': 'User associated with images'},
                'portrait_image': {'type': 'image', 'required': False, 'help': 'Portrait/Profile image'},
                'family_image': {'type': 'image', 'required': False, 'help': 'Family image'},
            }
        }
        
        created_count = 0
        updated_count = 0
        skipped_count = 0
        
        for model_name, fields in model_configs.items():
            self.stdout.write(f"\n🔄 Processing {model_name}...")
            
            for field_name, field_config in fields.items():
                # Skip system fields that shouldn't be configured
                if field_name in ['created_at', 'updated_at', 'is_deleted', 'deleted_by', 'deleted_at']:
                    skipped_count += 1
                    continue
                    
                field_configuration, created = FieldConfiguration.objects.get_or_create(
                    model_name=model_name,
                    field_name=field_name,
                    defaults={
                        'field_type': field_config['type'],
                        'is_required': field_config['required'],
                        'max_length': field_config.get('max_length'),
                        'help_text': field_config.get('help'),
                        'is_active': True
                    }
                )
                
                if created:
                    created_count += 1
                    self.stdout.write(
                        self.style.SUCCESS(f"  ✓ Created config for {model_name}.{field_name}")
                    )
                else:
                    updated_count += 1
                    self.stdout.write(
                        self.style.WARNING(f"  - Config already exists for {model_name}.{field_name}")
                    )
        
        self.stdout.write(
            self.style.SUCCESS(
                f"\n🎉 Comprehensive initialization complete!\n"
                f"Created: {created_count} configurations\n"
                f"Already existed: {updated_count} configurations\n"
                f"Skipped system fields: {skipped_count} fields\n"
                f"\n📋 You can now configure field requirements in Django Admin!"
            )
        )