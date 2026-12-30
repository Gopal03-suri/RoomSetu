from rest_framework import viewsets, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied
from rest_framework.decorators import action
from rest_framework.response import Response
from users.models import User
from users.permissions import (
    IsChatParticipantOrAdmin,
    IsMessageSenderOrParticipantOrAdmin,
    is_admin_user,
)
from .models import Chat, Message
from .serializers import ChatSerializer, MessageSerializer


class ChatViewSet(viewsets.ModelViewSet):
    queryset = Chat.objects.all().order_by('-updated_at')
    serializer_class = ChatSerializer
    permission_classes = [IsAuthenticated, IsChatParticipantOrAdmin]

    def get_queryset(self):
        if is_admin_user(self.request.user):
            return Chat.objects.all().order_by('-updated_at')
        return Chat.objects.filter(participants=self.request.user).distinct().order_by('-updated_at')

    def create(self, request, *args, **kwargs):
        recipient_id = request.data.get('recipient_id') or request.data.get('owner_id')
        user = request.user

        if recipient_id:
            recipient = User.objects.filter(pk=recipient_id).first()
            if not recipient:
                return Response({'error': 'Recipient not found.'}, status=status.HTTP_404_NOT_FOUND)
            existing = Chat.objects.filter(participants=user).filter(participants=recipient).first()
            if existing:
                chat = existing
            else:
                chat = Chat.objects.create()
                chat.participants.add(user, recipient)
        else:
            chat = Chat.objects.create()
            chat.participants.add(user)

        initial_message = request.data.get('text') or request.data.get('initial_message')
        if initial_message and str(initial_message).strip():
            Message.objects.create(chat=chat, sender=user, text=str(initial_message).strip())

        serializer = self.get_serializer(chat)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def send_message(self, request, pk=None):
        chat = self.get_object()
        if not is_admin_user(request.user) and not chat.participants.filter(id=request.user.id).exists():
            return Response(
                {'error': 'You are not a participant in this conversation.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        msg_text = str(request.data.get('text') or '').strip()
        if not msg_text:
            return Response({'error': 'Message text is required'}, status=status.HTTP_400_BAD_REQUEST)

        msg = Message.objects.create(
            chat=chat,
            sender=request.user,
            text=msg_text,
        )
        chat.save()  # update updated_at
        return Response(MessageSerializer(msg).data, status=status.HTTP_201_CREATED)


class MessageViewSet(viewsets.ModelViewSet):
    queryset = Message.objects.all().order_by('created_at')
    serializer_class = MessageSerializer
    permission_classes = [IsAuthenticated, IsMessageSenderOrParticipantOrAdmin]

    def get_queryset(self):
        if is_admin_user(self.request.user):
            return Message.objects.all().order_by('created_at')
        return Message.objects.filter(chat__participants=self.request.user).distinct().order_by('created_at')

    def perform_create(self, serializer):
        chat = serializer.validated_data.get('chat')
        if not is_admin_user(self.request.user) and not chat.participants.filter(id=self.request.user.id).exists():
            raise PermissionDenied('You are not a participant in this conversation.')
        serializer.save(sender=self.request.user)
