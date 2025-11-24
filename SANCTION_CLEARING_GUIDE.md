# Sanction Clearing Guide

## Overview
The LCMS now has a **"Clear Sanctions"** feature that allows staff to remove sanctions from a student's profile after they've submitted the required penalty items (bond paper, etc.).

---

## How to Clear Sanctions

### Method 1: Auto-Clear via "Clear Sanctions" Button (NEW!)

1. **Navigate** to the student's profile page
2. Look at the **"Sanctions & Penalties"** section
3. If the student has sanctions, you'll see a **"Clear Sanctions"** button (Admin/Librarian only)
4. Click **"Clear Sanctions"**
5. Confirm the action
6. **Result**: The system automatically archives the problematic records causing the sanctions

#### What Happens When You Click "Clear Sanctions"?

The system intelligently identifies and archives records based on sanction type:

| Sanction Type | What Gets Archived |
|---------------|-------------------|
| **Event Absence** | Archives all event sessions the student missed (in last 30 days) |
| **Overdue Books** | Archives all overdue transaction records for the student |
| **No Borrowing** | Nothing to archive - Advise student to borrow books |
| **Zero Attendance** | Nothing to archive - Advise student to attend sessions |

---

### Method 2: Manual Archive (Alternative)

You can also manually archive specific records:

#### For Event Absence Sanctions:
1. Go to **Attendance** page
2. Find the event session(s) the student missed
3. Click **Archive** button on each event
4. **Result**: Student no longer sanctioned for those events

#### For Overdue Books Sanctions:
1. Go to **Transactions** page
2. Find the student's overdue transactions
3. Filter by the student and click **Archive** on overdue records
4. **Result**: Overdue transactions archived, sanction removed

---

## Important Notes

### ✅ When to Use "Clear Sanctions"
- Student has **submitted all required items** (bond paper, etc.)
- You want to **forgive** past infractions
- Student has **paid penalties** or fulfilled obligations

### ⚠️ What "Clear Sanctions" Does NOT Do
- **Does NOT delete records** - only archives them
- **Does NOT affect future sanctions** - student can get new sanctions
- **Does NOT apply to "No Activity" sanctions** (no borrowing, zero attendance) - these require positive action from student

### 💡 Best Practices
1. **Verify submission** before clearing - Confirm student actually submitted required items
2. **Document clearance** - Keep manual log of when/why sanctions were cleared
3. **Advise students** - For "no activity" sanctions, guide students to borrow books or attend events
4. **Regular reviews** - Check archived records periodically for audit purposes

---

## Sanction Types Explained

### 1. Event Absence
- **Trigger**: Student missed library events
- **Clearing**: Archives the missed event sessions
- **Prevention**: Attend future events

### 2. No Borrowing Activity
- **Trigger**: Student hasn't borrowed any books
- **Clearing**: Cannot be cleared by archiving (requires student to borrow)
- **Resolution**: Student must borrow books

### 3. Zero Attendance
- **Trigger**: Student hasn't attended any library sessions
- **Clearing**: Cannot be cleared by archiving (requires student to attend)
- **Resolution**: Student must attend library sessions

### 4. Overdue Books
- **Trigger**: Student has books past due date
- **Clearing**: Archives overdue transactions
- **Prevention**: Return books on time

---

## Access Control

**Who Can Clear Sanctions:**
- ✅ Admin
- ✅ Librarian
- ✅ Librarian Assistant
- ❌ Students (cannot clear their own sanctions)

---

## Technical Details

### Archive System
- **Soft Delete**: Records are marked `is_archived=True`, not deleted
- **Timestamp**: `archived_at` records when the archive occurred
- **Reversible**: Archived records can be unarchived if needed
- **Query Filtering**: All queries exclude `is_archived=True` by default

### Sanction Calculation
Sanctions are calculated in real-time based on:
- Non-archived attendance sessions (last 30 days)
- Non-archived transactions (last 30 days)
- Active sanction rules defined by staff

When records are archived, they immediately stop counting toward sanctions.

---

## FAQ

**Q: Will clearing sanctions delete the student's history?**
A: No, records are only archived (hidden), not deleted. They can be viewed in archived views.

**Q: Can sanctions come back after clearing?**
A: Yes, if the student continues problematic behavior (missing events, overdue books), new sanctions will apply.

**Q: What if "Clear Sanctions" says "0 records archived"?**
A: This happens with "no activity" sanctions. The student needs to take positive action (borrow books, attend sessions) rather than archiving records.

**Q: Can I unarchive records?**
A: Yes, use the "Show Archived" toggle in Transactions/Attendance pages and click "Unarchive" on specific records.

**Q: How long do sanctions last?**
A: Sanctions are based on activity in the last 30 days. After 30 days, old infractions automatically age out.

---

## Workflow Example

### Scenario: Student submits 1 rim of bond paper for missing an event

1. **Student submits** bond paper to library staff
2. **Staff verifies** submission
3. **Staff navigates** to student's profile
4. **Staff clicks** "Clear Sanctions" button
5. **System archives** the missed event session
6. **Page refreshes** - sanctions section now shows "No sanctions applied"
7. ✅ **Student cleared** - can now borrow books freely

---

## Need Help?

If you encounter issues with the sanction clearing system:
1. Check if you have proper permissions (Admin/Librarian role)
2. Verify the student actually has active sanctions
3. Review application logs for error messages
4. Contact system administrator if problems persist
