from django.db import models


class CodeTitle(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name


class CodeSubmission(models.Model):
    title = models.ForeignKey(CodeTitle, on_delete=models.CASCADE)
    code = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    has_error = models.BooleanField(default=False)
    error_message = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.title} ({self.created_at})"
