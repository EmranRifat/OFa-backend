# import os
# import uuid
# import random
# from django.utils import timezone
# from django.conf import settings
# from django.core.management.base import BaseCommand
# from faker import Faker
# from users.models import User, Role, UserRole
# from fcc_app.models import (
#     FCCDetails, PersonalDetails, Education, Profession,
#     Achievement, MaritalDetails, NextGenDetails, Images
# )


# class Command(BaseCommand):
#     help = 'Seeds the database with user data and related details, meeting specific role distribution criteria'

#     def handle(self, *args, **options):
#         self.create_roles(['Master Admin', 'Batch Admin', 'General User'])
#         self.seed_users_with_details()
#         #("Users and related data have been seeded successfully!")

#         # Fetch and display users from batches 1 to 7
#         self.display_users_in_batches()

#     def create_roles(self, role_names):
#         """
#         Create roles if they do not exist.
#         """
#         for name in role_names:
#             Role.objects.get_or_create(name=name)
#         self.stdout.write(self.style.SUCCESS('Roles have been created or updated.'))

#     def get_random_image(self):
#         """
#         Fetch a random image path from the `media/images` directory.
#         """
#         images_path = os.path.join(settings.MEDIA_ROOT, 'images')
#         if os.path.exists(images_path) and os.listdir(images_path):
#             return os.path.join('images', random.choice(os.listdir(images_path)))
#         return None  # Return None if no images are available

#     def seed_users_with_details(self):
#         """
#         Seed users with related data including roles, details, and images.
#         """
#         faker = Faker()
#         common_password = "Secure@123"
#         current_year = timezone.now().year
#         years_difference = current_year - 1959
#         batch_numbers = list(range(1, years_difference + 1))

#         admin_role = Role.objects.get(name="Master Admin")
#         representative_role = Role.objects.get(name="Batch Admin")
#         normal_user_role = Role.objects.get(name="General User")

#         admin_assigned = 0
#         total_users_per_batch = 5  # 1 Batch Admin, 4 Normal Users

#         # Define hardcoded years for the first 4 batches
#         hardcoded_batches = {
#             1: {"from_year": 1958, "to_year": 1960},
#             2: {"from_year": 1958, "to_year": 1961},
#             3: {"from_year": 1958, "to_year": 1962},
#             4: {"from_year": 1958, "to_year": 1963},
#         }

#         for batch_number in batch_numbers:
#             # Determine from_year and to_year based on batch number
#             if batch_number in hardcoded_batches:
#                 year_range = hardcoded_batches[batch_number]
#             elif batch_number >= 5:
#                 from_year = 1960 + batch_number - 7
#                 to_year = 1960 + batch_number - 1
#                 year_range = {"from_year": from_year, "to_year": to_year}
#             else:
#                 continue  # Skip invalid batches

#             from_year = year_range['from_year']
#             to_year = year_range['to_year']

#             batch_users = []
#             representative_assigned = False

#             for i in range(total_users_per_batch):
#                 # Create user
#                 user = User(
#                     uuid=uuid.uuid4(),
#                     username=faker.user_name(),
#                     cadet_name=faker.name(),
#                     email=faker.email(),
#                     email_verified=faker.boolean(),
#                     batch_number=batch_number,
#                     profile_status=random.choice([0, 1]),
#                     is_password_set=True,
#                     is_superuser=False,
#                     created_at=faker.date_time_this_decade(),
#                     updated_at=faker.date_time_this_decade(),
#                     lock_profile=faker.boolean(),
#                 )
#                 user.set_password(common_password)
#                 user.save()
#                 batch_users.append(user)

#                 # Create related FCCDetails
#                 FCCDetails.objects.create(
#                     user=user,
#                     cadet_name=user.cadet_name,
#                     batch_number=batch_number,
#                     house=random.choice(['Rabindra House', 'Shahidullah House', 'Fazlul Huq House', 'Nazrul House']),
#                     from_year=from_year,
#                     to_year=to_year,
#                 )

#                 # Create related PersonalDetails
#                 PersonalDetails.objects.create(
#                     user=user,
#                     full_name=faker.name(),
#                     date_of_birth=faker.date_of_birth(minimum_age=18, maximum_age=60),
#                     cell=faker.phone_number(),
#                     whatsapp=faker.phone_number(),
#                     website=faker.url(),
#                     social_media={"LinkedIn": faker.url(), "Facebook": faker.url()},
#                     present_address=faker.address(),
#                     permanent_address=faker.address(),
#                 )

#                 # Create related Education
#                 Education.objects.create(
#                     user=user,
#                     college_name=faker.company(),
#                     qualification=random.choice(['Bachelor', 'Master', 'PhD']),
#                     subject=faker.word(),
#                     passing_year=current_year - batch_number + random.randint(1, 3),
#                     current=faker.boolean(),
#                 )

#                 # Create related Profession
#                 Profession.objects.create(
#                     user=user,
#                     organization_name=faker.company(),
#                     department=faker.word(),
#                     designation=faker.job(),
#                     from_year=from_year,
#                     to_year=None if faker.boolean() else from_year + random.randint(1, 5),
#                     current=faker.boolean(),
#                 )

#                 # Create related Achievement
#                 Achievement.objects.create(
#                     user=user,
#                     title=faker.sentence(),
#                     description=faker.text(),
#                 )

#                 # Create related MaritalDetails
#                 MaritalDetails.objects.create(
#                     user=user,
#                     marital_status=random.choice([0, 1, 2, 3, 4]),
#                     spouse_name=faker.name() if random.choice([True, False]) else None,
#                     spouse_profession=faker.job() if random.choice([True, False]) else None,
#                     spouse_dob=faker.date_of_birth(minimum_age=18, maximum_age=60) if random.choice([True, False]) else None,
#                     spouse_blood_group=random.choice(range(8)),
#                     date_of_marriage=faker.date_this_century() if random.choice([True, False]) else None,
#                 )

#                 # Create related NextGenDetails
#                 for _ in range(random.randint(0, 3)):
#                     NextGenDetails.objects.create(
#                         user=user,
#                         name=faker.name(),
#                         sex=random.choice([0, 1, 2]),
#                         dob=faker.date_of_birth(minimum_age=1, maximum_age=18),
#                         blood_group=random.choice(range(8)),
#                     )

#                 # Create related Images using a random image from the media folder
#                 random_portrait = self.get_random_image()
#                 random_family = self.get_random_image()
#                 Images.objects.create(
#                     user=user,
#                     portrait_image=random_portrait if random_portrait else faker.image_url(),
#                     family_image=random_family if random_family else faker.image_url(),
#                 )

#                 # Assign Batch Admin role if not already assigned
#                 if not representative_assigned:
#                     UserRole.objects.create(user=user, role=representative_role)
#                     representative_assigned = True
#                 else:
#                     UserRole.objects.create(user=user, role=normal_user_role)

#             # Assign Master Admin roles to first two users
#             if admin_assigned < 2:
#                 for admin_user in batch_users[:2]:
#                     if not UserRole.objects.filter(user=admin_user, role=admin_role).exists():
#                         UserRole.objects.create(user=admin_user, role=admin_role)
#                         admin_assigned += 1

#             #(f"Batch {batch_number} has been seeded with 1 Batch Admin and {total_users_per_batch - 1} Normal Users.")


#     def display_users_in_batches(self):
#         """
#         Fetch and display users from batches 1 to 7.
#         """
#         users = User.objects.filter(batch_number__gte=1, batch_number__lte=7).order_by('batch_number')
#         for user in users:
#             #(f"Batch: {user.batch_number}, Username: {user.username}, Name: {user.cadet_name}, Email: {user.email}")
