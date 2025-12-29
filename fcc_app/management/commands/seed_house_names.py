# your_app/management/commands/populate_house_data.py
from django.core.management.base import BaseCommand
from fcc_app.models import FCCHouseNames

class Command(BaseCommand):
    help = 'Populate the FCCHouseNames table with initial data'

    def handle(self, *args, **kwargs):
        houses = [
            {'house_name': 'Rabindra House', 'house_color': 'yellow'},
            {'house_name': 'Shahidullah House', 'house_color': 'red'},
            {'house_name': 'Fazlul Huq House', 'house_color': 'green'},
            {'house_name': 'Nazrul House', 'house_color': 'blue'},
        ]
        
        for house in houses:
            # Check if the house name already exists
            if not FCCHouseNames.objects.filter(house_name=house['house_name']).exists():
                # If not, create a new entry
                FCCHouseNames.objects.create(**house)
                self.stdout.write(self.style.SUCCESS(f"Created: {house['house_name']}"))
            else:
                self.stdout.write(self.style.WARNING(f"Skipped (already exists): {house['house_name']}"))
