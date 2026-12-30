from rest_framework import viewsets, status
from rest_framework.permissions import AllowAny
from rest_framework.decorators import action
from rest_framework.response import Response
from users.models import User
from .models import Chat, Message
from .serializers import ChatSerializer, MessageSerializer

class ChatViewSet(viewsets.ModelViewSet):
    queryset = Chat.objects.all().order_by('-updated_at')
    serializer_class = ChatSerializer
    permission_classes = [AllowAny]
    
    def get_queryset(self):
        if self.request.user and self.request.user.is_authenticated:
            return Chat.objects.filter(participants=self.request.user).order_by('-updated_at')
        return Chat.objects.all().order_by('-updated_at')
    
    def create(self, request, *args, **kwargs):
        recipient_id = request.data.get('recipient_id') or request.data.get('owner_id')
        user = request.user if (request.user and request.user.is_authenticated) else (User.objects.filter(role='tenant').first() or User.objects.first())
        
        chat = None
        if recipient_id:
            existing = Chat.objects.filter(participants=user).filter(participants__id=recipient_id)
            if existing.exists():
                chat = existing.first()
            else:
                chat = Chat.objects.create()
                chat.participants.add(user, recipient_id)
        else:
            chat = Chat.objects.create()
            chat.participants.add(user)
            
        initial_message = request.data.get('text') or request.data.get('initial_message')
        if initial_message and chat:
            Message.objects.create(chat=chat, sender=user, text=initial_message)
            
        serializer = self.get_serializer(chat)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['post'])
    def send_message(self, request, pk=None):
        chat = self.get_object()
        sender = request.user if (request.user and request.user.is_authenticated) else chat.participants.first()
        msg_text = request.data.get('text')
        if not msg_text:
            return Response({'error': 'Message text is required'}, status=status.HTTP_400_BAD_REQUEST)
            
        msg = Message.objects.create(
            chat=chat,
            sender=sender,
            text=msg_text
        )
        chat.save() # update updated_at
        return Response(MessageSerializer(msg).data, status=status.HTTP_201_CREATED)

class MessageViewSet(viewsets.ModelViewSet):
    queryset = Message.objects.all().order_by('created_at')
    serializer_class = MessageSerializer
    permission_classes = [AllowAny]
