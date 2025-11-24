from app import db
from datetime import datetime

class SanctionRule(db.Model):
    """Rules that define sanctions based on student behavior/activity"""
    __tablename__ = 'sanction_rules'
    
    rule_id = db.Column(db.Integer, primary_key=True)
    rule_name = db.Column(db.String(100), nullable=False)  # e.g., "Event Absence Penalty"
    condition_type = db.Column(db.String(50), nullable=False)  # event_absence, no_borrowing, overdue_books, etc.
    threshold = db.Column(db.Integer, default=1)  # e.g., 1 missed event, 0 borrowed books
    quantity = db.Column(db.Integer, nullable=False)  # e.g., 1 rim of bond paper
    unit = db.Column(db.String(50), default='rim')  # rim, piece, hour, etc.
    description = db.Column(db.Text, nullable=False)  # Description of the rule
    is_active = db.Column(db.Boolean, default=True)
    created_by = db.Column(db.Integer, db.ForeignKey('staff.staff_id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    staff = db.relationship('Staff', backref=db.backref('created_sanction_rules', lazy=True))
    
    @property
    def condition_display(self):
        """Return human-readable condition type"""
        conditions = {
            'event_absence': 'Missed Events',
            'no_borrowing': 'No Borrowing Activity',
            'zero_attendance': 'Zero Attendance',
            'overdue_books': 'Overdue Books',
            'quiz_not_answered': 'No Quiz Attempts',
            'custom': 'Custom Condition'
        }
        return conditions.get(self.condition_type, self.condition_type)
    
    def check_student(self, student, semester=None, school_year=None):
        """Check if a student meets this sanction rule condition.

        If semester and school_year are provided, scope evaluation strictly to that academic period.
        Otherwise falls back to rolling last-30-days window (legacy behavior).
        """
        from app.models.attendance_model import Attendance
        from app.models.transaction_model import Transaction
        from app.models.attendance_session_model import AttendanceSession
        from datetime import datetime, timedelta
        from flask import current_app

        # Legacy rolling window baseline
        date_from = datetime.utcnow() - timedelta(days=30)

        period_filter_sessions = []
        period_mode = bool(semester and school_year)
        if period_mode:
            current_app.logger.info(f"[SANCTION CHECK] Period-scoped evaluation for {semester} {school_year} rule={self.condition_type}")
        else:
            current_app.logger.info(f"[SANCTION CHECK] Rolling 30-day evaluation rule={self.condition_type}")
        
        if self.condition_type == 'event_absence':
            # Count only EVENT sessions (custom titles, not auto-generated dates)
            # AND only PAST events (date has already passed or is today)
            # EXCLUDE archived sessions and attendance
            # Auto-generated titles follow format: "Nov 12, 2024" (%b %d, %Y)
            from datetime import date as date_cls
            today = date_cls.today()
            base_query = AttendanceSession.query.filter(
                AttendanceSession.is_archived == False
            )
            if period_mode:
                # Strict period matching: only sessions tagged with this semester/year
                base_query = base_query.filter(
                    AttendanceSession.semester == semester,
                    AttendanceSession.school_year == school_year
                )
            else:
                base_query = base_query.filter(
                    AttendanceSession.date >= date_from.date(),
                    AttendanceSession.date <= today
                )
            all_sessions = base_query.all()

            current_app.logger.info(f"  Event Absence Check: Found {len(all_sessions)} sessions in date range")
            
            # Filter to only count event sessions (custom titles)
            event_sessions = []
            for session in all_sessions:
                if session.title and session.title.strip():
                    try:
                        # Try to parse as auto-generated date format
                        datetime.strptime(session.title.strip(), '%b %d, %Y')
                        # If it parses, it's NOT an event - skip it
                        current_app.logger.info(f"    Skipping auto-generated date session: {session.title}")
                    except ValueError:
                        # If it doesn't parse, it's a custom event title - count it
                        current_app.logger.info(f"    Found event session: {session.title} (ID: {session.id})")
                        event_sessions.append(session.id)
            
            # Count how many events the student attended
            if not event_sessions:
                current_app.logger.info(f"  No past events found - no sanction")
                return False  # No past events exist, so no sanction
            
            attendance_query = Attendance.query.filter(
                Attendance.student_id == student.student_id,
                Attendance.session_id.in_(event_sessions),
                Attendance.is_archived == False
            )
            # Note: Don't filter attendance by semester/year as records may have
            # different/NULL values. Session filter already scopes to correct period.
            student_event_attendance = attendance_query.count()
            
            missed = max(0, len(event_sessions) - student_event_attendance)
            current_app.logger.info(f"  Student attended {student_event_attendance}/{len(event_sessions)} events, missed {missed}, threshold {self.threshold}")
            return missed >= self.threshold
        
        elif self.condition_type == 'no_borrowing':
            # Check if student has borrowed books (exclude archived)
            borrow_query = Transaction.query.filter(
                Transaction.student_id == student.student_id,
                Transaction.is_archived == False
            )
            if period_mode:
                borrow_query = borrow_query.filter(
                    Transaction.semester == semester,
                    Transaction.school_year == school_year
                )
            else:
                borrow_query = borrow_query.filter(Transaction.borrow_date >= date_from)
            borrow_count = borrow_query.count()
            return borrow_count <= self.threshold
        
        elif self.condition_type == 'zero_attendance':
            # Check if student has any attendance (exclude archived)
            att_query = Attendance.query.filter(
                Attendance.student_id == student.student_id,
                Attendance.is_archived == False
            )
            if period_mode:
                att_query = att_query.filter(
                    Attendance.semester == semester,
                    Attendance.school_year == school_year
                )
            else:
                att_query = att_query.filter(Attendance.time_in >= date_from)
            attendance_count = att_query.count()
            return attendance_count <= self.threshold
        
        elif self.condition_type == 'overdue_books':
            # Check if student has overdue books (exclude archived)
            overdue_query = Transaction.query.filter(
                Transaction.student_id == student.student_id,
                Transaction.return_date.is_(None),
                Transaction.due_date < datetime.utcnow(),
                Transaction.is_archived == False
            )
            if period_mode:
                overdue_query = overdue_query.filter(
                    Transaction.semester == semester,
                    Transaction.school_year == school_year
                )
            overdue_count = overdue_query.count()
            return overdue_count >= self.threshold
        
        elif self.condition_type == 'quiz_not_answered':
            # Check if student has answered any quizzes
            from app.models.quiz_attempt_model import QuizAttempt
            quiz_query = QuizAttempt.query.filter(
                QuizAttempt.student_id == student.student_id
            )
            if period_mode:
                quiz_query = quiz_query.filter(
                    QuizAttempt.semester == semester,
                    QuizAttempt.school_year == school_year
                )
            else:
                quiz_query = quiz_query.filter(QuizAttempt.answered_at >= date_from)
            quiz_count = quiz_query.count()
            current_app.logger.info(f"  Quiz Check: Student has {quiz_count} quiz attempts, threshold {self.threshold}")
            return quiz_count <= self.threshold
        
        return False
    
    def __repr__(self):
        return f'<SanctionRule {self.rule_id}: {self.rule_name}>'
