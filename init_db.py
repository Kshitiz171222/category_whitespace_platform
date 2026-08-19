from database import engine, Base, SessionLocal
import models
from auth import get_password_hash

def init_database():
    print("Creating all database tables...")
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        # 1. Seed Category Tracks if they don't exist
        tracks = [
            {
                "name": "Track A — Existing Category (Sub-segment Scope)",
                "code": "track_a",
                "description": "Evaluates specific sub-segments where GCPL currently participates."
            },
            {
                "name": "Track B — New Category Entry (Parent Scope)",
                "code": "track_b",
                "description": "Evaluates parent-level new categories where GCPL can make a new entry."
            }
        ]
        
        for track_data in tracks:
            existing = db.query(models.CategoryTrack).filter(models.CategoryTrack.code == track_data["code"]).first()
            if not existing:
                print(f"Seeding track: {track_data['code']}")
                track = models.CategoryTrack(
                    name=track_data["name"],
                    code=track_data["code"],
                    description=track_data["description"]
                )
                db.add(track)
        
        # 2. Seed Default Users if they don't exist
        users = [
            {
                "username": "analyst",
                "password": "analyst123",
                "role": "analyst"
            },
            {
                "username": "approver",
                "password": "approver123",
                "role": "approver"
            }
        ]
        
        for user_data in users:
            existing = db.query(models.User).filter(models.User.username == user_data["username"]).first()
            if not existing:
                print(f"Seeding user: {user_data['username']} ({user_data['role']})")
                user = models.User(
                    username=user_data["username"],
                    hashed_password=get_password_hash(user_data["password"]),
                    role=user_data["role"]
                )
                db.add(user)
                
        db.commit()
        print("Database initialization completed successfully!")
    except Exception as e:
        db.rollback()
        print(f"Error initializing database: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    init_database()
