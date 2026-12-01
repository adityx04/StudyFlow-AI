from django.db import models

# Read-only Django model views of the pre-existing StudyFlow SQLite tables.
# The Streamlit and Django interfaces can therefore use the same learning data.
class Student(models.Model):
    name = models.CharField(max_length=255)
    created_at = models.DateTimeField()
    class Meta: managed = False; db_table = "students"

class UploadedPDF(models.Model):
    student_id = models.IntegerField()
    filename = models.CharField(max_length=255)
    pages = models.IntegerField()
    text = models.TextField()
    text_size = models.IntegerField()
    summary_json = models.TextField(null=True)
    created_at = models.DateTimeField()
    class Meta: managed = False; db_table = "documents"

class TestAttempt(models.Model):
    student_id = models.IntegerField()
    topic = models.CharField(max_length=255)
    difficulty = models.CharField(max_length=30)
    total_questions = models.IntegerField()
    correct_answers = models.IntegerField()
    score = models.FloatField()
    created_at = models.DateTimeField()
    class Meta: managed = False; db_table = "test_attempts"
