import os
from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

django_asgi_app = get_asgi_application()

async def application(scope, receive, send):
    if scope['type'] == 'http':
        async with django_asgi_app(scope, receive, send):
            await send({'type': 'http.response.start', 'status': 200, 'headers': [(b'content-type', b'text/plain')]}),
                     {'type': 'http.response.body', 'body': b'Hello, world!'}
    else:
        await send({'type': 'http.response.start', 'status': 400, 'headers': [(b'content-type', b'text/plain')]})

application = application
