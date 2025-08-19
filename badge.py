from app import db
from datetime import datetime

class Badge(db.Model):
    __tablename__ = 'badges'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    icon_path = db.Column(db.String(200), nullable=True)
    category = db.Column(db.String(50), nullable=False)  # 'achievement', 'milestone', 'special'
    points_required = db.Column(db.Integer, default=0)
    scenarios_required = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'icon_path': self.icon_path,
            'category': self.category,
            'points_required': self.points_required,
            'scenarios_required': self.scenarios_required,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    def __repr__(self):
        return f'<Badge {self.name}>'
