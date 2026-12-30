# Firebase Firestore Security Rules for RoomSetu Chat

## Production Rules (Paste in Firebase Console → Firestore → Rules)

```javascript
rules_version = '2';
service cloud.firestore {
  match /databases/{database}/documents {
    // Chat messages - authenticated users only
    match /chats/{chatId}/messages/{messageId} {
      allow read, write: if request.auth != null;
    }
    
    // Optional: User profiles (for fetching names/avatars)
    match /users/{userId} {
      allow read: if request.auth != null;
      allow write: if request.auth.uid == userId;
    }
  }
}
```

## How to Apply:
1. Go to [Firebase Console](https://console.firebase.google.com)
2. Select your RoomSetu project
3. **Firestore Database** → **Rules** tab
4. **Replace** default rules with above
5. **Publish**

## Structure Explained:
```
chats/{chatId}/messages/{msgId}
  - text: "Hello!"
  - senderId: "user123"
  - timestamp: serverTimestamp()

users/{userId} (optional)
  - name: "Arjun Mehta"
  - avatar: "AM"
```

**Result:** Secure real-time chat - only logged-in users can read/write messages!

✅ Now replace `firebaseConfig.js` dummy values → **live chat ready!** 🚀
