# System Settings - Troubleshooting Guide

## Issue: Semester Update Not Showing

### Problem
When you update the semester/school year in the Settings page, the changes don't appear to take effect immediately.

### Root Causes
1. **Flask Application Not Restarted**: Flask caches database connections and module imports
2. **Browser Cache**: Your browser may be caching the old page content
3. **Session State**: The page might be showing cached values

### Solutions

#### Solution 1: Restart Flask Application (REQUIRED)
After updating the semester via the Settings page:
```powershell
# Stop the Flask server (Ctrl+C in the terminal)
# Then restart it:
python run.py
```

#### Solution 2: Hard Refresh Browser
- **Windows/Linux**: `Ctrl + Shift + R` or `Ctrl + F5`
- **Mac**: `Cmd + Shift + R`

#### Solution 3: Clear Browser Cache
1. Open DevTools (F12)
2. Right-click the refresh button
3. Select "Empty Cache and Hard Reload"

### Verification Steps

1. **Check Database Values** (Run this in terminal):
```powershell
python test_semester_update.py
```

2. **Check What Students See**:
   - The semester/school year should appear in the Settings page
   - Student sanctions should reset when semester changes
   - All pages using semester should show updated values

### How Semester Changes Affect Sanctions

When you change the semester:
1. The `get_current_semester()` function returns the NEW semester
2. All students whose `sanctions_cleared_semester` doesn't match the NEW semester will have sanctions re-applied
3. This creates an automatic reset at the start of each semester

### Example Flow

**Before Change:**
- System: "2nd Semester 2024-2025"
- Student A: Sanctions cleared in "1st Semester 2024-2025" → Has sanctions ❌
- Student B: Sanctions cleared in "2nd Semester 2024-2025" → No sanctions ✅

**After Changing to "1st Semester 2025-2026":**
- System: "1st Semester 2025-2026"
- Student A: Sanctions cleared in "1st Semester 2024-2025" → Has sanctions ❌ (different year)
- Student B: Sanctions cleared in "2nd Semester 2024-2025" → Has sanctions ❌ (different semester)
- All students get fresh start! ✅

### Manual Testing Commands

**Update semester manually:**
```powershell
python update_semester_manual.py
```

**Check current values:**
```powershell
python test_semester_update.py
```

### Important Notes

⚠️ **Always restart Flask after database changes!**

The Flask development server does NOT auto-reload when:
- Database content changes
- Settings are updated
- Manual migrations are run

You must manually restart the server to see changes.
