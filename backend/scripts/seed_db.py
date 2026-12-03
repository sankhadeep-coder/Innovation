import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from backend.app.database.session import init_db, SessionLocal
from backend.app.database.models import User, Camera
from backend.app.auth.security import get_password_hash

def seed():
    init_db()
    db = SessionLocal()

    # Seed Admin User
    admin = db.query(User).filter(User.username == "admin").first()
    if not admin:
        admin = User(
            username="admin",
            hashed_password=get_password_hash("admin123"),
            role="ADMIN",
            full_name="System Administrator",
        )
        db.add(admin)
        print("Created admin user (admin / admin123)")

    # Seed Investigator User
    investigator = db.query(User).filter(User.username == "investigator").first()
    if not investigator:
        investigator = User(
            username="investigator",
            hashed_password=get_password_hash("investigator123"),
            role="INVESTIGATOR",
            full_name="Lead Investigator",
        )
        db.add(investigator)
        print("Created investigator user (investigator / investigator123)")

    # Seed Resident User
    resident = db.query(User).filter(User.username == "resident").first()
    if not resident:
        resident = User(
            username="resident",
            hashed_password=get_password_hash("resident123"),
            role="RESIDENT",
            full_name="Apartment 304 Resident",
        )
        db.add(resident)
        print("Created resident user (resident / resident123)")

    # Seed Single Default Camera (Dynamic CCTV Camera Workspace)
    cam1 = db.query(Camera).filter(Camera.is_active == True).first()
    if not cam1:
        cam1 = Camera(
            name="Camera 1",
            location="Main Entrance",
            coverage_description="Primary CCTV vantage point coverage",
            timezone="UTC",
            clock_offset_ms=0,
        )
        db.add(cam1)
        print("Created default camera 'Camera 1'")

    db.commit()
    db.close()
    print("Database seeding completed successfully.")

if __name__ == "__main__":
    seed()
