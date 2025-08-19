from app import db
from datetime import datetime

class UserProgress(db.Model):
    __tablename__ = 'user_progress'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    total_points = db.Column(db.Integer, default=0)
    current_level = db.Column(db.Integer, default=1)
    scenarios_completed = db.Column(db.Integer, default=0)
    total_time_spent = db.Column(db.Integer, default=0)  # in minutes
    last_activity = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'total_points': self.total_points,
            'current_level': self.current_level,
            'scenarios_completed': self.scenarios_completed,
            'total_time_spent': self.total_time_spent,
            'last_activity': self.last_activity.isoformat() if self.last_activity else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        return f'<UserProgress {self.user_id}>'

class UserBadge(db.Model):
    __tablename__ = 'user_badges'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    badge_id = db.Column(db.Integer, db.ForeignKey('badges.id'), nullable=False)
    earned_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'badge_id': self.badge_id,
            'earned_at': self.earned_at.isoformat() if self.earned_at else None
        }
    
    def __repr__(self):
        return f'<UserBadge {self.user_id}-{self.badge_id}>'

class UserScenarioAttempt(db.Model):
    __tablename__ = 'user_scenario_attempts'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    scenario_id = db.Column(db.Integer, db.ForeignKey('scenarios.id'), nullable=False)
    started_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime, nullable=True)
    total_time = db.Column(db.Integer, nullable=True)  # in seconds
    points_earned = db.Column(db.Integer, default=0)
    max_points = db.Column(db.Integer, nullable=False)
    score_percentage = db.Column(db.Float, nullable=True)
    is_completed = db.Column(db.Boolean, default=False)
    choices_made = db.Column(db.JSON, nullable=True)  # Store user choices and responses
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'scenario_id': self.scenario_id,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'total_time': self.total_time,
            'points_earned': self.points_earned,
            'max_points': self.max_points,
            'score_percentage': self.score_percentage,
            'is_completed': self.is_completed,
            'choices_made': self.choices_made
        }
    
    def calculate_score(self):
        if self.points_earned and self.max_points:
            self.score_percentage = (self.points_earned / self.max_points) * 100
        return self.score_percentage
    
    def __repr__(self):
        return f'<UserScenarioAttempt {self.user_id}-{self.scenario_id}>'
