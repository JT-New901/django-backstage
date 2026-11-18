from django.db import models


class NavSampleArticle(models.Model):
    title = models.CharField(max_length=300)

    class Meta:
        app_label = "tests"

    def __str__(self) -> str:
        return self.title


class NewsletterSubscription(models.Model):
    email = models.EmailField()
    source = models.CharField(max_length=64, blank=True, default="")

    class Meta:
        app_label = "tests"


class SingletonModel(models.Model):
    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        self.pk = 1
        return super().save(*args, **kwargs)


class SingletonTestPage(SingletonModel):
    title = models.CharField(max_length=100, blank=True, default="")

    class Meta:
        app_label = "tests"


class SingletonTestItem(models.Model):
    title = models.CharField(max_length=100)
    page = models.ForeignKey(SingletonTestPage, related_name="items", on_delete=models.CASCADE)

    class Meta:
        app_label = "tests"
