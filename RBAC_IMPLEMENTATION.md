# Role-Based Access Control (RBAC) Implementation

## Overview
Implemented comprehensive RBAC system for the Library Circulation and Management System (LCMS).

## Roles & Permissions

### 1. **Admin** (Full Access)
- ✅ Manage Students (CRUD)
- ✅ Manage Books (CRUD)
- ✅ Manage Staff (CRUD)
- ✅ View Reports
- ✅ Manage Transactions
- ✅ Manage Attendance

### 2. **Librarian** (Most Access)
- ✅ Manage Students (CRUD)
- ✅ Manage Books (CRUD)
- ❌ Manage Staff (View only)
- ✅ View Reports
- ✅ Manage Transactions
- ✅ Manage Attendance

### 3. **Librarian Assistant** (Extended Management)
- ✅ Manage Students (CRUD)
- ✅ Manage Books (CRUD)
- ❌ Manage Staff (View only)
- ✅ View Reports
- ✅ Manage Transactions
- ✅ Manage Attendance

### 4. **Student Assistant** (Read-Only Access)
- ✅ View Students (Read-only, no CRUD)
- ❌ Manage Books (Hidden)
- ❌ Manage Staff (Hidden)
- ❌ View Reports (Hidden)
- ✅ Manage Transactions
- ✅ Manage Attendance

## Implementation Details

### Files Modified:

1. **`app/models/staff_model.py`**
   - Added role checking methods:
     - `is_admin()`
     - `is_librarian()`
     - `is_librarian_assistant()`
     - `is_student_assistant()`
     - `can_manage_students()`
     - `can_manage_books()`
     - `can_view_reports()`
     - `can_manage_staff()`

2. **`app/decorators.py`** (NEW FILE)
   - Created reusable decorators:
     - `@admin_required`
     - `@librarian_or_admin_required`
     - `@can_manage_students_required`
     - `@can_manage_books_required`
     - `@can_view_reports_required`

3. **`app/routes/students.py`**
   - Applied `@can_manage_students_required` to all routes
   - Restricts access to Admin and Librarian only

4. **`app/templates/base.html`**
   - Conditionally hide menu items based on permissions:
     - Books: Only shown if `current_user.can_manage_books()`
     - Students: Only shown if `current_user.can_manage_students()`
     - Staff: Only shown if `current_user.is_admin()`
     - Reports: Only shown if `current_user.can_view_reports()`
   - Display actual user role in sidebar

## Testing

### Test as Student Assistant:
1. Login with a Student Assistant account
2. Verify VISIBLE menu items:
   - ✅ Dashboard
   - ✅ Students (Read-only)
   - ✅ Transactions
   - ✅ Attendance Session
3. Verify HIDDEN menu items:
   - ❌ Books
   - ❌ Reports
   - ❌ Staff
4. In Students page:
   - ✅ Can view all students
   - ✅ Can search students
   - ❌ No "Add Student" button
   - ❌ No Edit/Delete buttons (shows "View Only")

### Test as Librarian Assistant:
1. Login with a Librarian Assistant account
2. Verify full access to:
   - ✅ Students (Full CRUD)
   - ✅ Books (Full CRUD)
   - ✅ Reports
   - ✅ Transactions
   - ✅ Attendance
3. Verify limited access to:
   - ❌ Staff (Hidden)

## Security Features

- **Route-level protection**: Decorators prevent direct URL access
- **UI-level hiding**: Menu items hidden for unauthorized roles
- **AJAX-aware**: Returns JSON errors for AJAX requests
- **Flash messages**: Shows friendly error messages for form submissions
- **Automatic redirection**: Redirects to dashboard on unauthorized access

## Future Enhancements

- Add audit logging for permission-denied attempts
- Implement fine-grained permissions (e.g., view-only vs. edit)
- Add permission management UI in admin panel
- Create custom roles with configurable permissions
