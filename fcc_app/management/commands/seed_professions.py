from django.core.management.base import BaseCommand
from django.utils.text import slugify
from fcc_app.models import ProfessionType, ProfessionSubType

profession_data = {
    1: {"name": "Military Officer", "subtypes": [
        {"name": "Army Officer"},
        {"name": "Navy Officer"},
        {"name": "Air Force Officer"},
    ]},
    2: {"name": "Doctor", "subtypes": [
        {"name": "Surgeon"},
        {"name": "Pediatrician"},
        {"name": "General Practitioner"},
        {"name": "Psychiatrist"},
    ]},
    3: {"name": "Engineer", "subtypes": [
        {"name": "Civil Engineer"},
        {"name": "Mechanical Engineer"},
        {"name": "Electrical Engineer"},
        {"name": "Software Engineer"},
    ]},
    4: {"name": "Teacher", "subtypes": [
        {"name": "Science Teacher"},
        {"name": "Mathematics Teacher"},
        {"name": "Physical Training Instructor"},
        {"name": "History Teacher"},
    ]},
    5: {"name": "Lawyer", "subtypes": [
        {"name": "Criminal Lawyer"},
        {"name": "Corporate Lawyer"},
        {"name": "Family Lawyer"},
        {"name": "Military Legal Advisor"},
    ]},
    6: {"name": "Scientist", "subtypes": [
        {"name": "Biologist"},
        {"name": "Physicist"},
        {"name": "Chemist"},
        {"name": "Research Scientist"},
    ]},
    7: {"name": "Pilot", "subtypes": [
        {"name": "Fighter Pilot"},
        {"name": "Commercial Pilot"},
        {"name": "Helicopter Pilot"},
        {"name": "Test Pilot"},
    ]},
    8: {"name": "Police Officer", "subtypes": [
        {"name": "Traffic Police"},
        {"name": "Detective"},
        {"name": "Cybercrime Investigator"},
        {"name": "SWAT Officer"},
    ]},
    9: {"name": "Accountant", "subtypes": [
        {"name": "Tax Accountant"},
        {"name": "Auditor"},
        {"name": "Forensic Accountant"},
    ]},
    10: {"name": "Software Developer", "subtypes": [
        {"name": "Frontend Developer"},
        {"name": "Backend Developer"},
        {"name": "Mobile App Developer"},
        {"name": "Game Developer"},
    ]},
}

class Command(BaseCommand):
    help = "Seed ProfessionType and ProfessionSubType data"

    def handle(self, *args, **options):
        self.stdout.write("Seeding ProfessionType and ProfessionSubType...")

        for prof_type_id, prof_type_data in profession_data.items():
            prof_type_obj, created = ProfessionType.objects.get_or_create(
                name=prof_type_data["name"],
                defaults={
                    "slug": slugify(prof_type_data["name"]),
                }
            )
            if created:
                self.stdout.write(f"Created ProfessionType: {prof_type_obj.name}")
            else:
                self.stdout.write(f"ProfessionType exists: {prof_type_obj.name}")

            for subtype in prof_type_data["subtypes"]:
                sub_name = subtype["name"]
                sub_slug = slugify(sub_name)
                prof_subtype_obj, created = ProfessionSubType.objects.get_or_create(
                    profession_type=prof_type_obj,
                    name=sub_name,
                    defaults={"slug": sub_slug}
                )
                if created:
                    self.stdout.write(f"  Created ProfessionSubType: {prof_subtype_obj.name}")
                else:
                    self.stdout.write(f"  ProfessionSubType exists: {prof_subtype_obj.name}")

        self.stdout.write(self.style.SUCCESS("Seeding complete!"))
