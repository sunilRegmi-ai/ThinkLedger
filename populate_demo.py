import os
import django
import random
from datetime import timedelta
from django.utils import timezone

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'thingledger_proj.settings')
django.setup()

from inventory.models import Category, Device, LabLocation
from issuance.models import Issuance
from accounts.models import User

def populate():
    # 1. Categories
    cats = ['Sensors', 'Microcontrollers', 'Actuators', 'Lab Tools', 'Kits']
    cat_objs = []
    for c in cats:
        obj, _ = Category.objects.get_or_create(name=c)
        cat_objs.append(obj)

    # 2. Locations
    locs = ['Main Lab', 'Electronics Studio', 'Robotics Bay']
    loc_objs = []
    for l in locs:
        obj, _ = LabLocation.objects.get_or_create(name=l)
        loc_objs.append(obj)

    # 3. Devices
    devices_data = [
        ('Arduino UNO R3', 'Microcontrollers'),
        ('ESP32 DevKit V1', 'Microcontrollers'),
        ('DHT22 Temperature Sensor', 'Sensors'),
        ('HC-SR04 Ultrasonic', 'Sensors'),
        ('Raspberry Pi 4 (4GB)', 'Microcontrollers'),
        ('Soldering Station', 'Lab Tools'),
        ('Oscilloscope', 'Lab Tools'),
        ('Servo Motor SG90', 'Actuators'),
    ]

    device_objs = []
    for name, cat_name in devices_data:
        cat = Category.objects.get(name=cat_name)
        loc = random.choice(loc_objs)
        sn = f"SN-{random.randint(1000, 9999)}"
        rfid = f"RFID-{random.randint(100000, 999999)}"
        
        d, created = Device.objects.get_or_create(
            serial_number=sn,
            defaults={
                'name': name,
                'category': cat,
                'rfid_qr_code': rfid,
                'lab_location': loc,
                'quantity': 5,
                'status': 'available' if random.random() > 0.3 else 'issued'
            }
        )
        device_objs.append(d)

    # 4. Students
    for i in range(1, 4):
        username = f'student{i}'
        if not User.objects.filter(username=username).exists():
            u = User.objects.create_user(username, f'{username}@example.com', 'student123', role='STUDENT')
            u.student_id = f'S100{i}'
            u.save()

    # 5. Active Issuances
    students = User.objects.filter(role='STUDENT')
    issued_devices = Device.objects.filter(status='issued')
    
    for d in issued_devices:
        s = random.choice(students)
        Issuance.objects.get_or_create(
            device=d,
            issued_to=s,
            status='active',
            due_date=timezone.now() + timedelta(days=7),
            condition_on_issue='good'
        )

    print("Demo data populated successfully!")

if __name__ == '__main__':
    populate()
