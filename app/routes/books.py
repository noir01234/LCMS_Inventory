from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app.models.book_model import Book, Category
from app import db
from app.socket_events import broadcast_book_added, broadcast_book_updated, broadcast_book_deleted

books_bp = Blueprint('books', __name__)

@books_bp.route('/')
@login_required
def list_books():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '', type=str)
    category_id = request.args.get('category', type=int)
    availability = request.args.get('availability', '', type=str)
    
    query = Book.query.filter_by(is_active=True)
    
    if search:
        query = query.filter(
            (Book.title.contains(search)) |
            (Book.author.contains(search)) |
            (Book.isbn.contains(search)) |
            (Book.book_id.contains(search))
        )
    
    if category_id:
        query = query.filter_by(category_id=category_id)
    
    if availability == 'available':
        query = query.filter(Book.available_copies > 0)
    elif availability == 'borrowed':
        query = query.filter(Book.available_copies == 0)
    
    books = query.order_by(Book.title).paginate(
        page=page, per_page=15, error_out=False
    )
    
    categories = Category.query.order_by(Category.name).all()
    
    return render_template('books/list.html', 
                         books=books, 
                         categories=categories,
                         search=search,
                         selected_category=category_id)

@books_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_book():
    wants_json = request.is_json or request.headers.get('X-Requested-With') == 'XMLHttpRequest' or 'application/json' in request.accept_mimetypes
    if not current_user.is_admin():
        if wants_json:
            return jsonify({'success': False, 'message': 'Access denied. Admin privileges required.'})
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('books.list_books'))

    if request.method == 'POST':
        # Debug logging
        try:
            print('[ADD_BOOK] Incoming form:', dict(request.form))
        except Exception:
            pass
        book_id = request.form.get('book_id', '').strip()
        title = request.form.get('title', '').strip()
        author = request.form.get('author', '').strip()
        isbn = request.form.get('isbn', '').strip()
        # accept category_name (preferred) or category_id (fallback)
        category_name = (request.form.get('category_name') or '').strip()
        category_id = request.form.get('category_id')
        quantity = request.form.get('quantity', type=int)

        # Validation
        if not all([book_id, title, author, quantity]) or (not category_name and not category_id):
            error_msg = 'All required fields must be filled.'
            if wants_json:
                return jsonify({'success': False, 'message': error_msg})
            flash(error_msg, 'error')
            return render_template('books/add.html', categories=Category.query.all())

        # Resolve category by name (create if not exists) or by id
        category = None
        if category_name:
            category = Category.query.filter(Category.name.ilike(category_name)).first()
            if not category:
                category = Category(name=category_name)
                db.session.add(category)
                db.session.flush()  # get category_id
        elif category_id:
            category = Category.query.get(category_id)
            if not category:
                error_msg = 'Selected category does not exist.'
                if wants_json:
                    return jsonify({'success': False, 'message': error_msg})
                flash(error_msg, 'error')
                return render_template('books/add.html', categories=Category.query.all())

        if quantity <= 0:
            error_msg = 'Quantity must be greater than 0.'
            if wants_json:
                return jsonify({'success': False, 'message': error_msg})
            flash(error_msg, 'error')
            return render_template('books/add.html', categories=Category.query.all())

        # Check if book ID already exists
        if Book.query.filter_by(book_id=book_id).first():
            error_msg = 'Book ID already exists.'
            if wants_json:
                return jsonify({'success': False, 'message': error_msg})
            flash(error_msg, 'error')
            return render_template('books/add.html', categories=Category.query.all())

        # Check if ISBN already exists (if provided)
        if isbn and Book.query.filter_by(isbn=isbn).first():
            error_msg = 'ISBN already exists.'
            if wants_json:
                return jsonify({'success': False, 'message': error_msg})
            flash(error_msg, 'error')
            return render_template('books/add.html', categories=Category.query.all())

        book = Book(
            book_id=book_id,
            title=title,
            author=author,
            isbn=isbn if isbn else None,
            category_id=category.category_id,
            quantity=quantity,
            available_copies=quantity
        )

        try:
            db.session.add(book)
            db.session.commit()

            success_msg = f'Book "{title}" added successfully!'
            if wants_json:
                # Broadcast to other clients
                try:
                    broadcast_book_added(book)
                except Exception as _e:
                    pass
                return jsonify({'success': True, 'message': success_msg, 'book': {
                    'book_id': book.book_id,
                    'title': book.title,
                    'author': book.author,
                    'isbn': book.isbn,
                    'category_id': book.category_id,
                    'category_name': category.name,
                    'quantity': book.quantity,
                    'available_copies': book.available_copies
                }})
            flash(success_msg, 'success')
            return redirect(url_for('books.list_books'))
        except Exception as e:
            db.session.rollback()
            error_msg = f'Error adding book. Please try again.'
            try:
                print('[ADD_BOOK][ERROR]', str(e))
            except Exception:
                pass
            if wants_json:
                return jsonify({'success': False, 'message': error_msg})
            flash(error_msg, 'error')

    categories = Category.query.all()
    return render_template('books/add.html', categories=categories)

@books_bp.route('/edit/<book_id>', methods=['GET', 'POST'])
@login_required
def edit_book(book_id):
    wants_json = request.is_json or request.headers.get('X-Requested-With') == 'XMLHttpRequest' or 'application/json' in request.accept_mimetypes
    if not current_user.is_admin():
        if wants_json:
            return jsonify({'success': False, 'message': 'Access denied. Admin privileges required.'})
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('books.list_books'))

    book = Book.query.get_or_404(book_id)

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        author = request.form.get('author', '').strip()
        isbn = request.form.get('isbn', '').strip()
        category_name = (request.form.get('category_name') or '').strip()
        category_id = request.form.get('category_id')
        new_quantity = request.form.get('quantity', type=int)

        # Validation
        if not all([title, author, new_quantity]) or (not category_name and not category_id):
            error_msg = 'All required fields must be filled.'
            if wants_json:
                return jsonify({'success': False, 'message': error_msg})
            flash(error_msg, 'error')
            return render_template('books/edit.html', book=book, categories=Category.query.all())

        if new_quantity <= 0:
            error_msg = 'Quantity must be greater than 0.'
            if wants_json:
                return jsonify({'success': False, 'message': error_msg})
            flash(error_msg, 'error')
            return render_template('books/edit.html', book=book, categories=Category.query.all())

        # Check if quantity is sufficient for current borrowings
        borrowed_copies = book.quantity - book.available_copies
        if new_quantity < borrowed_copies:
            error_msg = f'Cannot set quantity below {borrowed_copies} (currently borrowed copies).'
            if wants_json:
                return jsonify({'success': False, 'message': error_msg})
            flash(error_msg, 'error')
            return render_template('books/edit.html', book=book, categories=Category.query.all())

        # Resolve category by name (create if not exists) or by id
        category = None
        if category_name:
            category = Category.query.filter(Category.name.ilike(category_name)).first()
            if not category:
                category = Category(name=category_name)
                db.session.add(category)
                db.session.flush()
        elif category_id:
            category = Category.query.get(category_id)
            if not category:
                error_msg = 'Selected category does not exist.'
                if wants_json:
                    return jsonify({'success': False, 'message': error_msg})
                flash(error_msg, 'error')
                return render_template('books/edit.html', book=book, categories=Category.query.all())

        # Check if ISBN already exists (if changed and provided)
        if isbn and isbn != book.isbn and Book.query.filter_by(isbn=isbn).first():
            error_msg = 'ISBN already exists.'
            if wants_json:
                return jsonify({'success': False, 'message': error_msg})
            flash(error_msg, 'error')
            return render_template('books/edit.html', book=book, categories=Category.query.all())

        # Update book details
        book.title = title
        book.author = author
        book.isbn = isbn if isbn else None
        book.category_id = category.category_id

        # Update quantity and available copies
        old_quantity = book.quantity
        quantity_diff = new_quantity - old_quantity
        book.quantity = new_quantity
        book.available_copies += quantity_diff

        try:
            db.session.commit()

            success_msg = f'Book "{book.title}" updated successfully!'
            if wants_json:
                try:
                    broadcast_book_updated(book)
                except Exception:
                    pass
                return jsonify({'success': True, 'message': success_msg, 'book': {
                    'book_id': book.book_id,
                    'title': book.title,
                    'author': book.author,
                    'isbn': book.isbn,
                    'category_id': book.category_id,
                    'category_name': category.name,
                    'quantity': book.quantity,
                    'available_copies': book.available_copies
                }})
            flash(success_msg, 'success')
            return redirect(url_for('books.list_books'))
        except Exception:
            db.session.rollback()
            error_msg = 'Error updating book. Please try again.'
            if wants_json:
                return jsonify({'success': False, 'message': error_msg})
            flash(error_msg, 'error')

    categories = Category.query.all()
    return render_template('books/edit.html', book=book, categories=categories)

@books_bp.route('/delete/<book_id>', methods=['POST'])
@login_required
def delete_book(book_id):
    wants_json = request.is_json or request.headers.get('X-Requested-With') == 'XMLHttpRequest' or 'application/json' in request.accept_mimetypes
    if not current_user.is_admin():
        if wants_json:
            return jsonify({'success': False, 'message': 'Access denied. Admin privileges required.'})
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('books.list_books'))
    
    book = Book.query.get_or_404(book_id)
    
    # Check if book has active borrowings
    from app.models.transaction_model import Transaction
    active_borrowings = Transaction.query.filter_by(
        book_id=book_id, 
        return_date=None
    ).count()
    
    if active_borrowings > 0:
        error_msg = 'Cannot delete book with active borrowings.'
        if wants_json:
            return jsonify({'success': False, 'message': error_msg})
        flash(error_msg, 'error')
        return redirect(url_for('books.list_books'))
    
    book_title = book.title
    
    # Soft delete
    book.is_active = False
    
    try:
        db.session.commit()
        
        success_msg = f'Book "{book_title}" deleted successfully!'
        if wants_json:
            try:
                broadcast_book_deleted(book_id)
            except Exception:
                pass
            return jsonify({'success': True, 'message': success_msg})
        flash(success_msg, 'success')
        
    except Exception as e:
        db.session.rollback()
        error_msg = 'Error deleting book. Please try again.'
        if wants_json:
            return jsonify({'success': False, 'message': error_msg})
        flash(error_msg, 'error')
    
    return redirect(url_for('books.list_books'))

# Category management is handled through the books page modal via add_category route below

@books_bp.route('/categories/add', methods=['POST'])
@login_required
def add_category():
    wants_json = request.is_json or request.headers.get('X-Requested-With') == 'XMLHttpRequest' or 'application/json' in request.accept_mimetypes
    if not current_user.is_admin():
        if wants_json:
            return jsonify({'success': False, 'message': 'Access denied. Admin privileges required.'})
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('books.list_books'))
    
    try:
        category_name = request.form.get('name', '').strip()
        if not category_name:
            if wants_json:
                return jsonify({'success': False, 'message': 'Category name is required.'})
            flash('Category name is required.', 'error')
            return redirect(url_for('books.list_books'))
        
        # Check if category already exists
        existing_category = Category.query.filter_by(name=category_name).first()
        if existing_category:
            if wants_json:
                return jsonify({'success': False, 'message': 'Category already exists.', 'category': {
                    'id': existing_category.category_id,
                    'name': existing_category.name
                }})
            flash('Category already exists.', 'error')
            return redirect(url_for('books.list_books'))
        
        category = Category(name=category_name)
        db.session.add(category)
        db.session.commit()
        
        if wants_json:
            return jsonify({'success': True, 'message': 'Category added successfully!', 'category': {
                'id': category.category_id,
                'name': category.name
            }})
        
        flash('Category added successfully!', 'success')
        
    except Exception as e:
        db.session.rollback()
        error_msg = f'Error adding category: {str(e)}'
        if wants_json:
            return jsonify({'success': False, 'message': error_msg})
        flash(error_msg, 'error')
    
    return redirect(url_for('books.list_books'))