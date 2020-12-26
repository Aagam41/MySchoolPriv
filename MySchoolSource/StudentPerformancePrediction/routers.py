from StudentPerformancePrediction import models

class PredictionDataRouter(object):
    def db_for_read(self, model, **hints):
        if model == models.PredictionData:
            return 'pred'

    def db_for_write(self, model, **hints):
        if model == models.PredictionData:
            return 'pred'

    def allow_relation(self, obj1, obj2, **hints):
        if obj1 == models.PredictionData or obj2 == models.PredictionData:
            return True
        return None

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        if model_name == "predictiondata":
            print("1234567898765412345678985422356789762123679865")
            return db == 'pred'
        return None
