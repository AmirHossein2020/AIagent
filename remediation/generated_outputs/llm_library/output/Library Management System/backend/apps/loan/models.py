from django.db import models


class Loan(models.Model):
    book = models.ForeignKey("book.Book", on_delete=models.CASCADE, related_name="loans")
    member = models.ForeignKey("member.Member", on_delete=models.CASCADE, related_name="loans")
    due_date = models.DateField()
    returned_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Loan {self.pk}"

    class Meta:
        ordering = ["-created_at"]
