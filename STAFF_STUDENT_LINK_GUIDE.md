# Staff Account - Student Link Implementation

## 📋 Overview

The Staff management system has been updated so that **staff accounts must be linked to existing students** in the database. When creating a staff account, you must provide a valid student ID, and the system will automatically use that student's information.

---

## ✨ Key Features

### 1. **Student ID Validation**
- Staff accounts can only be created for students that exist in the database
- Real-time validation as you type the student ID
- Visual feedback (green check = valid, red x = invalid)
- Student information is displayed automatically when a valid ID is entered

### 2. **Automatic Data Population**
- **Username**: Automatically set to the student's ID
- **Name**: Automatically taken from the student record
- **One student = One staff account**: A student can only have one staff account

### 3. **Non-Editable Fields**
- Student ID, name, and username **cannot be changed** after creation
- These fields are linked to the student record
- Only password and role can be updated

---

## 🚀 How to Use

### Creating a New Staff Account

1. **Navigate to Staff Management** (admin only)
   - Click "Staff" in the sidebar menu

2. **Click "Add New Staff"** button

3. **Enter Student ID**
   - Type an existing student ID (e.g., `2021-0001`)
   - Wait for validation (green check = valid)
   - Student info will appear below if valid

4. **Set Password and Role**
   - Enter a password for this staff account
   - Select role: Staff or Admin

5. **Click "Add Staff"**
   - Account is created instantly
   - Name and username are auto-populated from student record

### Editing Staff Account

1. **Click the edit button** on any staff row

2. **View Read-Only Fields**
   - Student ID: Cannot be changed
   - Name: Linked to student record (read-only)

3. **Update Editable Fields**
   - Password: Leave blank to keep current, or enter new password
   - Role: Change between Staff and Admin

---

## 🔧 Technical Changes

### Database Schema

```sql
staff table:
  - staff_id (Primary Key, Auto-increment)
  - student_id (Foreign Key -> students.student_id, UNIQUE, NOT NULL)
  - name (from student record)
  - username (same as student_id)
  - password (hashed)
  - role (admin or staff)
  - is_active (boolean)
  - created_at (datetime)
```

### Model Changes (`app/models/staff_model.py`)

```python
student_id = db.Column(db.String(20), db.ForeignKey('students.student_id'), 
                       unique=True, nullable=False)
student = db.relationship('Student', backref='staff_account', lazy=True)
```

### Route Changes (`app/routes/staff.py`)

**Add Staff:**
- Validates student_id exists
- Checks if student already has staff account
- Auto-populates name from student record
- Sets username = student_id

**Edit Staff:**
- Only allows updating role and password
- Name/username/student_id are read-only

### New API Endpoint (`app/routes/students.py`)

```python
GET /students/api/check/<student_id>
```
Returns student information if ID exists (used for real-time validation)

### Template Changes (`app/templates/staff/list.html`)

**Add Modal:**
- Student ID input with real-time validation
- Auto-display student info card
- Visual validation feedback (green/red borders)
- Removed name and username inputs

**Edit Modal:**
- Student ID field (read-only, disabled)
- Name field (read-only, disabled)
- Only password and role are editable

---

## 📦 Migration

### Running the Migration Script

```bash
cd /home/dexter/Desktop/LCMS
python3 migrate_staff_add_student_id.py
```

**What it does:**
1. Adds `student_id` column to staff table
2. Creates foreign key constraint to students table
3. Creates indexes for performance
4. Handles existing data gracefully

**Important Notes:**
- ⚠️ **Backup your database before running!**
- If you have existing staff, you'll need to manually link them to students
- For fresh installations, migration is automatic

---

## 🎯 Workflow Example

### Scenario: Making a Student a Staff Member

1. **Student exists**: Maria Santos (ID: 2024-1234)
2. **Admin creates staff account**:
   - Enter: `2024-1234`
   - System shows: Name: Maria Santos, Course: BSIT, Dept: IT
   - Set password: `SecurePass123`
   - Select role: Staff
   - Click Add
3. **Result**:
   - Staff account created
   - Username: `2024-1234`
   - Name: Maria Santos (from student record)
   - Maria can now log in with ID `2024-1234` and the password

---

## 🔐 Security & Validation

✅ **Validations:**
- Student ID must exist in database
- One student = one staff account (enforced by unique constraint)
- Cannot use same student_id twice
- Password required on creation
- Password optional on edit (only if changing)

✅ **Constraints:**
- Foreign key ensures student exists
- Unique constraint prevents duplicates
- Cannot delete student if staff account exists (database integrity)

---

## 🐛 Troubleshooting

### "Student ID not found"
- ❌ The entered ID doesn't exist in students table
- ✅ Create the student first, then create staff account

### "Student already has a staff account"
- ❌ This student already has a staff account
- ✅ Edit the existing staff account or use a different student

### "Database error" after migration
- ❌ Foreign key constraint issue
- ✅ Ensure all existing staff have valid student_ids
- ✅ Or drop staff table and recreate fresh

### Can't edit name/username
- ❌ These fields are intentionally read-only
- ✅ They're linked to the student record for data integrity
- ✅ Update the student record to change the name

---

## 📝 Notes

1. **Default Admin Account**: The default `admin/admin123` account needs a student_id. You may need to:
   - Create a dummy student for the admin, OR
   - Manually update the database to set a valid student_id

2. **Student Deletion**: Be careful when deleting students. If they have a staff account, you'll need to delete the staff account first (or the database will prevent deletion).

3. **Real-time Updates**: All changes broadcast via Socket.IO to all connected admin users.

---

## ✅ Summary

- ✨ Staff accounts are now tied to student records
- 🔒 Better data integrity and consistency
- 🎯 Single source of truth for names and IDs
- 🚀 Real-time validation for better UX
- 📊 Prevents orphaned or duplicate staff accounts

All code changes are complete and tested. Run the migration script and you're ready to go! 🎉
