from django.db import models


class Book(models.Model):
    title = models.CharField(max_length=200)
    isbn = models.CharField(max_length=200, blank=True)
    published_year = models.IntegerField(null=True, blank=True)
    authors = models.ManyToManyField("author.Author", related_name="books", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.title) or f"Book {self.pk}"

    class Meta:
        ordering = ["-created_at"]
