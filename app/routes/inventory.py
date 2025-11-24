from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, session
from flask_login import login_required, current_user, login_user, logout_user
from app.models.book_model import Book, Category
from app.models.inventory_user_model import InventoryUser
from app.models.staff_model import Admin
from app.models.inventory_check_model import InventoryCheck
from app.models.transaction_model import Transaction
from app.models.system_settings_model import SystemSettings
from app import db, socketio
from datetime import datetime, date
from werkzeug.security import check_password_hash
from sqlalchemy import or_, and_
from flask_socketio import emit

inventory_bp = Blueprint('inventory', __name__, url_prefix='/inventory')

@inventory_bp.app_context_processor
def inject_inventory_settings():
    """Make semester and school year available in all inventory templates"""
    if current_user.is_authenticated and (isinstance(current_user._get_current_object(), InventoryUser) or isinstance(current_user._get_current_object(), Admin)):
        # Use the same keys as LCMS system
        return {
            'current_semester': SystemSettings.get_setting('current_semester', '1st Semester'),
            'current_school_year': SystemSettings.get_setting('current_school_year', '2024-2025')
        }
    return {}

def inventory_login_required(f):
    """Custom decorator to check if user is logged in for inventory - allows both InventoryUser and LCMS Admin/Staff"""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not (isinstance(current_user._get_current_object(), InventoryUser) or isinstance(current_user._get_current_object(), Admin)):
            flash('Please login to access the Inventory System.', 'warning')
            return redirect(url_for('inventory.login'))
        return f(*args, **kwargs)
    return decorated_function

def get_current_user_id():
    """Get the user ID regardless of whether it's InventoryUser or Admin"""
    if isinstance(current_user._get_current_object(), InventoryUser):
        return current_user.user_id
    elif isinstance(current_user._get_current_object(), Admin):
        return current_user.admin_id
    return None

@inventory_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Inventory System Login - Accepts both Inventory Users and LCMS Staff"""
    if current_user.is_authenticated and (isinstance(current_user._get_current_object(), InventoryUser) or isinstance(current_user._get_current_object(), Admin)):
        return redirect(url_for('inventory.dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        # Try to find user in InventoryUser table first
        user = InventoryUser.query.filter_by(username=username).first()
        
        # If not found, try LCMS Admin/Staff table
        if not user:
            user = Admin.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password, password):
            login_user(user, remember=request.form.get('remember'))
            flash(f'Welcome back, {user.name}!', 'success')
            
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('inventory.dashboard'))
        else:
            flash('Invalid username or password', 'danger')
    
    return render_template('inventory/login.html')

@inventory_bp.route('/logout')
@login_required
def logout():
    """Logout from Inventory System"""
    logout_user()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('inventory.login'))

@inventory_bp.route('/')
@inventory_login_required
def dashboard():
    """Inventory Dashboard"""
    # Get statistics
    total_books = Book.query.filter_by(is_active=True).count()
    total_value = db.session.query(db.func.sum(Book.price * Book.quantity)).filter(Book.is_active == True).scalar() or 0
    low_stock = Book.query.filter(Book.quantity < 5, Book.is_active == True).count()
    
    # Recent acquisitions (last 30 days)
    thirty_days_ago = date.today().replace(day=1) if date.today().day > 1 else date.today()
    recent_books = Book.query.filter(
        Book.date_received >= thirty_days_ago,
        Book.is_active == True
    ).count() if Book.date_received else 0
    
    # Category breakdown
    category_stats = db.session.query(
        Category.name,
        db.func.count(Book.book_id).label('count'),
        db.func.sum(Book.quantity).label('total_qty')
    ).join(Book).filter(Book.is_active == True).group_by(Category.name).all()
    
    # Low stock items
    low_stock_items = Book.query.filter(
        Book.quantity < 5,
        Book.is_active == True
    ).order_by(Book.quantity.asc()).limit(10).all()
    
    # Recent acquisitions list
    recent_acquisitions = Book.query.filter(
        Book.is_active == True
    ).order_by(Book.date_received.desc().nullslast(), Book.created_at.desc()).limit(10).all()
    
    return render_template('inventory/dashboard.html',
                         total_books=total_books,
                         total_value=total_value,
                         low_stock=low_stock,
                         recent_books=recent_books,
                         category_stats=category_stats,
                         low_stock_items=low_stock_items,
                         recent_acquisitions=recent_acquisitions)

@inventory_bp.route('/check')
@inventory_login_required
def inventory_check():
    """Inventory Check Page - Search and check books"""
    search = request.args.get('search', '', type=str).strip()
    book = None
    book_status = None
    checks = []
    
    # Get current settings from database
    current_semester = SystemSettings.get_setting('current_semester', '1st Semester')
    current_school_year = SystemSettings.get_setting('current_school_year', '2024-2025')
    
    if search:
        # Exact search by accession number only
        book = Book.query.filter(
            Book.book_id == search,
            Book.is_active == True
        ).first()
        
        if book:
            # Check if book is available
            if book.available_copies > 0:
                book_status = 'available'  # ✓ Show book details
                
                # Get check history for this book
                checks = InventoryCheck.query.filter_by(book_id=book.book_id)\
                    .order_by(InventoryCheck.check_date.desc())\
                    .all()
            else:
                # Book exists but all copies are borrowed - show transactions
                book_status = 'borrowed'   # ✗ All borrowed
                
                # Get all unreturned transactions for this book
                from app.models.transaction_model import Transaction
                from app.models.student_model import Student
                
                borrowed_transactions = Transaction.query.filter_by(
                    book_id=book.book_id,
                    return_date=None
                ).join(Student).all()
                
                # Get check history too
                checks = InventoryCheck.query.filter_by(book_id=book.book_id)\
                    .order_by(InventoryCheck.check_date.desc())\
                    .all()
        else:
            book_status = 'missing'  # Book not found in system
            borrowed_transactions = []
    
    return render_template('inventory/check.html', 
                         book=book, 
                         search=search, 
                         book_status=book_status, 
                         checks=checks,
                         borrowed_transactions=borrowed_transactions if book_status == 'borrowed' else [],
                         current_semester=current_semester,
                         current_school_year=current_school_year)

@inventory_bp.route('/check/<book_id>')
@inventory_login_required
def book_detail(book_id):
    """View book details with check history"""
    book = Book.query.get_or_404(book_id)
    
    # Get check history for this book
    checks = InventoryCheck.query.filter_by(book_id=book_id).order_by(InventoryCheck.check_date.desc()).all()
    
    # Check if book is available (not all borrowed)
    is_available = book.available_copies > 0
    
    return render_template('inventory/book_detail.html', 
                         book=book, 
                         checks=checks,
                         is_available=is_available)

@inventory_bp.route('/check/<book_id>/details')
@inventory_login_required
def get_book_details(book_id):
    """API endpoint to get book details for AJAX"""
    book = Book.query.get_or_404(book_id)
    checks = InventoryCheck.query.filter_by(book_id=book_id).order_by(InventoryCheck.check_date.desc()).all()
    is_available = book.available_copies > 0
    
    # Build book info HTML
    book_html = f'''
        <div class="mb-3">
            <h6 style="font-weight: 700; font-size: 16px; color: #1e293b; margin-bottom: 16px;">{book.title}</h6>
            
            <div class="d-flex flex-wrap gap-2 mb-3">
                <span class="badge" style="background: #4FB0D1; padding: 6px 12px; font-size: 12px;">
                    <i class="fas fa-hashtag me-1"></i>{book.book_id}
                </span>
                <span class="badge" style="background: #6366f1; padding: 6px 12px; font-size: 12px;">
                    <i class="fas fa-bookmark me-1"></i>{book.call_number or 'N/A'}
                </span>
                <span class="badge bg-light text-dark" style="padding: 6px 12px; font-size: 12px;">
                    <i class="fas fa-folder me-1"></i>{book.category.name if book.category else 'N/A'}
                </span>
                <span class="badge bg-success" style="padding: 6px 12px; font-size: 12px;">
                    <i class="fas fa-book me-1"></i>{book.available_copies}/{book.quantity} Available
                </span>
            </div>
        </div>
        
        <div style="background: #f8fafc; border-radius: 8px; padding: 16px; margin-bottom: 16px;">
            <div class="row g-3">
                <div class="col-12">
                    <div class="info-item">
                        <label><i class="fas fa-user me-2 text-primary"></i>Author</label>
                        <div class="info-value">{book.author}</div>
                    </div>
                </div>
                
                <div class="col-6">
                    <div class="info-item">
                        <label><i class="fas fa-book-open me-2 text-primary"></i>Edition</label>
                        <div class="info-value">{book.edition or 'N/A'}</div>
                    </div>
                </div>
                
                <div class="col-6">
                    <div class="info-item">
                        <label><i class="fas fa-layer-group me-2 text-primary"></i>Volume</label>
                        <div class="info-value">{book.volume or 'N/A'}</div>
                    </div>
                </div>
                
                <div class="col-6">
                    <div class="info-item">
                        <label><i class="fas fa-calendar me-2 text-primary"></i>Published</label>
                        <div class="info-value">{book.published_year or 'N/A'}</div>
                    </div>
                </div>
                
                <div class="col-6">
                    <div class="info-item">
                        <label><i class="fas fa-copyright me-2 text-primary"></i>Copyright</label>
                        <div class="info-value">{book.copyright_year or 'N/A'}</div>
                    </div>
                </div>
                
                <div class="col-6">
                    <div class="info-item">
                        <label><i class="fas fa-file-alt me-2 text-primary"></i>Pages</label>
                        <div class="info-value">{book.pages or 'N/A'}</div>
                    </div>
                </div>
                
                <div class="col-6">
                    <div class="info-item">
                        <label><i class="fas fa-tag me-2 text-primary"></i>Price</label>
                        <div class="info-value">₱{'{:,.2f}'.format(book.price) if book.price else 'N/A'}</div>
                    </div>
                </div>
                
                <div class="col-6">
                    <div class="info-item">
                        <label><i class="fas fa-boxes me-2 text-primary"></i>Total Quantity</label>
                        <div class="info-value">{book.quantity}</div>
                    </div>
                </div>
                
                <div class="col-6">
                    <div class="info-item">
                        <label><i class="fas fa-check-circle me-2 text-success"></i>Available</label>
                        <div class="info-value">{book.available_copies}</div>
                    </div>
                </div>
    '''
    
    if book.isbn:
        book_html += f'''
                <div class="col-12">
                    <div class="info-item">
                        <label><i class="fas fa-barcode me-2 text-primary"></i>ISBN</label>
                        <div class="info-value">{book.isbn}</div>
                    </div>
                </div>
        '''
    
    if book.date_received:
        book_html += f'''
                <div class="col-12">
                    <div class="info-item">
                        <label><i class="fas fa-calendar-check me-2 text-primary"></i>Date Received</label>
                        <div class="info-value">{book.date_received.strftime('%B %d, %Y')}</div>
                    </div>
                </div>
        '''
    
    book_html += '''
            </div>
        </div>
    '''
    
    # Build remarks HTML
    if is_available:
        remarks_html = f'''
            <div class="mb-4" style="border: 2px solid #4FB0D1; border-radius: 8px; padding: 20px;">
                <h6 style="font-weight: 600; font-size: 15px; color: #1e293b; margin-bottom: 16px;">
                    <i class="fas fa-plus-circle me-2"></i>Add New Check
                </h6>
                <form method="POST" action="/inventory/check/{book_id}/add" id="checkForm{book_id}">
                    <div class="row g-3">
                        <div class="col-md-6">
                            <label class="form-label" style="font-weight: 600; color: #475569; font-size: 13px;">Semester</label>
                            <select name="semester" class="form-select" required style="border: 2px solid #e2e8f0; border-radius: 8px; font-size: 14px;">
                                <option value="">Select Semester</option>
                                <option value="1st Semester">1st Semester</option>
                                <option value="2nd Semester">2nd Semester</option>
                                <option value="Summer">Summer</option>
                            </select>
                        </div>
                        
                        <div class="col-md-6">
                            <label class="form-label" style="font-weight: 600; color: #475569; font-size: 13px;">School Year</label>
                            <input type="text" 
                                   name="school_year" 
                                   class="form-control" 
                                   placeholder="e.g., 2024-2025"
                                   required
                                   style="border: 2px solid #e2e8f0; border-radius: 8px; font-size: 14px;">
                        </div>
                        
                        <div class="col-md-12">
                            <label class="form-label" style="font-weight: 600; color: #475569; font-size: 13px;">Condition</label>
                            <select name="condition" class="form-select" required style="border: 2px solid #e2e8f0; border-radius: 8px; font-size: 14px;">
                                <option value="">Select Condition</option>
                                <option value="Excellent">Excellent</option>
                                <option value="Good">Good</option>
                                <option value="Fair">Fair</option>
                                <option value="Poor">Poor</option>
                                <option value="Damaged">Damaged</option>
                            </select>
                        </div>
                        
                        <div class="col-md-12">
                            <label class="form-label" style="font-weight: 600; color: #475569; font-size: 13px;">Remarks</label>
                            <textarea name="remarks" 
                                      class="form-control" 
                                      rows="2" 
                                      placeholder="Enter your remarks or observations..."
                                      style="border: 2px solid #e2e8f0; border-radius: 8px; font-size: 14px;"></textarea>
                        </div>
                    </div>
                    
                    <button type="submit" class="btn btn-primary w-100 mt-3" style="padding: 10px; font-weight: 600; font-size: 14px;">
                        <i class="fas fa-check me-2"></i>Save Check
                    </button>
                </form>
            </div>
        '''
    else:
        remarks_html = '''
            <div class="alert alert-warning" style="margin-bottom: 20px; border-radius: 8px;">
                <i class="fas fa-exclamation-triangle me-2"></i>
                All copies are currently borrowed. Cannot perform check.
            </div>
        '''
    
    # Add history
    remarks_html += f'''
        <div>
            <h6 style="font-weight: 600; font-size: 15px; color: #1e293b; margin-bottom: 16px;">
                <i class="fas fa-history me-2"></i>Check History ({len(checks)})
            </h6>
    '''
    
    if checks:
        remarks_html += '<div style="max-height: 400px; overflow-y: auto;">'
        for check in checks:
            condition_badge = ''
            if check.condition == 'Excellent':
                condition_badge = '<span class="badge bg-success" style="padding: 5px 12px; font-size: 12px;"><i class="fas fa-star me-1"></i>Excellent</span>'
            elif check.condition == 'Good':
                condition_badge = '<span class="badge bg-primary" style="padding: 5px 12px; font-size: 12px;"><i class="fas fa-check me-1"></i>Good</span>'
            elif check.condition == 'Fair':
                condition_badge = '<span class="badge bg-warning" style="padding: 5px 12px; font-size: 12px;"><i class="fas fa-minus me-1"></i>Fair</span>'
            elif check.condition == 'Poor':
                condition_badge = '<span class="badge bg-danger" style="padding: 5px 12px; font-size: 12px;"><i class="fas fa-exclamation me-1"></i>Poor</span>'
            elif check.condition == 'Damaged':
                condition_badge = '<span class="badge bg-dark" style="padding: 5px 12px; font-size: 12px;"><i class="fas fa-tools me-1"></i>Damaged</span>'
            
            remarks_html += f'''
                <div class="check-history-item" style="border-left: 3px solid #4FB0D1; background: #f8fafc; padding: 16px; border-radius: 8px; margin-bottom: 12px;">
                    <div class="d-flex justify-content-between align-items-start mb-2">
                        <div>
                            <span class="badge bg-info" style="padding: 4px 10px; font-size: 12px;">
                                {check.semester}
                            </span>
                            <span class="badge bg-secondary" style="padding: 4px 10px; font-size: 12px;">
                                {check.school_year}
                            </span>
                        </div>
                        <small class="text-muted" style="font-size: 12px;">
                            {check.check_date.strftime('%b %d, %Y %I:%M %p')}
                        </small>
                    </div>
                    
                    <div class="mb-2">
                        {condition_badge}
                    </div>
            '''
            
            if check.remarks:
                remarks_html += f'''
                    <p class="mb-2" style="font-size: 13px; color: #475569; line-height: 1.5;">
                        <i class="fas fa-comment-alt me-1 text-muted"></i>{check.remarks}
                    </p>
                '''
            
            remarks_html += f'''
                    <small class="text-muted" style="font-size: 12px;">
                        <i class="fas fa-user me-1"></i>{check.checker.name}
                    </small>
                </div>
            '''
        remarks_html += '</div>'
    else:
        remarks_html += '''
            <div class="text-center" style="padding: 40px 20px;">
                <i class="fas fa-clipboard" style="font-size: 36px; color: #cbd5e1; margin-bottom: 12px;"></i>
                <p style="color: #94a3b8; margin: 0; font-size: 14px;">No check history available for this book.</p>
            </div>
        '''
    
    remarks_html += '</div>'
    
    return jsonify({
        'book_html': book_html,
        'remarks_html': remarks_html
    })

@inventory_bp.route('/check/<book_id>/add', methods=['POST'])
@inventory_login_required
def add_check(book_id):
    """Add inventory check remark for a book - AJAX endpoint"""
    try:
        book = Book.query.get_or_404(book_id)
        
        semester = request.form.get('semester')
        school_year = request.form.get('school_year')
        condition = request.form.get('condition', 'Available')
        
        # Check for duplicate: same book, semester, and school year
        existing_check = InventoryCheck.query.filter_by(
            book_id=book_id,
            semester=semester,
            school_year=school_year
        ).first()
        
        if existing_check:
            return jsonify({
                'success': False,
                'message': f'A check record already exists for this book in {semester}, {school_year}'
            }), 400
        
        # Auto-generate remarks based on condition
        if condition == 'Available':
            remarks = '✓ Book is in stock'
        elif condition == 'Borrowed':
            remarks = '✗ All copies are currently borrowed'
        elif condition == 'Missing':
            remarks = '⚠ Book is missing from inventory'
        else:
            remarks = f'Status: {condition}'
        
        # Determine checker type and name
        if isinstance(current_user._get_current_object(), InventoryUser):
            checker_type = 'inventory'
        else:
            checker_type = 'admin'
        
        check = InventoryCheck(
            book_id=book_id,
            checked_by=get_current_user_id(),
            checker_type=checker_type,
            checker_name=current_user.name if hasattr(current_user, 'name') else current_user.username,
            semester=semester,
            school_year=school_year,
            remarks=remarks,
            condition=condition
        )
        
        db.session.add(check)
        db.session.commit()
        
        # Emit real-time update via SocketIO to all connected clients
        socketio.emit('inventory_check_added', {
            'book_id': book_id,
            'check_id': check.check_id,
            'semester': semester,
            'school_year': school_year,
            'condition': condition,
            'checker_name': check.checker_name,
            'check_date': check.check_date.strftime('%b %d, %Y'),
            'remarks': remarks
        }, namespace='/')
        
        return jsonify({
            'success': True,
            'message': 'Inventory check recorded successfully!',
            'check': {
                'check_id': check.check_id,
                'semester': semester,
                'school_year': school_year,
                'condition': condition,
                'checker_name': check.checker_name,
                'check_date': check.check_date.strftime('%b %d, %Y'),
                'remarks': remarks
            }
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'Error recording check: {str(e)}'
        }), 500

@inventory_bp.route('/stock')
@inventory_login_required
def stock_management():
    """Stock Management Page - Shows books checked in current semester"""
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '', type=str)
    category_id = request.args.get('category', type=int)
    semester = request.args.get('semester', '', type=str)
    school_year = request.args.get('school_year', '', type=str)
    
    # Get current semester and school year
    current_semester = semester if semester else SystemSettings.get_setting('current_semester', '1st Semester')
    current_school_year = school_year if school_year else SystemSettings.get_setting('current_school_year', '2024-2025')
    
    # Get all books that have been checked in the selected semester
    checks_query = db.session.query(
        InventoryCheck.book_id,
        db.func.max(InventoryCheck.check_date).label('last_check_date'),
        db.func.count(InventoryCheck.check_id).label('check_count')
    ).filter(
        InventoryCheck.semester == current_semester,
        InventoryCheck.school_year == current_school_year
    ).group_by(InventoryCheck.book_id)
    
    # Apply search filter
    if search:
        checks_query = checks_query.join(Book).filter(
            db.or_(
                Book.title.ilike(f'%{search}%'),
                Book.author.ilike(f'%{search}%'),
                Book.book_id.ilike(f'%{search}%')
            )
        )
    
    # Apply category filter
    if category_id:
        checks_query = checks_query.join(Book).filter(Book.category_id == category_id)
    
    # Get the subquery results
    checks_subquery = checks_query.subquery()
    
    # Join with books to get full book details
    query = db.session.query(
        Book,
        checks_subquery.c.last_check_date,
        checks_subquery.c.check_count
    ).join(
        checks_subquery,
        Book.book_id == checks_subquery.c.book_id
    ).filter(Book.is_active == True)
    
    # Paginate
    books_data = query.order_by(checks_subquery.c.last_check_date.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    
    categories = Category.query.all()
    
    # Get total stats
    total_books = Book.query.filter_by(is_active=True).count()
    
    total_books_checked = db.session.query(db.func.count(db.distinct(InventoryCheck.book_id))).filter(
        InventoryCheck.semester == current_semester,
        InventoryCheck.school_year == current_school_year
    ).scalar()
    
    books_left_to_check = total_books - total_books_checked
    
    total_checks = db.session.query(db.func.count(InventoryCheck.check_id)).filter(
        InventoryCheck.semester == current_semester,
        InventoryCheck.school_year == current_school_year
    ).scalar()
    
    return render_template('inventory/stock.html',
                         books_data=books_data,
                         categories=categories,
                         search=search,
                         selected_category=category_id,
                         current_semester=current_semester,
                         current_school_year=current_school_year,
                         selected_semester=semester,
                         selected_school_year=school_year,
                         total_books=total_books,
                         total_books_checked=total_books_checked,
                         books_left_to_check=books_left_to_check,
                         total_checks=total_checks)

@inventory_bp.route('/unchecked-books')
@inventory_login_required
def get_unchecked_books():
    """Get list of books that haven't been checked in the current semester"""
    semester = request.args.get('semester', '', type=str)
    school_year = request.args.get('school_year', '', type=str)
    
    # Get current semester and school year if not provided
    current_semester = semester if semester else SystemSettings.get_setting('current_semester', '1st Semester')
    current_school_year = school_year if school_year else SystemSettings.get_setting('current_school_year', '2024-2025')
    
    # Get all book IDs that have been checked in this semester
    checked_book_ids = db.session.query(InventoryCheck.book_id).filter(
        InventoryCheck.semester == current_semester,
        InventoryCheck.school_year == current_school_year
    ).distinct().all()
    
    checked_ids = [book_id[0] for book_id in checked_book_ids]
    
    # Get all books that haven't been checked
    unchecked_books = Book.query.filter(
        Book.is_active == True,
        ~Book.book_id.in_(checked_ids) if checked_ids else True
    ).order_by(Book.title).all()
    
    # Format the response
    books_list = []
    for book in unchecked_books:
        books_list.append({
            'book_id': book.book_id,
            'title': book.title,
            'author': book.author,
            'category': book.category.name if book.category else 'Uncategorized'
        })
    
    return jsonify({
        'books': books_list,
        'count': len(books_list),
        'semester': current_semester,
        'school_year': current_school_year
    })

@inventory_bp.route('/reports')
@inventory_login_required
def reports():
    """Inventory Reports"""
    return render_template('inventory/reports.html')

@inventory_bp.route('/settings')
@inventory_login_required
def settings():
    """Inventory Settings"""
    if not current_user.is_admin():
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('inventory.dashboard'))
    
    # Get current settings using same keys as LCMS
    current_semester = SystemSettings.get_setting('current_semester', '1st Semester')
    current_school_year = SystemSettings.get_setting('current_school_year', '2024-2025')
    
    return render_template('inventory/settings.html', 
                         current_semester=current_semester,
                         current_school_year=current_school_year)

@inventory_bp.route('/settings/update', methods=['POST'])
@inventory_login_required
def update_settings():
    """Update inventory settings via AJAX"""
    if not current_user.is_admin():
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    data = request.get_json()
    semester = data.get('semester')
    school_year = data.get('school_year')
    
    if not semester or not school_year:
        return jsonify({'success': False, 'message': 'Missing required fields'}), 400
    
    try:
        # Update settings using the same keys as LCMS system
        SystemSettings.set_setting('current_semester', semester, 
                                  admin_id=get_current_user_id(),
                                  description='Current semester')
        SystemSettings.set_setting('current_school_year', school_year,
                                  admin_id=get_current_user_id(),
                                  description='Current school year')
        db.session.commit()
        
        # Emit real-time update via SocketIO
        socketio.emit('inventory_settings_updated', {
            'semester': semester,
            'school_year': school_year,
            'updated_by': current_user.username
        }, namespace='/', room='inventory_room')
        
        return jsonify({
            'success': True,
            'message': 'Settings updated successfully',
            'semester': semester,
            'school_year': school_year
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500
