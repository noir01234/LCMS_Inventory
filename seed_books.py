"""
Seed the database with 100 sample books
"""
from app import create_app, db
from app.models.book_model import Book
from datetime import datetime
import random

# Sample book data with realistic titles, authors, and subjects
BOOKS_DATA = [
    # Literature & Fiction
    ("To Kill a Mockingbird", "Harper Lee", "Fiction", "978-0-06-112008-4"),
    ("1984", "George Orwell", "Fiction", "978-0-452-28423-4"),
    ("Pride and Prejudice", "Jane Austen", "Fiction", "978-0-14-143951-8"),
    ("The Great Gatsby", "F. Scott Fitzgerald", "Fiction", "978-0-7432-7356-5"),
    ("Harry Potter and the Sorcerer's Stone", "J.K. Rowling", "Fiction", "978-0-439-70818-8"),
    ("The Catcher in the Rye", "J.D. Salinger", "Fiction", "978-0-316-76948-0"),
    ("The Hobbit", "J.R.R. Tolkien", "Fiction", "978-0-547-92822-7"),
    ("Animal Farm", "George Orwell", "Fiction", "978-0-452-28424-1"),
    ("Lord of the Flies", "William Golding", "Fiction", "978-0-399-50148-7"),
    ("The Chronicles of Narnia", "C.S. Lewis", "Fiction", "978-0-06-023481-4"),
    
    # Science & Technology
    ("Introduction to Algorithms", "Thomas H. Cormen", "Computer Science", "978-0-262-03384-8"),
    ("Clean Code", "Robert C. Martin", "Computer Science", "978-0-13-235088-4"),
    ("The Pragmatic Programmer", "Andrew Hunt", "Computer Science", "978-0-201-61622-4"),
    ("Design Patterns", "Erich Gamma", "Computer Science", "978-0-201-63361-0"),
    ("Code Complete", "Steve McConnell", "Computer Science", "978-0-735-61967-8"),
    ("Python Crash Course", "Eric Matthes", "Computer Science", "978-1-59327-928-8"),
    ("JavaScript: The Good Parts", "Douglas Crockford", "Computer Science", "978-0-596-51774-8"),
    ("A Brief History of Time", "Stephen Hawking", "Physics", "978-0-553-38016-3"),
    ("The Selfish Gene", "Richard Dawkins", "Biology", "978-0-19-286092-7"),
    ("Cosmos", "Carl Sagan", "Astronomy", "978-0-345-53943-4"),
    
    # Mathematics
    ("Calculus: Early Transcendentals", "James Stewart", "Mathematics", "978-1-285-74155-0"),
    ("Linear Algebra and Its Applications", "Gilbert Strang", "Mathematics", "978-0-980-23277-9"),
    ("Introduction to Probability", "Dimitri P. Bertsekas", "Mathematics", "978-1-886529-23-6"),
    ("Discrete Mathematics", "Kenneth Rosen", "Mathematics", "978-0-073-38309-5"),
    ("Abstract Algebra", "David S. Dummit", "Mathematics", "978-0-471-43334-7"),
    
    # History & Social Sciences
    ("Sapiens: A Brief History of Humankind", "Yuval Noah Harari", "History", "978-0-062-31609-8"),
    ("Guns, Germs, and Steel", "Jared Diamond", "History", "978-0-393-31755-8"),
    ("The Diary of a Young Girl", "Anne Frank", "History", "978-0-553-57712-9"),
    ("Thinking, Fast and Slow", "Daniel Kahneman", "Psychology", "978-0-374-53355-7"),
    ("The Social Animal", "Elliot Aronson", "Psychology", "978-1-429-23341-8"),
    
    # Business & Economics
    ("Think and Grow Rich", "Napoleon Hill", "Business", "978-1-585-42433-9"),
    ("Rich Dad Poor Dad", "Robert Kiyosaki", "Finance", "978-1-612-68005-5"),
    ("The Lean Startup", "Eric Ries", "Business", "978-0-307-88789-4"),
    ("Good to Great", "Jim Collins", "Business", "978-0-066-62099-2"),
    ("The Intelligent Investor", "Benjamin Graham", "Finance", "978-0-060-55566-5"),
    
    # Philosophy
    ("Meditations", "Marcus Aurelius", "Philosophy", "978-0-14-044933-4"),
    ("The Republic", "Plato", "Philosophy", "978-0-14-044914-3"),
    ("Thus Spoke Zarathustra", "Friedrich Nietzsche", "Philosophy", "978-0-14-044118-5"),
    ("Man's Search for Meaning", "Viktor Frankl", "Philosophy", "978-0-807-01427-1"),
    ("The Art of War", "Sun Tzu", "Philosophy", "978-1-599-86989-4"),
    
    # Filipino Literature & Culture
    ("Noli Me Tangere", "Jose Rizal", "Filipino Literature", "978-971-23-2644-1"),
    ("El Filibusterismo", "Jose Rizal", "Filipino Literature", "978-971-23-2645-8"),
    ("Mga Ibong Mandaragit", "Amado V. Hernandez", "Filipino Literature", "978-971-508-234-5"),
    ("Dekada '70", "Lualhati Bautista", "Filipino Literature", "978-971-23-3345-6"),
    ("Smaller and Smaller Circles", "F.H. Batacan", "Filipino Literature", "978-971-550-456-3"),
    
    # Additional Science Books
    ("Chemistry: The Central Science", "Theodore Brown", "Chemistry", "978-0-134-41423-2"),
    ("Campbell Biology", "Jane Reece", "Biology", "978-0-321-77565-8"),
    ("Fundamentals of Physics", "David Halliday", "Physics", "978-1-118-23072-5"),
    ("Organic Chemistry", "Paula Bruice", "Chemistry", "978-0-321-80322-1"),
    ("Molecular Biology of the Cell", "Bruce Alberts", "Biology", "978-0-815-34464-3"),
    
    # Engineering
    ("Engineering Mechanics", "J.L. Meriam", "Engineering", "978-1-118-80771-5"),
    ("Fundamentals of Electric Circuits", "Charles Alexander", "Engineering", "978-0-078-02856-5"),
    ("Thermodynamics: An Engineering Approach", "Yunus Cengel", "Engineering", "978-0-073-39817-4"),
    ("Mechanics of Materials", "Ferdinand Beer", "Engineering", "978-0-073-39806-8"),
    ("Digital Design", "M. Morris Mano", "Engineering", "978-0-134-54914-2"),
    
    # Reference & Dictionaries
    ("Merriam-Webster Dictionary", "Merriam-Webster", "Reference", "978-0-877-79230-8"),
    ("The Oxford English Dictionary", "Oxford University Press", "Reference", "978-0-198-61186-8"),
    ("Roget's Thesaurus", "Peter Roget", "Reference", "978-0-062-73020-4"),
    ("The Chicago Manual of Style", "University of Chicago Press", "Reference", "978-0-226-10420-1"),
    ("World Atlas", "National Geographic", "Reference", "978-1-426-21858-8"),
    
    # Arts & Music
    ("The Story of Art", "E.H. Gombrich", "Art", "978-0-714-83247-7"),
    ("Ways of Seeing", "John Berger", "Art", "978-0-140-13515-1"),
    ("Music Theory for Computer Musicians", "Michael Hewitt", "Music", "978-1-598-63503-4"),
    ("The Rest is Noise", "Alex Ross", "Music", "978-0-312-42771-9"),
    ("History of Western Art", "Anthony Mason", "Art", "978-1-405-34611-4"),
    
    # Health & Medicine
    ("Gray's Anatomy", "Henry Gray", "Medicine", "978-0-443-06684-9"),
    ("The Body Keeps the Score", "Bessel van der Kolk", "Psychology", "978-0-143-12774-1"),
    ("Being Mortal", "Atul Gawande", "Medicine", "978-0-805-09518-4"),
    ("The Emperor of All Maladies", "Siddhartha Mukherjee", "Medicine", "978-1-439-17009-7"),
    ("Complications", "Atul Gawande", "Medicine", "978-0-312-42171-7"),
    
    # Education & Teaching
    ("Pedagogy of the Oppressed", "Paulo Freire", "Education", "978-0-826-41276-8"),
    ("How Children Learn", "John Holt", "Education", "978-0-201-48402-9"),
    ("The Courage to Teach", "Parker Palmer", "Education", "978-0-787-99911-6"),
    ("Understanding by Design", "Grant Wiggins", "Education", "978-1-416-60078-6"),
    ("Mindset", "Carol Dweck", "Education", "978-0-345-47232-8"),
    
    # Language & Linguistics
    ("The Power of Babel", "John McWhorter", "Linguistics", "978-0-060-52085-2"),
    ("The Language Instinct", "Steven Pinker", "Linguistics", "978-0-061-33646-7"),
    ("Made in America", "Bill Bryson", "Language", "978-0-380-71381-7"),
    ("The Mother Tongue", "Bill Bryson", "Language", "978-0-380-71543-9"),
    ("Words and Rules", "Steven Pinker", "Linguistics", "978-0-465-07270-6"),
    
    # Environment & Nature
    ("Silent Spring", "Rachel Carson", "Environment", "978-0-618-24906-0"),
    ("The Sixth Extinction", "Elizabeth Kolbert", "Environment", "978-0-805-09299-2"),
    ("A Sand County Almanac", "Aldo Leopold", "Nature", "978-0-345-34505-2"),
    ("The Hidden Life of Trees", "Peter Wohlleben", "Nature", "978-1-771-64248-4"),
    ("Braiding Sweetgrass", "Robin Wall Kimmerer", "Nature", "978-1-571-31356-0"),
    
    # Poetry & Drama
    ("The Complete Works of William Shakespeare", "William Shakespeare", "Drama", "978-0-517-05361-2"),
    ("The Waste Land and Other Poems", "T.S. Eliot", "Poetry", "978-0-156-94870-8"),
    ("Leaves of Grass", "Walt Whitman", "Poetry", "978-0-553-21116-5"),
    ("The Canterbury Tales", "Geoffrey Chaucer", "Poetry", "978-0-140-42438-7"),
    ("Paradise Lost", "John Milton", "Poetry", "978-0-140-42439-4"),
    
    # Religion & Spirituality
    ("The Bhagavad Gita", "Krishna-Dwaipayana Vyasa", "Religion", "978-1-586-38019-7"),
    ("The Tao Te Ching", "Lao Tzu", "Philosophy", "978-0-061-14268-2"),
    ("Mere Christianity", "C.S. Lewis", "Religion", "978-0-060-65292-9"),
    ("The Power of Now", "Eckhart Tolle", "Spirituality", "978-1-577-31480-6"),
    ("Siddhartha", "Hermann Hesse", "Spirituality", "978-0-553-20884-4"),
]

def seed_books():
    """Generate 100 books with random quantities"""
    result = create_app()
    app = result[0] if isinstance(result, tuple) else result
    
    with app.app_context():
        try:
            from app.models.book_model import Category
            
            print("Setting up categories...")
            # Get or create categories
            categories = {}
            category_names = set(subject for _, _, subject, _ in BOOKS_DATA)
            
            for cat_name in category_names:
                cat = Category.query.filter_by(name=cat_name).first()
                if not cat:
                    cat = Category(name=cat_name, description=f"{cat_name} books collection")
                    db.session.add(cat)
                    db.session.flush()  # Get the ID
                categories[cat_name] = cat.category_id
            
            db.session.commit()
            print(f"  Created {len(categories)} categories")
            
            print("\nGenerating 100 sample books...")
            books_created = 0
            total_copies = 0
            
            for title, author, subject, isbn in BOOKS_DATA:
                # Random quantity between 1 and 15
                quantity = random.randint(1, 15)
                total_copies += quantity
                
                # Generate unique book_id (accession number)
                book_id = f"BK{str(books_created + 1).zfill(5)}"
                
                book = Book(
                    book_id=book_id,
                    title=title,
                    author=author,
                    isbn=isbn,
                    category_id=categories[subject],
                    quantity=quantity,
                    available_copies=quantity,  # All copies available initially
                    published_year=random.randint(1990, 2024),
                    copyright_year=random.randint(1990, 2024),
                    pages=random.randint(100, 800),
                    price=round(random.uniform(199.00, 1999.00), 2)
                )
                
                db.session.add(book)
                books_created += 1
                
                if books_created % 10 == 0:
                    print(f"  Created {books_created} books...")
            
            db.session.commit()
            print(f"\n✅ Successfully created {books_created} books!")
            print(f"   Total copies: {total_copies}")
            
        except Exception as e:
            db.session.rollback()
            print(f"\n❌ Error seeding books: {e}")
            raise

if __name__ == '__main__':
    seed_books()
