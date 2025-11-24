from rest_framework import authentication, exceptions
from django.conf import settings
from .models import UserAuthToken

class CookieTokenAuthentication(authentication.BaseAuthentication):
    def authenticate(self, request):
        token = request.COOKIES.get(settings.AUTH_COOKIE_NAME)
        if not token:
            return None
        try:
            auth = UserAuthToken.objects.get(token=token)
        except UserAuthToken.DoesNotExist:
            raise exceptions.AuthenticationFailed('Invalid auth token')

        if auth.is_expired():
            auth.delete()
            raise exceptions.AuthenticationFailed('Auth token expired')

        return (auth.user, None)
