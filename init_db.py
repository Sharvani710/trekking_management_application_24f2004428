import os
import sys
from datetime import date
from werkzeug.security import generate_password_hash

# Add the parent directory to sys.path to allow imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import app
from models import db, User, Trek, Booking, StaffProfile

def init_db():
    with app.app_context():
        print("Dropping all existing database tables...")
        db.drop_all()
        
        print("Recreating database tables...")
        db.create_all()

        print("Checking if admin user exists...")
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            print("Seeding admin user...")
            admin = User(
                username='admin',
                email='admin@trekmanager.com',
                password_hash=generate_password_hash('admin123'),
                role='admin',
                full_name='Admin User',
                is_active=True
            )
            db.session.add(admin)
            db.session.commit()
            print("Admin user seeded successfully!")

        print("Seeding trekker users...")
        john = User(
            username='john',
            email='john@gmail.com',
            password_hash=generate_password_hash('john123'),
            role='trekker',
            full_name='John Doe',
            phone='9876543210',
            address='123 Alpine Way, Boulder, CO',
            is_active=True
        )
        sara = User(
            username='sara',
            email='sara@gmail.com',
            password_hash=generate_password_hash('sara123'),
            role='trekker',
            full_name='Sara Smith',
            phone='9876543211',
            address='456 Summit Blvd, Denver, CO',
            is_active=True
        )
        db.session.add(john)
        db.session.add(sara)
        db.session.commit()
        print("Trekker users seeded successfully!")

        print("Seeding staff user...")
        staff1 = User(
            username='staff1',
            email='staff1@trekmanager.com',
            password_hash=generate_password_hash('staff123'),
            role='staff',
            full_name='Ram Kumar',
            phone='9876543212',
            address='789 Valley Rd, Dehradun, UK',
            is_active=True
        )
        db.session.add(staff1)
        db.session.commit()

        # Seed StaffProfile for staff1
        staff1_profile = StaffProfile(
            user_id=staff1.id,
            bio='Experienced trek guide with 5 years',
            experience_years=5,
            approval_status='Approved',
            approved_by=admin.id
        )
        db.session.add(staff1_profile)
        db.session.commit()
        print("Staff user and profile seeded successfully!")

        print("Seeding treks...")
        trek1 = Trek(
            name='Valley of Flowers',
            location='Uttarakhand',
            difficulty='Easy',
            duration_days=5,
            total_slots=20,
            available_slots=20,
            start_date=date(2025, 9, 1),
            end_date=date(2025, 9, 5),
            status='Open',
            price=2999.0,
            description='A beautiful easy trek in the valleys of Uttarakhand filled with wildflowers.',
            assigned_staff_id=staff1.id
        )
        trek2 = Trek(
            name='Roopkund Trek',
            location='Uttarakhand',
            difficulty='Hard',
            duration_days=8,
            total_slots=15,
            available_slots=15,
            start_date=date(2025, 10, 1),
            end_date=date(2025, 10, 8),
            status='Open',
            price=7999.0,
            description='A challenging trek to the mystery skeleton lake of Roopkund.',
            assigned_staff_id=staff1.id
        )
        trek3 = Trek(
            name='Hampta Pass',
            location='Himachal Pradesh',
            difficulty='Moderate',
            duration_days=6,
            total_slots=18,
            available_slots=18,
            start_date=date(2025, 11, 1),
            end_date=date(2025, 11, 6),
            status='Approved',
            price=5499.0,
            description='A beautiful pass crossing trek from Kullu valley to Spiti valley.',
            assigned_staff_id=None
        )
        trek4 = Trek(
            name='Kedarkantha',
            location='Uttarakhand',
            difficulty='Easy',
            duration_days=4,
            total_slots=25,
            available_slots=25,
            start_date=date(2025, 12, 1),
            end_date=date(2025, 12, 4),
            status='Pending',
            price=3999.0,
            description='A classic winter snow trek to the summit of Kedarkantha.',
            assigned_staff_id=None
        )
        trek5 = Trek(
            name='Chadar Trek',
            location='Ladakh',
            difficulty='Hard',
            duration_days=9,
            total_slots=10,
            available_slots=10,
            start_date=date(2026, 1, 15),
            end_date=date(2026, 1, 23),
            status='Closed',
            price=12999.0,
            description='A thrilling winter trek over the frozen Zanskar river in Ladakh.',
            assigned_staff_id=None
        )

        db.session.add_all([trek1, trek2, trek3, trek4, trek5])
        db.session.commit()
        print("Treks seeded successfully!")

        print("Seeding bookings...")
        booking1 = Booking(
            user_id=john.id,
            trek_id=trek1.id,
            status='Booked',
            payment_status='Pending'
        )
        booking2 = Booking(
            user_id=sara.id,
            trek_id=trek2.id,
            status='Booked',
            payment_status='Pending'
        )
        db.session.add(booking1)
        db.session.add(booking2)
        db.session.commit()

        # Update available slots after bookings
        trek1.available_slots = 19
        trek2.available_slots = 14
        db.session.commit()
        print("Bookings seeded and trek available slots updated successfully!")

        print("Database initialization and seeding completed successfully!")

if __name__ == '__main__':
    init_db()
