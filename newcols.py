from app import app
from models import db
from sqlalchemy import text

with app.app_context():
    try:
        with db.engine.connect() as conn:
            conn.execute(text('ALTER TABLE lunch_batch_members ADD COLUMN status VARCHAR(20) DEFAULT "pending"'))
            conn.commit()
        print('Added status column')
    except Exception as e:
        print(f'Status column error: {e}')
    
    try:
        with db.engine.connect() as conn:
            conn.execute(text('ALTER TABLE lunch_batch_members ADD COLUMN checked_in_at DATETIME'))
            conn.commit()
        print('Added checked_in_at column')
    except Exception as e:
        print(f'checked_in_at column error: {e}')