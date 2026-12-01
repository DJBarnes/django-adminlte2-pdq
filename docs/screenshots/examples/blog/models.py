from django.conf import settings
from django.db import models


class Post(models.Model):
    """A blog post."""

    title = models.CharField(max_length=200)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    published = models.DateField()
    is_draft = models.BooleanField(default=False)

    class Meta:
        ordering = ["-published"]

    def __str__(self):
        return self.title


class Comment(models.Model):
    """A comment on a blog post."""

    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="comments")
    name = models.CharField(max_length=100)
    body = models.TextField()

    def __str__(self):
        return f"{self.name} on {self.post}"
