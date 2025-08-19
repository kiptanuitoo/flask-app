from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from models.user_progress import UserProgress, UserBadge
from models.badge import Badge
from datetime import datetime

progress_bp = Blueprint('progress', __name__)

@progress_bp.route('/update-level', methods=['POST'])
@jwt_required()
def update_user_level():
    """Update user level based on points and achievements"""
    user_id = get_jwt_identity()
    
    progress = UserProgress.query.filter_by(user_id=user_id).first()
    if not progress:
        return jsonify({'error': 'Progress not found'}), 404
    
    # Calculate new level based on points
    # Level 1: 0-99 points, Level 2: 100-299, Level 3: 300-599, etc.
    new_level = 1
    points = progress.total_points
    
    if points >= 1000:
        new_level = 5
    elif points >= 600:
        new_level = 4
    elif points >= 300:
        new_level = 3
    elif points >= 100:
        new_level = 2
    
    level_changed = progress.current_level != new_level
    progress.current_level = new_level
    progress.updated_at = datetime.utcnow()
    
    try:
        db.session.commit()
        
        response = {
            'message': 'Level updated successfully',
            'new_level': new_level,
            'level_changed': level_changed
        }
        
        # Check for level-based badges
        if level_changed:
            level_badges = Badge.query.filter_by(
                category='milestone',
                is_active=True
            ).all()
            
            for badge in level_badges:
                if badge.points_required <= progress.total_points:
                    # Check if user already has this badge
                    existing_badge = UserBadge.query.filter_by(
                        user_id=user_id,
                        badge_id=badge.id
                    ).first()
                    
                    if not existing_badge:
                        user_badge = UserBadge(
                            user_id=user_id,
                            badge_id=badge.id
                        )
                        db.session.add(user_badge)
                        response['new_badge'] = badge.to_dict()
        
        db.session.commit()
        return jsonify(response), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to update level'}), 500

@progress_bp.route('/check-achievements', methods=['POST'])
@jwt_required()
def check_achievements():
    """Check and award new badges based on user progress"""
    user_id = get_jwt_identity()
    
    progress = UserProgress.query.filter_by(user_id=user_id).first()
    if not progress:
        return jsonify({'error': 'Progress not found'}), 404
    
    # Get all available badges
    available_badges = Badge.query.filter_by(is_active=True).all()
    
    # Get user's current badges
    user_badges = UserBadge.query.filter_by(user_id=user_id).all()
    user_badge_ids = [ub.badge_id for ub in user_badges]
    
    new_badges = []
    
    for badge in available_badges:
        if badge.id not in user_badge_ids:
            # Check if user qualifies for this badge
            qualifies = True
            
            if badge.points_required > 0 and progress.total_points < badge.points_required:
                qualifies = False
            
            if badge.scenarios_required > 0 and progress.scenarios_completed < badge.scenarios_required:
                qualifies = False
            
            if qualifies:
                # Award the badge
                user_badge = UserBadge(
                    user_id=user_id,
                    badge_id=badge.id
                )
                db.session.add(user_badge)
                new_badges.append(badge.to_dict())
    
    try:
        db.session.commit()
        
        return jsonify({
            'message': 'Achievements checked successfully',
            'new_badges': new_badges,
            'total_new_badges': len(new_badges)
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to check achievements'}), 500

@progress_bp.route('/reset-progress', methods=['POST'])
@jwt_required()
def reset_progress():
    """Reset user's learning progress (for testing or restarting)"""
    user_id = get_jwt_identity()
    
    # Confirm reset with password
    data = request.get_json()
    if not data.get('confirm_reset'):
        return jsonify({'error': 'Must confirm reset'}), 400
    
    # Get user to verify password
    from models.user import User
    user = User.query.get(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    if not user.check_password(data.get('password', '')):
        return jsonify({'error': 'Invalid password'}), 401
    
    try:
        # Reset progress
        progress = UserProgress.query.filter_by(user_id=user_id).first()
        if progress:
            progress.total_points = 0
            progress.current_level = 1
            progress.scenarios_completed = 0
            progress.total_time_spent = 0
            progress.updated_at = datetime.utcnow()
        
        # Remove all badges
        UserBadge.query.filter_by(user_id=user_id).delete()
        
        # Remove all scenario attempts
        from models.user_progress import UserScenarioAttempt
        UserScenarioAttempt.query.filter_by(user_id=user_id).delete()
        
        db.session.commit()
        
        return jsonify({
            'message': 'Progress reset successfully'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to reset progress'}), 500

@progress_bp.route('/export-data', methods=['GET'])
@jwt_required()
def export_user_data():
    """Export user's learning data for backup or analysis"""
    user_id = get_jwt_identity()
    
    # Get user data
    from models.user import User
    from models.user_progress import UserScenarioAttempt
    
    user = User.query.get(user_id)
    progress = UserProgress.query.filter_by(user_id=user_id).first()
    attempts = UserScenarioAttempt.query.filter_by(
        user_id=user_id,
        is_completed=True
    ).all()
    badges = UserBadge.query.filter_by(user_id=user_id).all()
    
    # Format data for export
    export_data = {
        'export_date': datetime.utcnow().isoformat(),
        'user': user.to_dict() if user else None,
        'progress': progress.to_dict() if progress else None,
        'scenario_attempts': [attempt.to_dict() for attempt in attempts],
        'badges': []
    }
    
    for user_badge in badges:
        badge = Badge.query.get(user_badge.badge_id)
        if badge:
            export_data['badges'].append({
                **badge.to_dict(),
                'earned_at': user_badge.earned_at.isoformat() if user_badge.earned_at else None
            })
    
    return jsonify({
        'export_data': export_data,
        'filename': f"first_aid_progress_{user.username if user else user_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
    }), 200
