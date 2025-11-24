# Semester-Based Sanction System - Flow Explanation

## Current Date: November 13, 2025
**Current Period:** 2nd Semester, 2025-2026

## How It Works

### Scenario 1: Clearing Sanctions in 1st Semester

```
📅 OCTOBER 2025 (1st Semester 2024-2025)
┌─────────────────────────────────────────────────┐
│ 1. Student misses event                         │
│ 2. Student gets sanctioned                      │
│ 3. Student CANNOT borrow books ❌               │
│ 4. Student submits penalty items                │
│ 5. Staff clicks "Clear Sanctions"               │
│    ✅ Recorded: "1st Semester 2024-2025"       │
│ 6. Student CAN borrow books ✅                  │
└─────────────────────────────────────────────────┘
```

### Scenario 2: New Semester Begins (Auto-Reset)

```
📅 NOVEMBER 2025 (2nd Semester 2025-2026) - NEW SEMESTER!
┌─────────────────────────────────────────────────┐
│ System Check:                                   │
│ • Student cleared for: "1st Semester 2024-2025" │
│ • Current semester: "2nd Semester 2025-2026"    │
│ • Match? NO ❌                                  │
│                                                  │
│ Result:                                          │
│ ✅ sanctions_cleared_this_semester = False     │
│ ✅ Student is ELIGIBLE to borrow               │
│ ✅ Fresh start for new semester                │
│ ✅ No sanctions applied (unless new violation) │
└─────────────────────────────────────────────────┘
```

### Scenario 3: Student Violates Again in New Semester

```
📅 DECEMBER 2025 (2nd Semester 2025-2026)
┌─────────────────────────────────────────────────┐
│ 1. Student misses new event in 2nd Semester     │
│ 2. NEW sanctions apply for 2nd Semester         │
│ 3. Student CANNOT borrow books ❌               │
│ 4. Staff clears sanctions again                 │
│    ✅ Recorded: "2nd Semester 2025-2026"       │
│ 5. Student CAN borrow books ✅                  │
└─────────────────────────────────────────────────┘
```

## Key Points

### ✅ Student IS Eligible When New Semester Starts

- **Clearance is semester-specific**
- **Automatically becomes eligible** when new semester begins
- **No manual intervention** needed
- **Fair system** - fresh start each semester

### 📊 Example Timeline

| Period | Action | Can Borrow? | Reason |
|--------|--------|-------------|---------|
| Oct 2025 (1st Sem) | Violated rules | ❌ No | Active sanctions |
| Oct 2025 (1st Sem) | Cleared sanctions | ✅ Yes | Cleared for 1st Sem |
| Nov 2025 (2nd Sem) | New semester starts | ✅ Yes | Auto-eligible (new semester) |
| Dec 2025 (2nd Sem) | Violates again | ❌ No | New sanctions for 2nd Sem |
| Dec 2025 (2nd Sem) | Cleared again | ✅ Yes | Cleared for 2nd Sem |
| June 2026 (1st Sem) | New school year | ✅ Yes | Auto-eligible (new semester) |

## Database Records

### Student with Cleared Sanctions

```sql
sanctions_cleared_semester: '1st Semester'
sanctions_cleared_school_year: '2024-2025'
sanctions_cleared_at: '2025-10-15 14:30:00'
sanctions_cleared_by: 1
```

### System Logic Check

```python
# Current: 2nd Semester 2025-2026
# Cleared: 1st Semester 2024-2025

def sanctions_cleared_this_semester(student):
    current = '2nd Semester 2025-2026'
    cleared = '1st Semester 2024-2025'
    
    if cleared == current:
        return True  # Still cleared
    else:
        return False  # New semester, eligible again!
```

## Summary

🎯 **When you clear sanctions:**
- Applies ONLY to the current semester
- Student can borrow for rest of that semester

🎯 **When new semester starts:**
- Previous clearance no longer applies
- Student automatically becomes ELIGIBLE
- Fresh start - no sanctions (unless new violations)
- System handles this automatically!

🎯 **No manual work needed:**
- Staff doesn't need to "activate" or "reset" anything
- System automatically checks current semester vs cleared semester
- Fair and transparent for students
