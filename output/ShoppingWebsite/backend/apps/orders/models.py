from django.db import models

class Order(models.Model):
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE)
    user = models.ForeignKey('users.User', on_delete=models.CASCADE)
    quantity = models.IntegerField()

    def __str__(self):
        return f'Order for {self.user}'
