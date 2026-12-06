from django.db import models
from django.contrib.auth.models import User

class Category(models.Model):
    TYPE_CHOICES = (
        ('income', 'درآمد'),
        ('expense', 'هزینه'),
    )
    name = models.CharField(max_length=100, verbose_name="نام دسته‌بندی")
    type = models.CharField(max_length=10, choices=TYPE_CHOICES, verbose_name="نوع")

    class Meta:
        verbose_name = "دسته‌بندی"
        verbose_name_plural = "دسته‌بندی‌ها"

    def __str__(self):
        return f"{self.name} ({self.get_type_display()})"

class Transaction(models.Model):
    TYPE_CHOICES = (
        ('income', 'درآمد'),
        ('expense', 'هزینه'),
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='transactions', verbose_name="کاربر")
    title = models.CharField(max_length=200, verbose_name="عنوان")
    amount = models.DecimalField(max_digits=12, decimal_places=0, verbose_name="مبلغ (تومان)")
    transaction_type = models.CharField(max_length=10, choices=TYPE_CHOICES, verbose_name="نوع")
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='transactions',
        verbose_name="دسته‌بندی"
    )
    date = models.DateField(verbose_name="تاریخ")
    account = models.CharField(max_length=50, blank=True, null=True, verbose_name="حساب / بانک")
    note = models.TextField(blank=True, null=True, verbose_name="یادداشت")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ثبت")

    class Meta:
        ordering = ['-date', '-created_at']
        verbose_name = "تراکنش"
        verbose_name_plural = "تراکنش‌ها"

    def __str__(self):
        return f"{self.title} - {self.amount} تومان"

class Budget(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='budgets', verbose_name="کاربر")
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='budgets', verbose_name="دسته‌بندی")
    amount = models.DecimalField(max_digits=12, decimal_places=0, verbose_name="سقف بودجه (تومان)")
    month = models.CharField(max_length=7, verbose_name="ماه (مثلاً 1405-08)")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'category', 'month'], name='unique_user_category_month_budget')
        ]
        verbose_name = "بودجه"
        verbose_name_plural = "بودجه‌ها"

    def __str__(self):
        return f"بودجه {self.category.name}: {self.amount}"

class PiggyBank(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='piggy_banks', verbose_name="کاربر")
    title = models.CharField(max_length=100, verbose_name="عنوان هدف")
    target_amount = models.DecimalField(max_digits=12, decimal_places=0, verbose_name="مبلغ هدف (تومان)")
    current_amount = models.DecimalField(max_digits=12, decimal_places=0, default=0, verbose_name="مبلغ جمع‌آوری شده")
    deadline = models.DateField(blank=True, null=True, verbose_name="مهلت / تاریخ هدف")

    class Meta:
        verbose_name = "قلک / پس‌انداز"
        verbose_name_plural = "قلک‌ها / پس‌اندازها"

    def __str__(self):
        return f"قلک: {self.title} ({self.current_amount}/{self.target_amount})"
