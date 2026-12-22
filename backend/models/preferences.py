from database import db
class Preferences(db.Model):
    __tablename__ = "preferences"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    theme = db.Column(db.String(10), default='system')
    contrast = db.Column(db.String(10), default='normal')
    weight_unit = db.Column(db.String(5), default='kg')
    distance_unit = db.Column(db.String(5), default='mi')
    energy_unit = db.Column(db.String(5), default='kcal')
    time_format = db.Column(db.String(5), default='12h')
    

