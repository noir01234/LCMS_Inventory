"""
Semester utilities for handling school year and semester calculations
"""

from datetime import datetime

def _auto_detect_semester():
    """
    Auto-detect semester based on current date (fallback method)
    Returns: '1st Semester' or '2nd Semester'
    
    Semester periods (Philippine academic calendar):
    - 1st Semester: June to October
    - 2nd Semester: November to March
    - Summer: April to May (treated as end of 2nd semester)
    """
    today = datetime.now()
    month = today.month
    
    # June to October = 1st Semester
    if 6 <= month <= 10:
        return '1st Semester'
    # November to March = 2nd Semester
    # April-May = Summer (treated as 2nd Semester)
    else:
        return '2nd Semester'


def _auto_detect_school_year():
    """
    Auto-detect school year based on current date (fallback method)
    Returns: 'YYYY-YYYY' format (e.g., '2024-2025')
    
    School year starts in June and ends in May of the next year
    """
    today = datetime.now()
    year = today.year
    month = today.month
    
    # If it's June or later, we're in the new school year (e.g., 2024-2025)
    if month >= 6:
        return f"{year}-{year + 1}"
    # If it's January to May, we're still in the previous school year (e.g., 2023-2024)
    else:
        return f"{year - 1}-{year}"


def get_current_semester():
    """
    Get the current semester from database settings, with fallback to auto-detection
    Returns: '1st Semester', '2nd Semester', or 'Summer'
    """
    try:
        # Try to get from database first
        from app.models.system_settings_model import SystemSettings
        semester = SystemSettings.get_setting('current_semester')
        if semester:
            return semester
    except Exception:
        # If database query fails, use auto-detection
        pass
    
    # Fallback to auto-detection
    return _auto_detect_semester()


def get_current_school_year():
    """
    Get the current school year from database settings, with fallback to auto-detection
    Returns: 'YYYY-YYYY' format (e.g., '2024-2025')
    """
    try:
        # Try to get from database first
        from app.models.system_settings_model import SystemSettings
        school_year = SystemSettings.get_setting('current_school_year')
        if school_year:
            return school_year
    except Exception:
        # If database query fails, use auto-detection
        pass
    
    # Fallback to auto-detection
    return _auto_detect_school_year()


def is_same_semester_and_year(semester, school_year):
    """
    Check if the given semester and school year match the current ones
    
    Args:
        semester: e.g., '1st Semester' or '2nd Semester'
        school_year: e.g., '2024-2025'
    
    Returns:
        True if both match current period, False otherwise
    """
    return (semester == get_current_semester() and 
            school_year == get_current_school_year())
