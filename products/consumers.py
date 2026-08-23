import json

from channels.generic.websocket import AsyncWebsocketConsumer


class NotificationConsumer(AsyncWebsocketConsumer):

    async def connect(self):
        user = self.scope['user']

        if user.is_anonymous:
            await self.close()
            return

        self.user = user
        self.group_name = f'user_{user.id}'

        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )

        await self.accept()

        print(f'✅ WebSocket متصل شد: {user.username}')

    async def disconnect(self, close_code):
        if hasattr(self, 'group_name'):
            await self.channel_layer.group_discard(
                self.group_name,
                self.channel_name
            )

        print('❌ WebSocket قطع شد')

    async def notification_message(self, event):
        await self.send(
            text_data=json.dumps({
                'type': 'notification',
                'notification_type': event.get('notification_type'),
                'title': event.get('title'),
                'message': event.get('message'),
                'link': event.get('link'),
                'sender': event.get('sender'),
            })
        )