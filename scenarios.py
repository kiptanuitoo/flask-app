from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from models.scenario import Scenario, ScenarioStep, ScenarioChoice
from models.user_progress import UserScenarioAttempt
from datetime import datetime

scenarios_bp = Blueprint('scenarios', __name__)

@scenarios_bp.route('/', methods=['GET'])
@jwt_required()
def get_scenarios():
    """Get all available scenarios with optional filtering"""
    category = request.args.get('category')
    difficulty = request.args.get('difficulty', type=int)
    
    query = Scenario.query.filter_by(is_active=True)
    
    if category:
        query = query.filter_by(category=category)
    if difficulty:
        query = query.filter_by(difficulty_level=difficulty)
    
    scenarios = query.order_by(Scenario.difficulty_level, Scenario.title).all()
    
    return jsonify({
        'scenarios': [scenario.to_dict() for scenario in scenarios]
    }), 200

@scenarios_bp.route('/<int:scenario_id>', methods=['GET'])
@jwt_required()
def get_scenario(scenario_id):
    """Get a specific scenario with all its steps and choices"""
    scenario = Scenario.query.get_or_404(scenario_id)
    
    if not scenario.is_active:
        return jsonify({'error': 'Scenario is not available'}), 404
    
    # Get scenario with steps and choices
    scenario_data = scenario.to_dict()
    scenario_data['steps'] = [step.to_dict() for step in scenario.steps]
    
    return jsonify({
        'scenario': scenario_data
    }), 200

@scenarios_bp.route('/<int:scenario_id>/start', methods=['POST'])
@jwt_required()
def start_scenario(scenario_id):
    """Start a new scenario attempt"""
    user_id = get_jwt_identity()
    
    # Check if scenario exists and is active
    scenario = Scenario.query.get_or_404(scenario_id)
    if not scenario.is_active:
        return jsonify({'error': 'Scenario is not available'}), 404
    
    # Check if user already has an incomplete attempt
    existing_attempt = UserScenarioAttempt.query.filter_by(
        user_id=user_id,
        scenario_id=scenario_id,
        is_completed=False
    ).first()
    
    if existing_attempt:
        return jsonify({
            'message': 'Resuming existing attempt',
            'attempt_id': existing_attempt.id,
            'scenario': scenario.to_dict()
        }), 200
    
    # Calculate max points for the scenario
    max_points = sum(
        choice.points for step in scenario.steps 
        for choice in step.choices if choice.is_correct
    )
    
    # Create new attempt
    attempt = UserScenarioAttempt(
        user_id=user_id,
        scenario_id=scenario_id,
        max_points=max_points,
        started_at=datetime.utcnow()
    )
    
    try:
        db.session.add(attempt)
        db.session.commit()
        
        return jsonify({
            'message': 'Scenario started successfully',
            'attempt_id': attempt.id,
            'scenario': scenario.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to start scenario'}), 500

@scenarios_bp.route('/<int:scenario_id>/step/<int:step_id>/choice', methods=['POST'])
@jwt_required()
def make_choice(scenario_id, step_id):
    """Make a choice in a scenario step"""
    user_id = get_jwt_identity()
    data = request.get_json()
    
    if not data.get('choice_id'):
        return jsonify({'error': 'Choice ID is required'}), 400
    
    # Get the step and choice
    step = ScenarioStep.query.filter_by(
        id=step_id, 
        scenario_id=scenario_id
    ).first_or_404()
    
    choice = ScenarioChoice.query.filter_by(
        id=data['choice_id'], 
        step_id=step_id
    ).first_or_404()
    
    # Get or create user attempt
    attempt = UserScenarioAttempt.query.filter_by(
        user_id=user_id,
        scenario_id=scenario_id,
        is_completed=False
    ).first()
    
    if not attempt:
        return jsonify({'error': 'No active scenario attempt found'}), 400
    
    # Record the choice
    if not attempt.choices_made:
        attempt.choices_made = []
    
    choice_record = {
        'step_id': step_id,
        'choice_id': data['choice_id'],
        'timestamp': datetime.utcnow().isoformat(),
        'is_correct': choice.is_correct,
        'points_earned': choice.points if choice.is_correct else 0
    }
    
    attempt.choices_made.append(choice_record)
    
    # Update points if choice is correct
    if choice.is_correct:
        attempt.points_earned += choice.points
    
    # Check if this is the last step
    next_step = None
    if choice.next_step_id:
        next_step = ScenarioStep.query.get(choice.next_step_id)
    elif step.order == len(step.scenario.steps):
        # This was the last step, complete the attempt
        attempt.is_completed = True
        attempt.completed_at = datetime.utcnow()
        attempt.total_time = int((attempt.completed_at - attempt.started_at).total_seconds())
        attempt.calculate_score()
    
    try:
        db.session.commit()
        
        response = {
            'choice_feedback': choice.feedback,
            'is_correct': choice.is_correct,
            'points_earned': choice.points if choice.is_correct else 0,
            'next_step': next_step.to_dict() if next_step else None,
            'is_completed': attempt.is_completed
        }
        
        if attempt.is_completed:
            response.update({
                'final_score': attempt.score_percentage,
                'total_points': attempt.points_earned,
                'max_points': attempt.max_points,
                'total_time': attempt.total_time
            })
            
            # Update user progress
            from models.user_progress import UserProgress
            user_progress = UserProgress.query.filter_by(user_id=user_id).first()
            if user_progress:
                user_progress.total_points += attempt.points_earned
                user_progress.scenarios_completed += 1
                user_progress.last_activity = datetime.utcnow()
                db.session.commit()
        
        return jsonify(response), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to record choice'}), 500

@scenarios_bp.route('/categories', methods=['GET'])
@jwt_required()
def get_categories():
    """Get all available scenario categories"""
    categories = db.session.query(Scenario.category).distinct().all()
    
    return jsonify({
        'categories': [category[0] for category in categories]
    }), 200

@scenarios_bp.route('/difficulty-levels', methods=['GET'])
@jwt_required()
def get_difficulty_levels():
    """Get all available difficulty levels"""
    levels = db.session.query(Scenario.difficulty_level).distinct().all()
    
    return jsonify({
        'difficulty_levels': sorted([level[0] for level in levels])
    }), 200
