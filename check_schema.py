"""
Check database schema for books table
"""

from app import create_app, db
from sqlalchemy import text

def check_schema():
    app, _ = create_app()
    with app.app_context():
        try:
            # Get table info
            result = db.session.execute(text("PRAGMA table_info(books)")).fetchall()
            
            print("Books table schema:")
            print("-" * 60)
            for row in result:
                print(f"{row[1]:20} {row[2]:15} PK={row[5]} NOTNULL={row[3]}")
            
        except Exception as e:
            print(f"Error: {str(e)}")

if __name__ == '__main__':
    check_schema()
