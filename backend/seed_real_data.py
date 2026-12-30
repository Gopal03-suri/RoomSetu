import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'roomsetu_backend.settings')
django.setup()

from users.models import User
from properties.models import Property
from chat.models import Chat, Message

def seed():
    # 1. Get or create owner 'priya' and 'vikram'
    priya, _ = User.objects.get_or_create(
        username='priya',
        defaults={
            'email': 'owner@roomsetu.com',
            'first_name': 'Priya',
            'last_name': 'Sharma',
            'role': 'owner',
            'city': 'Pune'
        }
    )
    if not priya.password:
        priya.set_password('Password123!')
        priya.save()

    vikram, _ = User.objects.get_or_create(
        username='vikram_owner',
        defaults={
            'email': 'vikram.mehta@roomsetu.com',
            'first_name': 'Vikram',
            'last_name': 'Mehta',
            'role': 'owner',
            'city': 'Pune'
        }
    )
    if not vikram.password:
        vikram.set_password('Password123!')
        vikram.save()

    tenant_arjun, _ = User.objects.get_or_create(
        username='arjun',
        defaults={
            'email': 'tenant@roomsetu.com',
            'first_name': 'Arjun',
            'last_name': 'Mehta',
            'role': 'tenant',
            'city': 'Pune'
        }
    )
    if not tenant_arjun.password:
        tenant_arjun.set_password('Password123!')
        tenant_arjun.save()

    # Clear old basic sample properties to seed fresh rich ones
    Property.objects.all().delete()

    sample_properties = [
        {
            'title': 'Cozy 2BHK near Hinjewadi IT Park Phase 1',
            'location': 'Hinjewadi, Pune',
            'rent': 18500,
            'deposit': 37000,
            'property_type': 'Flat',
            'suitable_for': 'Working Professionals',
            'furnished': 'Furnished',
            'gender': 'Any',
            'status': 'available',
            'rooms': 2,
            'bathrooms': 2,
            'amenities': ['WiFi', 'AC', 'Gym', 'Parking', 'Power Backup'],
            'image': 'https://images.unsplash.com/photo-1522708323590-d24dbb6b0267?w=600',
            'description': 'Ideal for software engineers working in Hinjewadi Phase 1 & 2. Gated society with swimming pool, 24/7 security, high speed WiFi and dedicated covered parking.',
            'owner': priya,
            'compatibility': 94
        },
        {
            'title': 'Furnished Single Room for College Student',
            'location': 'Kothrud, Pune',
            'rent': 6500,
            'deposit': 13000,
            'property_type': 'Room',
            'suitable_for': 'Students',
            'furnished': 'Furnished',
            'gender': 'Boys',
            'status': 'available',
            'rooms': 1,
            'bathrooms': 1,
            'amenities': ['WiFi', 'Laundry', 'Meals', 'Power Backup'],
            'image': 'https://images.unsplash.com/photo-1631049307264-da0ec9d70304?w=600',
            'description': 'Walking distance from MIT World Peace University and Cummins College. Includes study desk, chair, wardrobe, and high-speed fibre internet. Peaceful study environment.',
            'owner': vikram,
            'compatibility': 88
        },
        {
            'title': 'Independent 3BHK Bungalow with Private Garden',
            'location': 'Gangapur Road, Nashik',
            'rent': 32000,
            'deposit': 64000,
            'property_type': 'Bungalow',
            'suitable_for': 'Family',
            'furnished': 'Semi-Furnished',
            'gender': 'Family',
            'status': 'rented',  # Rented property demonstration
            'rooms': 3,
            'bathrooms': 3,
            'amenities': ['Parking', 'Garden', 'Power Backup', 'Security'],
            'image': 'https://images.unsplash.com/photo-1600596542815-ffad4c1539a9?w=600',
            'description': 'Spacious and elegant independent bungalow with large private lawn, covered car porch, and solar water heating. Quiet and secure residential locality.',
            'owner': priya,
            'compatibility': 91
        },
        {
            'title': 'Luxury 3BHK High-Rise Apartment in Baner',
            'location': 'Baner, Pune',
            'rent': 28000,
            'deposit': 56000,
            'property_type': 'Apartment',
            'suitable_for': 'Family',
            'furnished': 'Furnished',
            'gender': 'Family',
            'status': 'available',
            'rooms': 3,
            'bathrooms': 3,
            'amenities': ['WiFi', 'AC', 'Swimming Pool', 'Security', 'Gym', 'Balcony'],
            'image': 'https://images.unsplash.com/photo-1536376072261-38c75010e6c9?w=600',
            'description': 'Modern high-rise apartment with panoramic hillside views, clubhouse, gym, and kids play area. In close proximity to top schools, hospitals, and Balewadi High Street.',
            'owner': vikram,
            'compatibility': 86
        },
        {
            'title': 'Twin Sharing Room in Premium Girls PG',
            'location': 'Viman Nagar, Pune',
            'rent': 5500,
            'deposit': 11000,
            'property_type': 'PG',
            'suitable_for': 'Students',
            'furnished': 'Furnished',
            'gender': 'Girls',
            'status': 'rented',  # Rented PG demonstration
            'rooms': 1,
            'bathrooms': 1,
            'amenities': ['WiFi', 'Meals', 'Laundry', 'Security'],
            'image': 'https://images.unsplash.com/photo-1505691938895-1758d7feb511?w=600',
            'description': 'Safe and sanitized paying guest accommodation for female students and interns. 3 meals daily included, biometric entry, and CCTV surveillance.',
            'owner': priya,
            'compatibility': 82
        },
        {
            'title': 'Studio Flat near EON IT Park Kharadi',
            'location': 'Kharadi, Pune',
            'rent': 14000,
            'deposit': 28000,
            'property_type': 'Flat',
            'suitable_for': 'Working Professionals',
            'furnished': 'Furnished',
            'gender': 'Any',
            'status': 'available',
            'rooms': 1,
            'bathrooms': 1,
            'amenities': ['WiFi', 'AC', 'Security', 'Parking', 'Power Backup'],
            'image': 'https://images.unsplash.com/photo-1600607687644-c7171b42498f?w=600',
            'description': 'Compact and fully furnished studio apartment for working professionals. Close to World Trade Center and EON Free Zone. Move-in ready with fridge and washing machine.',
            'owner': vikram,
            'compatibility': 90
        }
    ]

    for p in sample_properties:
        Property.objects.create(**p)

    print(f"Successfully seeded {len(sample_properties)} real properties in SQLite DB!")

    # 2. Seed a real chat conversation
    Chat.objects.all().delete()
    chat = Chat.objects.create()
    chat.participants.add(tenant_arjun, priya)
    Message.objects.create(chat=chat, sender=tenant_arjun, text="Hi Priya, is the 2BHK in Hinjewadi available for next month?")
    Message.objects.create(chat=chat, sender=priya, text="Hello Arjun! Yes, it is vacant and ready for immediate move-in.")
    print("Successfully seeded 1 real active chat conversation in SQLite DB!")

if __name__ == '__main__':
    seed()
