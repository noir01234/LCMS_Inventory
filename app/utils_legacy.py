"""
Utility functions for the LCMS application
"""
from datetime import datetime

def get_current_school_year_semester():
    """
    Get current school year and semester based on current date
    
    School Year Cycle: June to May (e.g., "2024-2025")
    Semesters:
    - 1st Semester: June - October
    - 2nd Semester: November - March
    - Summer: April - May
    
    Returns:
        tuple: (school_year, semester)
    """
    now = datetime.now()
    year = now.year
    month = now.month
    
    # Determine school year (June-May cycle)
    if month >= 6:  # June onwards - start of new school year
        school_year = f"{year}-{year + 1}"
    else:  # January-May - still in previous school year
        school_year = f"{year - 1}-{year}"
    
    # Determine semester
    if month >= 6 and month <= 10:  # June-October
        semester = "1st Semester"
    elif month >= 11 or month <= 3:  # November-March
        semester = "2nd Semester"
    else:  # April-May
        semester = "Summer"
    
    return school_year, semester

def get_semester_choices():
    """Get list of semester choices for dropdowns"""
    return ["1st Semester", "2nd Semester", "Summer"]

def generate_school_year_choices(years_back=5, years_forward=2):
    """
    Generate school year choices for dropdowns
    
    Args:
        years_back: How many years to go back from current
        years_forward: How many years to go forward from current
    
    Returns:
        list: List of school year strings
    """
    current_year = datetime.now().year
    current_month = datetime.now().month
    
    # If we're in Jan-May, we're still in the previous academic year
    if current_month < 6:
        current_year -= 1
    
    school_years = []
    for offset in range(-years_back, years_forward + 1):
        year = current_year + offset
        sy = f"{year}-{year + 1}"
        school_years.append(sy)
    
    return sorted(school_years, reverse=True)
