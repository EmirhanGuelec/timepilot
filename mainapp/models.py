from django.db import models
from django.contrib.auth.hashers import make_password, check_password


class Role(models.Model):
    """Role model with predefined user roles."""
    name = models.CharField(max_length=50, unique=True)
    description = models.CharField(max_length=255)
    
    def __str__(self):
        return self.name
    
    class Meta:
        ordering = ['id']


class User(models.Model):
    """User model with role management."""
    first_name = models.CharField(max_length=150)
    last_name = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=255)  # Hashed password
    role = models.ForeignKey(Role, on_delete=models.PROTECT, related_name='users', null=True, blank=True)
    role_request_pending = models.ForeignKey(
        Role,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pending_requests',
        help_text="Requested role awaiting admin approval"
    )
    role_request_reason = models.TextField(
        blank=True,
        null=True,
        help_text="Reason for role change request"
    )
    is_active = models.BooleanField(default=True, help_text="User can be blocked by admins")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.role})"
    
    def set_password(self, raw_password):
        """Hash and set the password."""
        self.password = make_password(raw_password)
    
    def check_password(self, raw_password):
        """Check if the provided password matches the stored hash."""
        return check_password(raw_password, self.password)
    
    class Meta:
        ordering = ['created_at']


class Module(models.Model):
    """Module für die Arbeitszeiterfassung (nur von Admins verwaltbar)."""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.name
    
    class Meta:
        ordering = ['name']


class Arbeitsbericht(models.Model):
    """Arbeitsbericht eines Users für ein bestimmtes Modul."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='arbeitsberichte')
    modul = models.ForeignKey(Module, on_delete=models.PROTECT, related_name='arbeitsberichte')
    datum = models.DateField(help_text="Datum an dem die Arbeit verrichtet wurde")
    minuten = models.PositiveIntegerField(help_text="Wie viele Minuten wurde gearbeitet")
    bericht = models.TextField(help_text="Kurzer Bericht über die getane Arbeit")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.first_name} {self.user.last_name} - {self.modul.name} ({self.datum})"
    
    class Meta:
        ordering = ['-datum', '-created_at']
        verbose_name = "Arbeitsbericht"
        verbose_name_plural = "Arbeitsberichte"
