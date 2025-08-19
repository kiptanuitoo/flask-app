from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from models.user import User
from models.user_progress import UserProgress, UserBadge
from models.badge import Badge

users_bp = Blueprint('users', __name__)

@users_bp.route('/me', methods=['GET'])
@jwt_required()
def get_current_user():
    """Get current user's full profile with progress"""
    user_id = get_jwt_identity()
    user = User.query.get_or_404(user_id)
    
    # Get user progress
    progress = UserProgress.query.filter_by(user_id=user_id).first()
    
    # Get user badges
    user_badges = UserBadge.query.filter_by(user_id=user_id).all()
    badges = []
    for user_badge in user_badges:
        badge = Badge.query.get(user_badge.badge_id)
        if badge:
            badges.append({
                **badge.to_dict(),
                'earned_at': user_badge.earned_at.isoformat() if user_badge.earned_at else None
            })
    
    response = {
        'user': user.to_dict(),
        'progress': progress.to_dict() if progress else None,
        'badges': badges
    }
    
    return jsonify(response), 200

@users_bp.route('/me/progress', methods=['GET'])
@jwt_required()
def get_user_progress():
    """Get current user's learning progress"""
    user_id = get_jwt_identity()
    
    progress = UserProgress.query.filter_by(user_id=user_id).first()
    if not progress:
        return jsonify({'error': 'Progress not found'}), 404
    
    return jsonify({
        'progress': progress.to_dict()
    }), 200

@users_bp.route('/me/badges', methods=['GET'])
@jwt_required()
def get_user_badges():
    """Get current user's earned badges"""
    user_id = get_jwt_identity()
    
    user_badges = UserBadge.query.filter_by(user_id=user_id).all()
    badges = []
    
    for user_badge in user_badges:
        badge = Badge.query.get(user_badge.badge_id)
        if badge:
            badges.append({
                **badge.to_dict(),
                'earned_at': user_badge.earned_at.isoformat() if user_badge.earned_at else None
            })
    
    return jsonify({
        'badges': badges,
        'total_badges': len(badges)
    }), 200

@users_bp.route('/me/scenario-history', methods=['GET'])
@jwt_required()
def get_scenario_history():
    """Get current user's scenario attempt history"""
    user_id = get_jwt_identity()
    
    from models.user_progress import UserScenarioAttempt
    from models.scenario import Scenario
    
    attempts = UserScenarioAttempt.query.filter_by(
        user_id=user_id,
        is_completed=True
    ).order_by(UserScenarioAttempt.completed_at.desc()).all()
    
    history = []
    for attempt in attempts:
        scenario = Scenario.query.get(attempt.scenario_id)
        if scenario:
            history.append({
                'attempt_id': attempt.id,
                'scenario': {
                    'id': scenario.id,
                    'title': scenario.title,
                    'category': scenario.category,
                    'difficulty_level': scenario.difficulty_level
                },
                'score_percentage': attempt.score_percentage,
                'points_earned': attempt.points_earned,
                'max_points': attempt.max_points,
                'total_time': attempt.total_time,
                'completed_at': attempt.completed_at.isoformat() if attempt.completed_at else None
            })
    
    return jsonify({
        'scenario_history': history,
        'total_attempts': len(history)
    }), 200

@users_bp.route('/leaderboard', methods=['GET'])
@jwt_required()
def get_leaderboard():
    """Get leaderboard of top users by points"""
    limit = request.args.get('limit', 10, type=int)
    
    # Get top users by total points
    top_users = db.session.query(
        User.username,
        User.first_name,
        User.last_name,
        UserProgress.total_points,
        UserProgress.scenarios_completed
    ).join(UserProgress).order_by(
        UserProgress.total_points.desc()
    ).limit(limit).all()
    
    leaderboard = []
    for i, user_data in enumerate(top_users, 1):
        leaderboard.append({
            'rank': i,
            'username': user_data.username,
            'name': f"{user_data.first_name or ''} {user_data.last_name or ''}".strip() or user_data.username,
            'total_points': user_data.total_points,
            'scenarios_completed': user_data.scenarios_completed
        })
    
    return jsonify({
        'leaderboard': leaderboard
    }), 200

@users_bp.route('/me/stats', methods=['GET'])
@jwt_required()
def get_user_stats():
    """Get current user's detailed statistics"""
    user_id = get_jwt_identity()
    
    from models.user_progress import UserScenarioAttempt
    from models.scenario import Scenario
    
    # Get progress
    progress = UserProgress.query.filter_by(user_id=user_id).first()
    
    # Get scenario attempts
    attempts = UserScenarioAttempt.query.filter_by(
        user_id=user_id,
        is_completed=True
    ).all()
    
    # Calculate statistics
    total_scenarios = len(attempts)
    total_time = sum(attempt.total_time or 0 for attempt in attempts)
    avg_score = sum(attempt.score_percentage or 0 for attempt in attempts) / total_scenarios if total_scenarios > 0 else 0
    
    # Get category breakdown
    category_stats = {}
    for attempt in attempts:
        scenario = Scenario.query.get(attempt.scenario_id)
        if scenario:
            category = scenario.category
            if category not in category_stats:
                category_stats[category] = {
                    'count': 0,
                    'total_score': 0,
                    'total_time': 0
                }
            category_stats[category]['count'] += 1
            category_stats[category]['total_score'] += attempt.score_percentage or 0
            category_stats[category]['total_time'] += attempt.total_time or 0
    
    # Calculate averages for categories
    for category in category_stats:
        count = category_stats[category]['count']
        category_stats[category]['avg_score'] = category_stats[category]['total_score'] / count
        category_stats[category]['avg_time'] = category_stats[category]['total_time'] / count
    
    stats = {
        'total_scenarios_completed': total_scenarios,
        'total_points': progress.total_points if progress else 0,
        'current_level': progress.current_level if progress else 1,
        'total_time_spent_minutes': total_time // 60,
        'average_score_percentage': round(avg_score, 2),
        'category_breakdown': category_stats
    }
    
    return jsonify({
        'stats': stats
    }), 200
