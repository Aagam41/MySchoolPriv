from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

from aagam_packages.django.model_extensions import models as amdl

from MySchoolHome.models import MySchoolUser


# region Aagam Sheth
class StudentEfficacy(amdl.AagamBaseModel):
    class FatherEducation(models.IntegerChoices):
        NoEducation = 0, _("No Education")
        PrimaryEducation = 1, _("Primary Education")
        SecondaryEducation = 2, _("Secondary Education")
        GraduateStudy = 3, _("Graduate Study")
        PostGraduateStudy = 4, _("Post Graduate Study")
        DoctorOfPhilosophy = 5, _("Doctor of Philosophy")

    class InternetFacility(models.IntegerChoices):
        NotAvailable = 0, _("Not Available")
        Available = 1, _("Available")

    class ExtraCurricularActivities(models.IntegerChoices):
        NoActivities = 0, _("None")
        Yes = 1, _("Yes")

    class ClassEngagement(models.IntegerChoices):
        NoEngagement = 1, _("No Engagement")
        OnlyWhenAsked = 2, _("Only When Asked")
        RarelyEngaged = 3, _("Rarely Engaged")
        EngagingOften = 4, _("Engaging Often")
        HighlyEngaged = 5, _("Highly Engaged")

    class Health(models.IntegerChoices):
        NotHealthy = 1, _("Not Healthy")
        NotFit = 2, _("Not Fit")
        Sick = 3, _("Sick During the Year")
        GoodHealth = 4, _("Good Health")
        AtPinkOfHealth = 5, _("At the Pink of Health")

    student_efficacy_id = models.AutoField(primary_key=True)
    father_education = models.IntegerField(choices=FatherEducation.choices)
    internet_facility = models.IntegerField(choices=InternetFacility.choices)
    study_time = models.IntegerField("Study Time in mins")
    paid_tuition = models.IntegerField("Number of Tuitions")
    past_failures = models.IntegerField("Number of Failures")
    free_time = models.IntegerField("Free Time in mins")
    extra_curricular_activities = models.IntegerField(choices=ExtraCurricularActivities.choices)
    absences = models.IntegerField("Number of Absences")
    class_engagement = models.IntegerField(choices=ClassEngagement.choices)
    health = models.IntegerField(choices=Health.choices)
    student = models.ForeignKey(MySchoolUser, models.DO_NOTHING)
    past_marks = models.IntegerField("Current Year Marks", default=20)
    past_marks1 = models.IntegerField("Last Year Marks", default=20)
    predictions = models.IntegerField(default=0)

    class Meta:
        managed = True
        db_table = 'student_efficacy'

    def __str__(self):
        return str(self.student)


class PredictionData(amdl.AagamBaseModel):
    student_efficacy_id = models.IntegerField(primary_key=True)
    past_marks = models.IntegerField()
    past_marks1 = models.IntegerField()
    student_group = models.CharField(max_length=20)
    predictions = models.IntegerField()

    class Meta:
        managed = True
        db_table = 'prediction_data'
        _db = "pred"

    def __str__(self):
        return str(self.predictions)
# endregion
