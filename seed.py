from app import app, db, Book
def run():
    with app.app_context():
        db.drop_all(); db.create_all()
        books = [
            Book(title="Clean Code", author="Robert Martin", category="Tech", isbn="901", quantity=10, total_stock=10),
            Book(title="Atomic Habits", author="James Clear", category="Self-Help", isbn="902", quantity=15, total_stock=15),
            Book(title="Dune", author="Frank Herbert", category="Sci-Fi", isbn="903", quantity=5, total_stock=5)
        ]
        db.session.add_all(books); db.session.commit()
        print("✅ Database & Books Initialized!")
if __name__ == "__main__": run()