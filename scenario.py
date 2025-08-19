from app import db
from datetime import datetime

class Scenario(db.Model):
    __tablename__ = 'scenarios'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50), nullable=False)  # CPR, Choking, Burns, etc.
    difficulty_level = db.Column(db.Integer, nullable=False)  # 1-5
    estimated_duration = db.Column(db.Integer, nullable=False)  # in minutes
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # ERC 2021 guidelines metadata
    erc_guideline_version = db.Column(db.String(20), default='2021')
    erc_guideline_section = db.Column(db.String(100), nullable=True)
    
    # Relationships
    steps = db.relationship('ScenarioStep', backref='scenario', order_by='ScenarioStep.order')
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'category': self.category,
            'difficulty_level': self.difficulty_level,
            'estimated_duration': self.estimated_duration,
            'is_active': self.is_active,
            'erc_guideline_version': self.erc_guideline_version,
            'erc_guideline_section': self.erc_guideline_section,
            'steps_count': len(self.steps)
        }
    
    def __repr__(self):
        return f'<Scenario {self.title}>'

class ScenarioStep(db.Model):
    __tablename__ = 'scenario_steps'
    
    id = db.Column(db.Integer, primary_key=True)
    scenario_id = db.Column(db.Integer, db.ForeignKey('scenarios.id'), nullable=False)
    order = db.Column(db.Integer, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    step_type = db.Column(db.String(50), nullable=False)  # 'decision', 'action', 'information'
    time_limit = db.Column(db.Integer, nullable=True)  # in seconds, null for no limit
    is_critical = db.Column(db.Boolean, default=False)
    
    # Relationships
    choices = db.relationship('ScenarioChoice', backref='step', order_by='ScenarioChoice.order')
    
    def to_dict(self):
        return {
            'id': self.id,
            'scenario_id': self.scenario_id,
            'order': self.order,
            'title': self.title,
            'description': self.description,
            'step_type': self.step_type,
            'time_limit': self.time_limit,
            'is_critical': self.is_critical,
            'choices': [choice.to_dict() for choice in self.choices]
        }
    
    def __repr__(self):
        return f'<ScenarioStep {self.title}>'

class ScenarioChoice(db.Model):
    __tablename__ = 'scenario_choices'
    
    id = db.Column(db.Integer, primary_key=True)
    step_id = db.Column(db.Integer, db.ForeignKey('scenario_steps.id'), nullable=False)
    order = db.Column(db.Integer, nullable=False)
    text = db.Column(db.String(500), nullable=False)
    is_correct = db.Column(db.Boolean, nullable=False)
    feedback = db.Column(db.Text, nullable=True)
    points = db.Column(db.Integer, default=0)
    next_step_id = db.Column(db.Integer, db.ForeignKey('scenario_steps.id'), nullable=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'step_id': self.step_id,
            'order': self.order,
            'text': self.text,
            'is_correct': self.is_correct,
            'feedback': self.feedback,
            'points': self.points,
            'next_step_id': self.next_step_id
        }
    
    def __repr__(self):
        return f'<ScenarioChoice {self.text[:50]}...>'
