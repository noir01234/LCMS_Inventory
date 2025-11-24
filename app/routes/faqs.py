"""Quiz routes for managing library quiz questions."""
from flask import Blueprint, render_template, request, jsonify, current_app
from flask_login import login_required, current_user
from app import db, socketio
from app.models.faq_model import Quiz
from app.models.quiz_attempt_model import QuizAttempt
from app.models.student_model import Student
from app.decorators import role_required
from app.utils.semester_utils import get_current_semester, get_current_school_year
from datetime import datetime, date as date_cls
from sqlalchemy import func

faqs_bp = Blueprint('faqs', __name__, url_prefix='/faqs')


def _is_ajax(req):
    """Check if request is AJAX."""
    return req.headers.get('X-Requested-With') == 'XMLHttpRequest'


@faqs_bp.route('/')
@login_required
@role_required(['Admin', 'Librarian', 'Assistant Librarian'])
def list_faqs():
    """List all quiz questions with filtering by semester."""
    selected_semester = request.args.get('semester', get_current_semester())
    selected_school_year = request.args.get('school_year', get_current_school_year())
    
    quizzes = Quiz.query.filter_by(
        semester=selected_semester,
        school_year=selected_school_year,
        is_archived=False
    ).order_by(Quiz.order.asc(), Quiz.created_at.desc()).all()
    
    return render_template('faqs/list.html',
                         quizzes=quizzes,
                         selected_semester=selected_semester,
                         selected_school_year=selected_school_year)


@faqs_bp.route('/add', methods=['POST'])
@login_required
@role_required(['Admin', 'Librarian', 'Assistant Librarian'])
def add_faq():
    """Add a new quiz question."""
    wants_json = _is_ajax(request)
    
    try:
        question = request.form.get('question', '').strip()
        answer = request.form.get('answer', '').strip()
        points = int(request.form.get('points', 1))
        semester = request.form.get('semester') or get_current_semester()
        school_year = request.form.get('school_year') or get_current_school_year()
        
        if not question or not answer:
            return jsonify({'success': False, 'message': 'Question and answer are required.'}), 400
        
        # Get creator ID
        if hasattr(current_user, 'staff_id'):
            created_by = current_user.staff_id
        elif hasattr(current_user, 'admin_id'):
            created_by = -current_user.admin_id
        else:
            created_by = None
        
        quiz = Quiz(
            question=question,
            answer=answer,
            points=points,
            semester=semester,
            school_year=school_year,
            created_by=created_by
        )
        
        db.session.add(quiz)
        db.session.commit()
        
        # Broadcast real-time notification to all staff
        socketio.emit('quiz_added', {
            'id': quiz.id,
            'question': quiz.question,
            'points': quiz.points,
            'semester': quiz.semester,
            'school_year': quiz.school_year
        }, room='quiz_room')
        
        if wants_json:
            return jsonify({
                'success': True,
                'message': 'Quiz question added successfully!',
                'quiz': {
                    'id': quiz.id,
                    'question': quiz.question,
                    'answer': quiz.answer,
                    'points': quiz.points,
                    'semester': quiz.semester,
                    'school_year': quiz.school_year
                }
            })
        
        return jsonify({'success': True, 'message': 'Quiz question added successfully!'})
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.exception('Error adding quiz: %s', e)
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500


@faqs_bp.route('/edit/<int:faq_id>', methods=['POST'])
@login_required
@role_required(['Admin', 'Librarian', 'Assistant Librarian'])
def edit_faq(faq_id):
    """Edit an existing quiz question."""
    wants_json = _is_ajax(request)
    
    try:
        quiz = Quiz.query.get_or_404(faq_id)
        
        quiz.question = request.form.get('question', quiz.question).strip()
        quiz.answer = request.form.get('answer', quiz.answer).strip()
        quiz.points = int(request.form.get('points', quiz.points))
        quiz.is_active = request.form.get('is_active', 'true').lower() == 'true'
        quiz.updated_at = datetime.utcnow()
        
        db.session.commit()
        
        if wants_json:
            return jsonify({
                'success': True,
                'message': 'Quiz question updated successfully!',
                'quiz': {
                    'id': quiz.id,
                    'question': quiz.question,
                    'answer': quiz.answer,
                    'points': quiz.points,
                    'is_active': quiz.is_active
                }
            })
        
        return jsonify({'success': True, 'message': 'Quiz question updated successfully!'})
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.exception('Error updating quiz: %s', e)
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500


@faqs_bp.route('/delete/<int:faq_id>', methods=['POST'])
@login_required
@role_required(['Admin', 'Librarian', 'Assistant Librarian'])
def delete_faq(faq_id):
    """Delete (archive) a quiz question."""
    try:
        quiz = Quiz.query.get_or_404(faq_id)
        quiz.is_archived = True
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'Quiz question deleted successfully!'})
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.exception('Error deleting quiz: %s', e)
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500


@faqs_bp.route('/public')
def public_faqs():
    """Public quiz page - Browse mode (view all) or Take Quiz mode."""
    semester = request.args.get('semester') or get_current_semester()
    school_year = request.args.get('school_year') or get_current_school_year()
    student_id = request.args.get('student_id', '').strip()
    mode = request.args.get('mode', 'browse')  # browse or take
    
    student = None
    attempts_today = 0
    total_score = 0
    answered_quiz_ids = []
    
    if student_id:
        student = Student.query.filter_by(student_id=student_id).first()
        
        if student:
            # Check attempts today
            today = date_cls.today()
            attempts_today = QuizAttempt.query.filter(
                QuizAttempt.student_id == student_id,
                func.date(QuizAttempt.answered_at) == today
            ).count()
            
            # Get total score for current period
            total_score = db.session.query(func.sum(QuizAttempt.points_earned)).filter(
                QuizAttempt.student_id == student_id,
                QuizAttempt.semester == semester,
                QuizAttempt.school_year == school_year
            ).scalar() or 0
            
            # Get answered quiz IDs (for this period)
            answered_quiz_ids = [a.quiz_id for a in QuizAttempt.query.filter_by(
                student_id=student_id,
                semester=semester,
                school_year=school_year
            ).all()]
    
    # Get all active quizzes
    all_quizzes = Quiz.query.filter_by(
        semester=semester,
        school_year=school_year,
        is_active=True,
        is_archived=False
    ).order_by(Quiz.order.asc(), Quiz.created_at.desc()).all()
    
    return render_template('faqs/public.html',
                         quizzes=all_quizzes,
                         semester=semester,
                         school_year=school_year,
                         student=student,
                         mode=mode,
                         attempts_today=attempts_today,
                         total_score=total_score,
                         answered_quiz_ids=answered_quiz_ids)


@faqs_bp.route('/get-random-quiz', methods=['POST'])
def get_random_quiz():
    """Get a random unanswered quiz for the student."""
    try:
        data = request.get_json()
        student_id = data.get('student_id', '').strip()
        semester = data.get('semester') or get_current_semester()
        school_year = data.get('school_year') or get_current_school_year()
        
        if not student_id:
            return jsonify({'success': False, 'message': 'Student ID required.'}), 400
        
        # Check attempts today
        today = date_cls.today()
        attempts_today = QuizAttempt.query.filter(
            QuizAttempt.student_id == student_id,
            func.date(QuizAttempt.answered_at) == today
        ).count()
        
        if attempts_today >= 2:
            return jsonify({
                'success': False,
                'message': 'Daily limit reached! You can only answer 2 quizzes per day.',
                'limit_reached': True
            }), 400
        
        # Get answered quiz IDs
        answered_quiz_ids = [a.quiz_id for a in QuizAttempt.query.filter_by(
            student_id=student_id,
            semester=semester,
            school_year=school_year
        ).all()]
        
        # Get unanswered quizzes
        query = Quiz.query.filter_by(
            semester=semester,
            school_year=school_year,
            is_active=True,
            is_archived=False
        )
        
        if answered_quiz_ids:
            query = query.filter(~Quiz.id.in_(answered_quiz_ids))
        
        unanswered = query.all()
        
        if not unanswered:
            return jsonify({
                'success': False,
                'message': 'No more quizzes available! You\'ve answered them all.',
                'all_answered': True
            }), 400
        
        # Pick random quiz
        import random
        quiz = random.choice(unanswered)
        
        return jsonify({
            'success': True,
            'quiz': {
                'id': quiz.id,
                'question': quiz.question,
                'points': quiz.points
            },
            'remaining_attempts': 2 - attempts_today
        })
        
    except Exception as e:
        current_app.logger.exception('Error getting random quiz: %s', e)
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500


@faqs_bp.route('/submit-answer', methods=['POST'])
def submit_answer():
    """Submit student's answer and check if correct."""
    try:
        data = request.get_json()
        student_id = data.get('student_id', '').strip()
        quiz_id = data.get('quiz_id')
        student_answer = data.get('answer', '').strip()
        time_taken = data.get('time_taken', 0)  # seconds
        semester = data.get('semester') or get_current_semester()
        school_year = data.get('school_year') or get_current_school_year()
        
        if not student_id or not quiz_id or not student_answer:
            return jsonify({'success': False, 'message': 'Missing required fields.'}), 400
        
        quiz = Quiz.query.get(quiz_id)
        if not quiz:
            return jsonify({'success': False, 'message': 'Quiz not found.'}), 404
        
        # Check if already answered
        existing = QuizAttempt.query.filter_by(
            student_id=student_id,
            quiz_id=quiz_id,
            semester=semester,
            school_year=school_year
        ).first()
        
        if existing:
            return jsonify({'success': False, 'message': 'You already answered this quiz.'}), 400
        
        # Simple string comparison (case-insensitive, trimmed)
        correct_answer = quiz.answer.strip().lower()
        student_answer_normalized = student_answer.strip().lower()
        is_correct = correct_answer == student_answer_normalized
        points_earned = quiz.points if is_correct else 0
        
        # Save attempt
        attempt = QuizAttempt(
            student_id=student_id,
            quiz_id=quiz_id,
            student_answer=student_answer,
            is_correct=is_correct,
            points_earned=points_earned,
            time_taken=time_taken,
            semester=semester,
            school_year=school_year
        )
        db.session.add(attempt)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'is_correct': is_correct,
            'points_earned': points_earned,
            'correct_answer': quiz.answer,
            'message': 'Correct! Well done!' if is_correct else 'Incorrect. Better luck next time!'
        })
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.exception('Error submitting answer: %s', e)
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500
